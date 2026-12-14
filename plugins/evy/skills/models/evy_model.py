#!/usr/bin/env python3
"""Read, check and change a financial model (an .xlsx with formulas) the way EVY's model page does.

EVY computes a model with IronCalc: its web page in the browser, its server with this file. Run it on a model you
built so the numbers you report are the numbers the person sees.

Needs: pip install ironcalc==0.9.1   (the version EVY's page runs)

    python3 evy_model.py check model.xlsx              inputs, key results, checks and errors; exit 1 when a check
                                                       fails or a formula gives an error
    python3 evy_model.py set model.xlsx "Visitors=50000" ["Adult ticket=€19" ...] [-o new.xlsx]
                                                       change inputs, recompute, say what moved; an input may
                                                       be a cell that holds a typed value ("Revenue!B4=12%")
    python3 evy_model.py moved before.xlsx after.xlsx  what moved between two versions
    add --json (anywhere) for the whole answer as JSON; check and set exit 1 when a check fails or a formula
    gives an error

The same file runs inside EVY's converter service (services/converter/src/evy_model.py): keep the two the same.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from dataclasses import dataclass, field

import ironcalc

LOCALE = "en"
TIMEZONE = "UTC"
MINUS = "−"

INPUTS_SHEET = re.compile(r"^inputs?$", re.I)
SCENARIOS_SHEET = re.compile(r"^scenarios?$", re.I)
CHECKS_SHEET = re.compile(r"^checks?$", re.I)
LEAD_SHEET = re.compile(r"^(p\s*&\s*l|p\s*and\s*l|profit|income|summary|overview)", re.I)
SCENARIO = re.compile(r"^scenarios?\b", re.I)
PERCENT_LINE = re.compile(r"\b(margin|share|rate|growth|churn|mix|irr)\b|%", re.I)
KEY_LINE = re.compile(
    r"^(?!.*\b(plus|less|minus|added)\b)(operating profit|net profit|gross profit|profit before|ebitda|net income|"
    r"closing cash|cash at|lowest cash|npv|irr|operating margin|net margin|gross margin|runway)\b",
    re.I,
)
# What moved is told from the bottom line up: these first, then the other key lines
MOVED_FIRST = re.compile(r"^(operating profit|net profit|net income|ebitda|profit before|closing cash|cash at)\b", re.I)
OK_WORDS = {"ok", "true", "pass", "yes"}
BAD_WORDS = {"check", "false", "fail", "error", "no"}
# A reference alone: Sheet!$A$1, 'P&L'!A1 or A1
REF = re.compile(r"^(?:(?:'((?:[^']|'')+)'|([A-Za-z0-9_.]+))!)?\$?([A-Z]{1,3})\$?(\d+)$", re.I)
NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]*$")
RESULTS = 14
# Lines that are a share whatever their size (an IRR of 156%)
SHARE_ALWAYS = re.compile(r"\b(irr|margin)\b", re.I)
# The lead sheet's share of them, so the other sheets' key lines (closing cash, runway) always show too
LEAD_RESULTS = 9


def column_number(letters: str) -> int:
    n = 0
    for c in letters.upper():
        n = n * 26 + ord(c) - 64
    return n


def column_letters(n: int) -> str:
    out = ""
    while n:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9%]+", " ", str(text).lower()).strip()


def grouped(value: float, digits: int) -> str:
    text = f"{abs(value):,.{digits}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def number_text(value, percent: bool = False) -> str:
    """A number as EVY's tables write it: thousands grouped, whole from 1,000 up, at most two decimals below,
    a share as a percentage with one decimal."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return "" if value is None else str(value)
    sign = MINUS if value < 0 else ""
    if percent:
        shown = grouped(value * 100, 1)
        return "0%" if shown == "0" else f"{sign}{shown}%"
    shown = grouped(value, 0 if abs(value) >= 1000 else 2)
    return "0" if shown == "0" else f"{sign}{shown}"


@dataclass
class Cell:
    sheet: str
    row: int
    column: int

    @property
    def address(self) -> str:
        quoted = f"'{self.sheet}'" if not NAME.match(self.sheet) else self.sheet
        return f"{quoted}!{column_letters(self.column)}{self.row}"


@dataclass
class Input:
    label: str
    name: str | None
    group: str
    unit: str
    value: object
    cell: Cell
    target: Cell | None
    percent: bool = False
    # The file's own format (a date, a currency), when it has one
    formatted: str | None = None

    @property
    def shown(self) -> str:
        if self.formatted:
            return self.formatted
        if isinstance(self.value, (int, float)) and not isinstance(self.value, bool):
            if self.percent:
                return number_text(self.value, percent=True)
            text = number_text(self.value)
            return f"€{text}" if self.unit.lower() in ("eur", "€", "euro", "euros") else text
        return "" if self.value is None else str(self.value)

    def as_dict(self) -> dict:
        return {
            "label": self.label,
            "name": self.name,
            "group": self.group,
            "unit": self.unit,
            "value": self.value,
            "shown": self.shown,
            "cell": self.cell.address,
            "settable": self.target is not None,
            "writes_to": self.target.address if self.target and self.target != self.cell else None,
        }


@dataclass
class Scenario:
    name: str
    cell: Cell
    options: list[str]
    at: int


@dataclass
class Model:
    """One workbook, computed."""

    engine: object
    sheets: list[str]
    names: dict[str, Cell] = field(default_factory=dict)

    @classmethod
    def load(cls, data: bytes) -> Model:
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "model.xlsx")
            with open(path, "wb") as file:
                file.write(data)
            engine = ironcalc.load_from_xlsx(path, LOCALE, TIMEZONE)
        # A file a script wrote holds formulas without values: compute them
        engine.evaluate()
        sheets = [sheet["name"] for sheet in engine.get_worksheets_properties()]
        model = cls(engine=engine, sheets=sheets)
        for entry in engine.get_defined_name_list():
            cell = model.ref(entry["formula"].lstrip("="), sheets[0])
            if cell:
                model.names[entry["name"].upper()] = cell
        return model

    # --- Cells ---------------------------------------------------------------------------------------------------

    def index(self, sheet: str) -> int:
        return next(i for i, name in enumerate(self.sheets) if name.lower() == sheet.lower())

    def sheet_named(self, pattern: re.Pattern) -> str | None:
        return next((name for name in self.sheets if pattern.match(name.strip())), None)

    def ref(self, text: str, sheet: str) -> Cell | None:
        """A reference alone (Sheet!A1, 'P&L'!$B$4, A1) or a defined name, as one cell, else None."""
        text = text.strip()
        found = REF.match(text)
        if found:
            on = (found.group(1) or "").replace("''", "'") or found.group(2) or sheet
            if not any(name.lower() == on.lower() for name in self.sheets):
                return None
            return Cell(
                self.sheets[self.index(on)],
                int(found.group(4)),
                column_number(found.group(3)),
            )
        if NAME.match(text):
            return self.names.get(text.upper())
        return None

    def value(self, cell: Cell):
        return self.engine.get_cell_value(self.index(cell.sheet), cell.row, cell.column)

    def content(self, cell: Cell) -> str:
        return self.engine.get_cell_content(self.index(cell.sheet), cell.row, cell.column) or ""

    def style(self, cell: Cell) -> dict:
        return self.engine.get_cell_style(self.index(cell.sheet), cell.row, cell.column) or {}

    def bold(self, cell: Cell) -> bool:
        return bool((self.style(cell).get("font") or {}).get("b"))

    def formatted(self, cell: Cell) -> str | None:
        """What the cell shows in its own number format (a date, a currency), or None without one."""
        if str(self.style(cell).get("num_fmt") or "general").lower() == "general":
            return None
        text = self.engine.get_formatted_cell_value(self.index(cell.sheet), cell.row, cell.column)
        return text.replace("-", MINUS, 1) if text.startswith("-") else text

    def error(self, cell: Cell) -> bool:
        return str(self.engine.get_cell_type(self.index(cell.sheet), cell.row, cell.column)).endswith("ErrorValue")

    def size(self, sheet: str) -> tuple[int, int]:
        _min_row, max_row, _min_column, max_column = self.engine.get_sheet_dimensions(self.index(sheet))
        return max_row, max_column

    def rows(self, sheet: str) -> list[list]:
        max_row, max_column = self.size(sheet)
        return [[self.value(Cell(sheet, r, c)) for c in range(1, max_column + 1)] for r in range(1, max_row + 1)]

    def numbers(self) -> dict[str, float]:
        """Every number in the workbook by its address."""
        out = {}
        for sheet in self.sheets:
            for r, row in enumerate(self.rows(sheet), start=1):
                for c, value in enumerate(row, start=1):
                    if isinstance(value, (int, float)) and not isinstance(value, bool):
                        out[Cell(sheet, r, c).address] = float(value)
        return out

    def formula_errors(self, limit: int = 20) -> list[dict]:
        out = []
        for sheet, row, column in self.engine.get_all_cells():
            name = self.sheets[sheet]
            cell = Cell(name, row, column)
            if self.error(cell):
                out.append(
                    {
                        "cell": cell.address,
                        "error": str(self.value(cell)),
                        "formula": self.content(cell),
                    }
                )
                if len(out) >= limit:
                    break
        return out

    # --- What the model holds --------------------------------------------------------------------------------------

    def inputs(self) -> list[Input]:
        """The Inputs sheet's lines: found by their header (Group, Input, Value, Unit); without one, the name in
        column A and the value in B, as the model page reads them."""
        sheet = self.sheet_named(INPUTS_SHEET)
        if not sheet:
            return []
        rows = [(r, row) for r, row in enumerate(self.rows(sheet), start=1) if any(v not in (None, "") for v in row)]
        if not rows:
            return []
        header = [norm(v) if isinstance(v, str) else "" for v in rows[0][1]]

        def column(*names):
            return next((i for i, h in enumerate(header) if h in names), -1)

        label = column("input", "name of input", "assumption", "line")
        value = column("value", "base")
        group = column("group", "section")
        unit = column("unit", "units")
        headed = value >= 0
        if label < 0:
            label = 1 if group == 0 else 0
        if value < 0:
            value = label + 1
        by_cell = {cell.address: name for name, cell in self.names.items()}
        names = {name.upper(): name for name in (e["name"] for e in self.engine.get_defined_name_list())}
        scenario = self.scenario_cell()
        out = []
        for r, row in rows[1:] if headed else rows:
            name = row[label] if label < len(row) else None
            if name in (None, "") or value >= len(row) or row[value] in (None, ""):
                continue
            cell = Cell(sheet, r, value + 1)
            unit_text = str(row[unit]) if 0 <= unit < len(row) and row[unit] is not None else ""
            defined = by_cell.get(cell.address)
            out.append(
                Input(
                    label=str(name).strip(),
                    name=names.get(defined) if defined else None,
                    group=str(row[group]).strip() if 0 <= group < len(row) and row[group] else "",
                    unit=unit_text,
                    value=row[value],
                    cell=cell,
                    target=None,
                    percent=unit_text.strip() == "%",
                    formatted=self.formatted(cell) if isinstance(row[value], (int, float)) else None,
                )
            )
        scenario_now = self.scenario(out, scenario)
        for one in out:
            one.target = self.write_target(one.cell, scenario_now)
        return out

    def reread(self, one: Input) -> None:
        one.value = self.value(one.cell)
        if isinstance(one.value, (int, float)):
            one.formatted = self.formatted(one.cell)

    def scenario_cell(self) -> Cell | None:
        for name, cell in self.names.items():
            if SCENARIO.match(name):
                return cell
        return None

    def scenario(self, inputs: list[Input], cell: Cell | None = None) -> Scenario | None:
        """The input that picks Low, Base or High (1 to 3) and the names of its scenarios: the header of the
        columns its CHOOSE formulas pick between, else the input's own name ("Scenario (1 Low, 2 Base, 3 High)")."""
        own = next(
            (i for i in inputs if SCENARIO.match(i.label) and isinstance(i.value, (int, float))),
            None,
        )
        cell = cell or (own.cell if own else None)
        if not cell:
            return None
        at = self.value(cell)
        if not isinstance(at, (int, float)) or at != int(at) or at < 1:
            return None
        name = next((n for n, c in self.names.items() if c == cell), None)
        options = []
        for sheet_index, row, column in self.engine.get_all_cells():
            formula = self.engine.get_cell_content(sheet_index, row, column) or ""
            picks = self.choose_picks(formula, self.sheets[sheet_index], cell)
            if picks and len(picks) >= 2:
                heads = []
                for pick in picks:
                    target = self.ref(pick, self.sheets[sheet_index])
                    head = self.value(Cell(target.sheet, 1, target.column)) if target else None
                    heads.append(str(head).strip() if head not in (None, "") else "")
                if all(heads):
                    options = heads
                    break
        if len(options) < 2 and own:
            found = re.findall(r"(\d+)\s*[=:-]?\s*([A-Za-z][A-Za-z ]*?)\s*(?=[,;)]|$)", own.label)
            if len(found) >= 2:
                options = [label for _n, label in sorted(found, key=lambda pair: int(pair[0]))]
        if len(options) < 2 or at > len(options):
            return None
        label = own.label if own else (name or "Scenario")
        return Scenario(name=label, cell=cell, options=options, at=int(at))

    def choose_picks(self, formula: str, sheet: str, scenario: Cell) -> list[str] | None:
        """The arguments CHOOSE picks between when its first one is the scenario's cell or name, else None."""
        # IronCalc writes Excel's implicit intersection as @: =@CHOOSE(...)
        found = re.match(r"^=\s*@?\s*CHOOSE\s*\((.*)\)\s*$", formula, re.I | re.S)
        if not found:
            return None
        args = split_args(found.group(1))
        if len(args) < 2 or self.ref(args[0], sheet) != scenario:
            return None
        return args[1:]

    def write_target(self, cell: Cell, scenario: Scenario | None, depth: int = 0) -> Cell | None:
        """Where a change to an input is written: the cell itself when it holds a value; when it only points
        elsewhere (=Scenarios!E2) or picks by the scenario (=CHOOSE(Scenario,B2,C2,D2)), the cell it takes its
        value from for the scenario shown. None when it works its value out."""
        content = self.content(cell)
        if not content.startswith("="):
            return cell
        if depth > 4:
            return None
        body = content[1:].strip().lstrip("@")
        alone = self.ref(body, cell.sheet)
        if alone:
            return self.write_target(alone, scenario, depth + 1)
        if scenario:
            picks = self.choose_picks(content, cell.sheet, scenario.cell)
            if picks and scenario.at <= len(picks):
                pick = self.ref(picks[scenario.at - 1], cell.sheet)
                return self.write_target(pick, scenario, depth + 1) if pick else None
        return None

    def results(self, limit: int = RESULTS) -> list[dict]:
        """The key results the model page shows side by side: the lead sheet's totals and key lines in each of its
        few columns (else its last), at most LEAD_RESULTS of them, then each other sheet's in its last column."""
        skip = {s for s in self.sheets if INPUTS_SHEET.match(s) or SCENARIOS_SHEET.match(s) or CHECKS_SHEET.match(s)}
        rest = [s for s in self.sheets if s not in skip]
        lead = next((s for s in rest if LEAD_SHEET.match(s.strip())), rest[0] if rest else None)
        out = []
        for sheet in [lead] + [s for s in rest if s != lead] if lead else []:
            rows = self.rows(sheet)
            first = next(
                (i for i, row in enumerate(rows) if any(v not in (None, "") for v in row)),
                None,
            )
            if first is None:
                continue
            header = rows[first]
            # A sheet whose line names are all bold (a style, as on a 36-month sheet) marks no totals by bold alone
            named = [r for r, row in enumerate(rows, start=1) if r - 1 != first and row and row[0] not in (None, "")]
            bold_names = bool(named) and sum(1 for r in named if self.bold(Cell(sheet, r, 1))) * 2 > len(named)
            # On the lead sheet the key lines (profit, cash, margins) take their places before other totals
            order = list(enumerate(rows, start=1))
            if sheet == lead:
                order.sort(
                    key=lambda pair: (
                        not (pair[1] and isinstance(pair[1][0], str) and KEY_LINE.match(pair[1][0].strip()))
                    )
                )
            for r, row in order:
                if r - 1 == first or not row or not isinstance(row[0], str) or not row[0].strip():
                    continue
                label = row[0].strip()
                total = self.bold(Cell(sheet, r, 1)) and (
                    not bold_names
                    or any(self.bold(Cell(sheet, r, c)) for c in range(2, len(row) + 1) if row[c - 1] not in (None, ""))
                )
                if not total and not KEY_LINE.match(label):
                    continue
                columns = [
                    c for c, v in enumerate(row) if c > 0 and isinstance(v, (int, float)) and not isinstance(v, bool)
                ]
                if not columns:
                    continue
                picked = columns if sheet == lead and total and len(columns) <= 4 else [columns[-1]]
                if sheet == lead and sum(1 for o in out if o["sheet"] == lead) + len(picked) > LEAD_RESULTS:
                    continue
                for c in picked:
                    head = header[c] if c < len(header) and isinstance(header[c], str) else ""
                    named = f"{label}, {head.strip()}" if head.strip() and len(columns) > 1 else label
                    # A share by its line's name; "discount rate" names a share only beside a share's size
                    percent = bool(PERCENT_LINE.search(label)) and (
                        abs(row[c]) <= 1.5 or bool(SHARE_ALWAYS.search(label))
                    )
                    cell = Cell(sheet, r, c + 1)
                    shown = self.formatted(cell) or number_text(row[c], percent)
                    out.append(
                        {
                            "label": named,
                            "value": row[c],
                            "shown": shown,
                            "cell": cell.address,
                            "percent": percent,
                            "sheet": sheet,
                        }
                    )
                    if len(out) >= limit:
                        return self.in_place(out, lead)
        return self.in_place(out, lead)

    def in_place(self, results: list[dict], lead: str | None) -> list[dict]:
        """Results in the order of their rows: the lead sheet's first, then the other sheets' in the file's order."""
        rank = {name: -1 if name == lead else i for i, name in enumerate(self.sheets)}

        def where(result):
            found = REF.match(result["cell"])
            return rank.get(result["sheet"], 0), int(found.group(4)), column_number(found.group(3))

        return sorted(results, key=where)

    def checks(self) -> list[dict]:
        """The Checks sheet's lines: a check passes with OK (or TRUE), fails with CHECK (or FALSE); a line with a
        number is information."""
        sheet = self.sheet_named(CHECKS_SHEET)
        if not sheet:
            return []
        out = []
        for r, row in enumerate(self.rows(sheet), start=1):
            if r == 1 or not row or not isinstance(row[0], str) or not row[0].strip():
                continue
            value = row[1] if len(row) > 1 else None
            word = str(value).strip().lower() if value is not None else ""
            ok = True if value is True or word in OK_WORDS else False if value is False or word in BAD_WORDS else None
            shown = (
                number_text(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else str(value)
            )
            out.append(
                {
                    "label": row[0].strip(),
                    "value": value,
                    "shown": shown,
                    "ok": ok,
                    "cell": Cell(sheet, r, 2).address,
                }
            )
        return out

    # --- Changes ---------------------------------------------------------------------------------------------------

    def find_input(self, inputs: list[Input], asked: str) -> Input:
        """The input `asked` names: its defined name or its line's name exactly, else the one line whose name starts
        with the words asked, else the one whose name holds them all (then with its group and defined name)."""
        key = norm(asked.replace("_", " "))
        words = key.split()

        def label(i):
            return norm(i.label)

        def everything(i):
            return norm(f"{i.label} {(i.name or '').replace('_', ' ')} {i.group}")

        tries = [
            lambda i: label(i) == key or bool(i.name) and norm(i.name.replace("_", " ")) == key,
            lambda i: bool(words) and label(i).startswith(key),
            lambda i: bool(words) and all(w in label(i).split() for w in words),
            lambda i: bool(words) and all(w in everything(i).split() for w in words),
            lambda i: bool(key) and key in everything(i),
        ]
        close = []
        for test in tries:
            found = [i for i in inputs if test(i)]
            if len(found) == 1:
                return found[0]
            close = close or found
        known = ", ".join(i.label for i in (close or inputs)[:30])
        raise ModelError(f'No single input is called "{asked}". The inputs are: {known}.')

    def set_input(self, inputs: list[Input], scenario: Scenario | None, asked: str, value) -> dict:
        one = self.find_input(inputs, asked)
        if scenario and one.cell == scenario.cell:
            number = scenario_pick(scenario, value)
        else:
            number = parse_value(value, one.percent)
        if one.target is None:
            raise ModelError(
                f"{one.label} is worked out by a formula ({self.content(one.cell)}), so it cannot be set. "
                "Change the inputs it comes from."
            )
        was = one.shown
        index = self.index(one.target.sheet)
        self.engine.update_cell_with_number(index, one.target.row, one.target.column, number)
        self.engine.evaluate()
        self.reread(one)
        return {
            "label": one.label,
            "name": one.name,
            "before": was,
            "after": one.shown,
            "cell": one.target.address,
        }

    def set_cell(self, asked: str, value) -> dict:
        """Types `value` into a cell named by its sheet and address ("Revenue!B4", "'P&L'!C7"), as the model page
        does (OF7): read as Excel reads it in the cell's own format, so 15 or "15%" in a percentage cell is 15%, and
        the cell keeps its format. A cell holding a formula is never typed over."""
        sheet, _, at = asked.strip().rpartition("!")
        sheet = sheet.strip()
        if len(sheet) > 1 and sheet[0] == sheet[-1] == "'":
            sheet = sheet[1:-1].replace("''", "'")
        found = ADDRESS.match(at.strip())
        on = next((name for name in self.sheets if name.lower() == sheet.lower()), None)
        if not found or not on:
            raise ModelError(f'"{asked}" names no cell of this model. The sheets are: {", ".join(self.sheets)}.')
        cell = Cell(on, int(found.group(2)), column_number(found.group(1)))
        content = self.content(cell)
        if content.startswith("="):
            raise ModelError(
                f"{cell.address} holds a formula ({content}), so it cannot be typed over. Change the cells it comes from."
            )
        index = self.index(cell.sheet)
        if self.engine.get_formatted_cell_value(index, cell.row, cell.column) == "" and not content:
            kind = "empty"
        else:
            kind = {"Text": "text", "LogicalValue": "bool"}.get(
                str(self.engine.get_cell_type(index, cell.row, cell.column)).split(".")[-1], "number"
            )
        fmt = str(self.style(cell).get("num_fmt") or "general")
        typed = typed_input(value, fmt, kind)
        was = self.shown_cell(cell)
        if typed == "":
            self.engine.clear_cell_contents(index, cell.row, cell.column)
        else:
            self.engine.set_user_input(index, cell.row, cell.column, typed)
        self.engine.evaluate()
        line = "" if cell.column == 1 else str(self.value(Cell(cell.sheet, cell.row, 1)) or "").strip()
        return {
            "label": f"{line} ({cell.address})" if line else cell.address,
            "name": None,
            "before": was,
            "after": self.shown_cell(cell),
            "cell": cell.address,
        }

    def shown_cell(self, cell: Cell) -> str:
        """A cell as the model page shows it: in its own format, else as EVY writes numbers."""
        value = self.value(cell)
        formatted = self.formatted(cell)
        if formatted is not None and value not in (None, ""):
            return formatted
        if isinstance(value, bool):
            return "TRUE" if value else "FALSE"
        if isinstance(value, (int, float)):
            return number_text(value)
        return "empty" if value in (None, "") else str(value)

    def xlsx(self) -> bytes:
        return bytes(self.engine.to_xlsx())


class ModelError(Exception):
    """Something the caller asked that the model cannot do; the message says why, for a person."""


def split_args(text: str) -> list[str]:
    args, depth, quoted, current = [], 0, False, ""
    for char in text:
        if char == '"':
            quoted = not quoted
        elif not quoted and char == "(":
            depth += 1
        elif not quoted and char == ")":
            depth -= 1
        elif not quoted and char == "," and depth == 0:
            args.append(current.strip())
            current = ""
            continue
        current += char
    args.append(current.strip())
    return args


MULTIPLIERS = {
    "k": 1e3,
    "thousand": 1e3,
    "m": 1e6,
    "mn": 1e6,
    "million": 1e6,
    "bn": 1e9,
    "billion": 1e9,
}


def parse_value(value, percent: bool) -> float:
    """A value as a person says or types it: 50000, "50,000", "€18", "1.5 million", "40%". On a share's line,
    40 and "40%" are 40% (0.4); 0.4 stays 0.4."""
    if isinstance(value, bool):
        raise ModelError("Give the input a number.")
    if isinstance(value, (int, float)):
        number, said_percent = float(value), False
    else:
        text = str(value).strip().lower().replace("−", "-").replace("–", "-")
        text = re.sub(r"\b(eur|euros?|usd|dollars?|gbp|pounds?)\b|[€$£\s]", "", text)
        text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)
        said_percent = text.endswith("%") or text.endswith("percent")
        text = re.sub(r"(%|percent)$", "", text)
        found = re.match(r"^([-+]?(?:\d+\.?\d*|\.\d+))(k|thousand|mn|m|million|bn|billion)?$", text)
        if not found:
            raise ModelError(f'"{value}" is no number.')
        number = float(found.group(1)) * MULTIPLIERS.get(found.group(2) or "", 1)
    if said_percent or (percent and abs(number) > 1):
        number = float(f"{number / 100:.12g}")
    return int(number) if number == int(number) and abs(number) < 1e15 else number


def scenario_pick(scenario: Scenario, value) -> int:
    """A scenario by its name ("High") or its number (3)."""
    text = str(value).strip().lower()
    for i, option in enumerate(scenario.options, start=1):
        if option.lower() == text:
            return i
    try:
        at = int(float(text))
    except ValueError:
        at = 0
    if 1 <= at <= len(scenario.options):
        return at
    raise ModelError(f"The scenario is one of {', '.join(scenario.options)}.")


# --- Typing into a cell (OF7), as the model page reads it (services/web/src/lib/model/model.ts readTyped) ------------

MONTH_WORD = re.compile(
    r"^(jan(uary)?|feb(ruary)?|mar(ch)?|apr(il)?|may|june?|july?|aug(ust)?|sept?(ember)?|oct(ober)?|nov(ember)?|dec(ember)?)$",
    re.IGNORECASE,
)
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
LOOKS_TYPED = re.compile(r"^[\d+\-.$€£¥(='@]|^(true|false)$", re.IGNORECASE)


def format_kind(fmt: str) -> str:
    """percent, date, time, text (Excel's "@") or number."""
    f = re.sub(r"\[(h+|m+|s+)\]", r"\1", fmt.lower())
    f = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.|_.|\*.', "", f).split(";")[0]
    if f.strip() == "@":
        return "text"
    if f == "general":
        return "number"
    if re.search(r"[dy]", f) or ("m" in f and not re.search(r"[hs]", f)):
        return "date"
    if re.search(r"[hs]", f):
        return "time"
    return "percent" if "%" in f else "number"


def tidy(n: float):
    n = float(f"{n:.15g}")
    return int(n) if n == int(n) and abs(n) < 1e15 else n


def typed_number(text: str):
    """(number, ended in %) as a person types it: "1,234.5", "€1,200", "(1,200)", "15%"; None when it is no number."""
    text = re.sub(r"\s", "", text.strip().replace("−", "-").replace("–", "-"))
    negative = bool(re.match(r"^\(.*\)$", text))
    if negative:
        text = text[1:-1]
    text = re.sub(r"^([-+]?)[€$£¥]", r"\1", text)
    text = re.sub(r"[€$£¥]$", "", text)
    percent = text.endswith("%")
    if percent:
        text = text[:-1]
    if "," in text:
        if not re.match(r"^[-+]?\d{1,3}(,\d{3})+(\.\d*)?$", text):
            return None
        text = text.replace(",", "")
    if not re.match(r"^[-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?$", text, re.IGNORECASE):
        return None
    n = float(text)
    return (-n if negative else n), percent


def time_number(text: str):
    found = re.match(r"^(\d{1,2}):(\d{2})(?::(\d{2}(?:\.\d+)?))?\s*(am|pm)?$", text.strip(), re.IGNORECASE)
    if not found:
        return None
    hours, minutes, seconds = int(found.group(1)), int(found.group(2)), float(found.group(3) or 0)
    if found.group(4):
        if not 1 <= hours <= 12:
            return None
        hours = hours % 12 + (12 if found.group(4).lower() == "pm" else 0)
    if hours > 23 or minutes > 59 or seconds >= 60:
        return None
    return (hours * 3600 + minutes * 60 + seconds) / 86400


def date_number(typed: str, fmt: str = "d/m/yyyy"):
    """A date as Excel's day number: 2026-12-14, 14/12/2026 (month first when the format puts it first), 14 Dec 2026,
    Dec 14, 2026, 14-Dec-26 or Dec 2026, with a time after it if any; None when it is no date."""
    import datetime

    text = re.sub(r"\s+", " ", typed.strip())
    time = 0.0
    clock = re.search(r"\s(\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:\s*[ap]m)?)$", text, re.IGNORECASE)
    if clock:
        t = time_number(clock.group(1))
        if t is None:
            return None
        time, text = t, text[: clock.start()].strip()
    f = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", fmt.lower())
    month_first = "m" in f and "d" in f and f.index("m") < f.index("d")
    this_year = str(datetime.date.today().year)

    def full(year: str) -> int:
        n = int(year)
        return n if len(year) == 4 else (2000 + n if n < 30 else 1900 + n)

    def month(word: str):
        return MONTHS.index(word[:3].lower()) + 1 if MONTH_WORD.match(word) else None

    if m := re.match(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$", text):
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    elif m := re.match(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})$", text):
        a, b = int(m.group(1)), int(m.group(2))
        d, mo = (b, a) if month_first else (a, b)
        y = full(m.group(3))
    elif m := re.match(r"^(\d{1,2})[ -]([a-z]{3,9})\.?(?:[ ,-]+(\d{4}|\d{2}))?$", text, re.IGNORECASE):
        d, mo, y = int(m.group(1)), month(m.group(2)), full(m.group(3) or this_year)
    elif m := re.match(r"^([a-z]{3,9})\.? (\d{1,2})(?:,? (\d{4}|\d{2}))?$", text, re.IGNORECASE):
        mo, d, y = month(m.group(1)), int(m.group(2)), full(m.group(3) or this_year)
    elif m := re.match(r"^([a-z]{3,9})\.?[ -](\d{4})$", text, re.IGNORECASE):
        mo, d, y = month(m.group(1)), 1, int(m.group(2))
    else:
        return None
    if not mo or y < 1900 or y > 9999:
        return None
    try:
        day = datetime.date(y, mo, d)
    except ValueError:
        return None
    return tidy((day - datetime.date(1899, 12, 30)).days + time)


def typed_input(value, fmt: str, kind: str) -> str:
    """What a person typed into a cell, as the input the engine takes, read as Excel reads it in the cell's format.
    `kind`: what the cell holds now (number, text, bool or empty); a number cell takes a number. "" empties it."""
    if isinstance(value, bool):
        value = "TRUE" if value else "FALSE"
    text = str(value).strip()
    if text == "":
        return ""
    if text.startswith("="):
        raise ModelError("A formula cannot be typed into a cell here. Give a value.")
    shape = format_kind(fmt)

    def words(t: str) -> str:
        return f"'{t}" if LOOKS_TYPED.match(t) else t

    if shape == "text":
        return words(text)
    if re.match(r"^(true|false)$", text, re.IGNORECASE) and kind != "number":
        return text.upper()
    if shape in ("date", "time"):
        day = date_number(text, fmt) if shape == "date" else time_number(text)
        plain = typed_number(text)
        if day is not None:
            return str(day)
        if plain and not plain[1]:
            return str(tidy(plain[0]))
        if kind == "number":
            raise ModelError(
                "The cell holds a date. Give one such as 14 Dec 2026."
                if shape == "date"
                else "The cell holds a time. Give one such as 14:30."
            )
        return words(text)
    number = typed_number(text)
    if number:
        n, percent = number
        return str(tidy(n / 100 if percent or (shape == "percent" and abs(n) >= 1) else n))
    if kind == "number":
        raise ModelError(f'"{value}" is no number, and the cell holds a number.')
    if kind == "bool":
        raise ModelError("The cell holds TRUE or FALSE. Give one of them.")
    return words(text)


ADDRESS = re.compile(r"^\$?([A-Z]{1,3})\$?(\d+)$", re.IGNORECASE)


def is_cell(asked: str) -> bool:
    """A cell named by its sheet and address ("Revenue!B4", "'Balance sheet'!C7"), never an input's name."""
    sheet, mark, at = asked.strip().rpartition("!")
    return bool(mark and sheet.strip() and ADDRESS.match(at.strip()))


def result_pairs(results_before: list[dict], results_after: list[dict]) -> dict[int, int]:
    """Each result's place in the version before, by sheet and cell, so two lines with the same name on different
    sheets never trade values. A line whose row moved is found by its name, when its sheet has that name once."""
    by_cell = {(r["cell"], r["label"]): at for at, r in enumerate(results_before)}
    pairs = {}
    for at, result in enumerate(results_after):
        found = by_cell.get((result["cell"], result["label"]))
        if found is not None:
            pairs[at] = found

    def once(results: list[dict], left: set[int]) -> dict[tuple[str, str], int]:
        seen: dict[tuple[str, str], list[int]] = {}
        for at, r in enumerate(results):
            seen.setdefault((r["sheet"], r["label"]), []).append(at)
        return {key: ats[0] for key, ats in seen.items() if len(ats) == 1 and ats[0] in left}

    taken = set(pairs.values())
    before_once = once(results_before, {at for at in range(len(results_before)) if at not in taken})
    after_once = once(results_after, {at for at in range(len(results_after)) if at not in pairs})
    for key, at in after_once.items():
        if key in before_once:
            pairs[at] = before_once[key]
    return pairs


def result_names(results: list[dict]) -> list[str]:
    """Each result's name as shown: a name that comes again takes its sheet, "EVY keeps, Heavy (No AI plan)", and
    its cell when that sheet has it twice too. The first, the lead sheet's, keeps the plain name."""
    names = []
    seen: set[str] = set()
    for r in results:
        name = r["label"]
        if name in seen:
            name = f"{r['label']} ({r['sheet']})"
            if name in seen:
                name = f"{r['label']} ({r['cell']})"
        seen.add(r["label"])
        seen.add(name)
        names.append(name)
    return names


def moved(before: Model, after: Model, results_before: list[dict], results_after: list[dict]) -> dict:
    """What moved from one version to the next: how many numbers, and each key result that moved, "Operating
    profit, Year 1: 266,752 → 281,004"."""
    was = before.numbers()
    now = after.numbers()
    count = sum(
        1
        for address, value in now.items()
        if address in was and abs(value - was[address]) > 1e-9 * max(1, abs(was[address]))
    )
    pairs = result_pairs(results_before, results_after)
    names_before = result_names(results_before)
    names_after = result_names(results_after)
    lines = []
    for at, result in enumerate(results_after):
        prior = results_before[pairs[at]] if at in pairs else None
        if not prior or not isinstance(prior["value"], (int, float)):
            continue
        if abs(result["value"] - prior["value"]) <= 1e-9 * max(1, abs(prior["value"])):
            continue
        text = f"{names_after[at]}: {prior['shown']} → {result['shown']}"
        if any(line["text"] == text for line in lines):
            continue
        lines.append(
            {
                "label": names_after[at],
                "before": prior["shown"],
                "after": result["shown"],
                "cell": result["cell"],
                "text": text,
            }
        )
    # Profit, cash and margins first: the lines a person and a spoken answer start with
    lines.sort(key=lambda line: (not MOVED_FIRST.match(line["label"]), not KEY_LINE.match(line["label"])))
    added = [names_after[at] for at in range(len(results_after)) if at not in pairs]
    kept = set(pairs.values())
    gone = [names_before[at] for at in range(len(results_before)) if at not in kept]
    return {
        "count": count,
        "results": lines,
        "new_results": added,
        "gone_results": gone,
        "new_sheets": [s for s in after.sheets if s not in before.sheets],
        "gone_sheets": [s for s in before.sheets if s not in after.sheets],
    }


def summary(model: Model) -> dict:
    inputs = model.inputs()
    scenario = model.scenario(inputs, model.scenario_cell())
    return {
        "sheets": model.sheets,
        "inputs": [i.as_dict() for i in inputs if not (scenario and i.cell == scenario.cell)],
        "scenario": {
            "label": scenario.name,
            "options": scenario.options,
            "at": scenario.at,
            "shown": scenario.options[scenario.at - 1],
            "cell": scenario.cell.address,
        }
        if scenario
        else None,
        "results": model.results(),
        "checks": model.checks(),
        "errors": model.formula_errors(),
    }


def problems(answer: dict) -> list[str]:
    """What needs fixing before the person sees the model."""
    out = []
    if not answer["inputs"]:
        out.append("No Inputs sheet with a Value column: put every assumption there (Group, Input, Value, Unit, Name).")
    out += [f"{e['cell']} gives {e['error']} ({e['formula']})" for e in answer["errors"]]
    out += [f"Check failing: {c['label']} ({c['shown']})" for c in answer["checks"] if c["ok"] is False]
    unnamed = [i["label"] for i in answer["inputs"] if not i["name"]]
    if unnamed:
        out.append(f"Inputs without a named cell: {', '.join(unnamed[:10])}")
    return out


def run(
    data: bytes,
    changes: list[tuple[str, object]] | None = None,
    before: bytes | None = None,
) -> dict:
    """What EVY's server asks: the model's summary; with `changes`, the model after them with the new file and
    what moved; with `before`, what moved since that version."""
    model = Model.load(data)
    if changes:
        start = summary(model)
        done = []
        for asked, value in changes:
            if is_cell(asked):
                done.append(model.set_cell(asked, value))
                continue
            inputs = model.inputs()
            done.append(model.set_input(inputs, model.scenario(inputs, model.scenario_cell()), asked, value))
        answer = summary(model)
        changed = Model.load(model.xlsx())
        answer["changed"] = done
        answer["moved"] = moved(Model.load(data), changed, start["results"], answer["results"])
        answer["file"] = model.xlsx()
        return answer
    answer = summary(model)
    if before:
        old = Model.load(before)
        answer["moved"] = moved(old, model, summary(old)["results"], answer["results"])
    return answer


# --- Command line ----------------------------------------------------------------------------------------------------


def print_summary(answer: dict) -> None:
    if answer.get("scenario"):
        s = answer["scenario"]
        print(f"Scenario: {s['shown']} (of {', '.join(s['options'])})")
    print("Inputs:")
    for i in answer["inputs"]:
        unit = f" {i['unit']}" if i["unit"] and i["unit"] not in ("%", "EUR", "€") else ""
        name = f" [{i['name']}]" if i["name"] else ""
        fixed = "" if i["settable"] else " (worked out)"
        print(f"  {i['label']}{name}: {i['shown']}{unit}{fixed}")
    print("Key results:")
    for r in answer["results"]:
        print(f"  {r['label']}: {r['shown']}")
    if answer["checks"]:
        print("Checks:")
        for c in answer["checks"]:
            mark = {True: "ok  ", False: "FAIL", None: "    "}[c["ok"]]
            print(f"  {mark} {c['label']}: {c['shown']}")
    for line in problems(answer):
        print(f"Problem: {line}")


def print_moved(answer: dict) -> None:
    m = answer["moved"]
    print(f"{m['count']} numbers moved.")
    for line in m["results"]:
        print(f"  {line['text']}")
    for key, words in (
        ("new_sheets", "New sheets"),
        ("gone_sheets", "Sheets removed"),
        ("new_results", "New results"),
        ("gone_results", "Results gone"),
    ):
        if m[key]:
            print(f"{words}: {', '.join(m[key])}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--json", action="store_true", help="the whole answer as JSON")
    # --json also after the command: `evy_model.py check model.xlsx --json`
    both = argparse.ArgumentParser(add_help=False)
    both.add_argument(
        "--json",
        action="store_true",
        default=argparse.SUPPRESS,
        help="the whole answer as JSON",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", parents=[both], help="inputs, key results, checks and errors")
    check.add_argument("file")
    change = commands.add_parser("set", parents=[both], help="change inputs and say what moved")
    change.add_argument("file")
    change.add_argument("changes", nargs="+", help='"Input=value", by the input\'s name or line')
    change.add_argument("-o", "--out", help="where to write the changed model (default: over the file)")
    compare = commands.add_parser("moved", parents=[both], help="what moved between two versions")
    compare.add_argument("before")
    compare.add_argument("after")
    args = parser.parse_args(argv)

    try:
        if args.command == "check":
            answer = run(open(args.file, "rb").read())
        elif args.command == "set":
            pairs = []
            for change_text in args.changes:
                if "=" not in change_text:
                    parser.error(f'"{change_text}" is no Input=value')
                asked, value = change_text.split("=", 1)
                pairs.append((asked.strip(), value.strip()))
            answer = run(open(args.file, "rb").read(), pairs)
            with open(args.out or args.file, "wb") as file:
                file.write(answer.pop("file"))
        else:
            answer = run(open(args.after, "rb").read(), before=open(args.before, "rb").read())
    except ModelError as e:
        print(e, file=sys.stderr)
        return 2

    if args.json:
        answer.pop("file", None)
        print(json.dumps(answer, indent=2, ensure_ascii=False, default=str))
    else:
        for line in answer.get("changed", []):
            print(f"Set {line['label']}: {line['before']} → {line['after']} (written to {line['cell']})")
        if "moved" in answer:
            print_moved(answer)
        if args.command == "check" or args.command == "set":
            print_summary(answer)
    return 1 if args.command in ("check", "set") and problems(answer) else 0


if __name__ == "__main__":
    sys.exit(main())
