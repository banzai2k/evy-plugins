---
name: models
description: How to build, change and check a financial model EVY keeps (an Excel file with formulas that EVY computes on its model page). Use when the person asks for a financial model, a forecast, a budget with assumptions, a business case, a P&L or cash plan, scenarios or a sensitivity, or asks to change or explain a model EVY already holds.
---

# Financial models in EVY

EVY keeps a financial model as a real .xlsx file, every sheet and formula, in the space's Tables. Its model page computes it in the browser with IronCalc, lists the inputs beside every sheet, lets the person change an input and see every number move, switch Low, Base and High, and click any number to see how it is worked out. The person never writes a formula: you build and change the structure, they play with the inputs.

## Model or table?

- **A model** when numbers follow from assumptions someone may change: revenue from visitors times price, costs, a P&L, cash and runway, scenarios, a sensitivity. Build an .xlsx with formulas.
- **A table** (a CSV) for facts that only sit side by side: a list of competitors, prices found, a research matrix, a schedule.

## The file

Build it with openpyxl (`pip install openpyxl`). EVY reads its meaning from these conventions, so keep to them.

- **Inputs** sheet, first: one row per assumption with the columns `Group`, `Input`, `Value`, `Unit`, `Name`. `Input` is the line's name in plain words ("Visitors, first season"), `Unit` is `EUR` (or the currency), `%`, or a word (`visitors`, `months`, `people`). A share is a decimal (0.15) with unit `%`. Every value is a named cell (Excel's defined name on the Inputs value cell, as the `Name` column says, such as `Visitors_Y1`), and formulas refer to inputs by their name, never by a typed number or the Inputs cell's address. References inside a calculation sheet (`B7-B16`) are fine.
- **Scenarios** sheet, when the person wants cases: columns `Input`, `Low`, `Base`, `High`, `Live`; `Live` is `=CHOOSE(Scenario,B2,C2,D2)`; the Inputs line then points at it (`=Scenarios!E2`) and a named input `Scenario` (1, 2 or 3) picks the case. The page turns it into the Low, Base, High switch and writes a changed input into the shown case's column.
- In openpyxl a name is `wb.defined_names["Visitors_Y1"] = DefinedName("Visitors_Y1", attr_text="Inputs!$C$3")` (from `openpyxl.workbook.defined_name`), and a sheet name with a sign or a space is quoted in formulas: `'P&L'!B14`.
- **Calculation sheets**: the lead one is called `P&L` or `Summary` (the page opens on it), then `Cash`, and months or other detail as needed. Row 1 names the columns (`Line`, `Year 1`, `Year 2`, or months); column A names each line. One formula per line, copied across the columns; a `Year` row (1, 2, 3) under the header lets growth read it (`(1+Growth)^(B$2-1)`). A line whose first column differs (opening cash is `Starting_cash` in the first year, the closing cash before it after that) keeps its first formula and copies the second one across. Make total lines bold (`Revenue`, `Costs`, `Operating profit`, `Closing cash`): bold lines are the key results the page and EVY's tools report. Keep the lead sheet to three or four bold lines: its totals fill at most nine of the fourteen key results, and the rest come from the other sheets (closing cash, lowest cash, NPV).
- **Checks** sheet, last: columns `Check`, `Result`, `Detail`; each check gives `"OK"` or `"CHECK"`, such as `=IF(MIN(Cash!B8:E8)>=0,"OK","CHECK")`. Always: cash never below zero (with yearly columns, add a `Lowest cash` line for a dip inside a year, such as a fit-out paid on day one), revenue minus costs equals profit, shares between 0 and 1, scenario is 1 to 3 when there are scenarios, subtotals add up to totals. Add a `Checks failing` line (`=COUNTIF(B2:B6,"CHECK")`).
- Months roll up into years with `SUMIFS` on a year row; a sensitivity is left to EVY's page (it draws the grid from the model itself).
- Leave out: macros, pivot tables, Excel's data tables, conditional formatting, external links, array formulas, `OFFSET` and `INDIRECT`. Styling beyond bold totals and number formats is not needed.

### Functions

These cover almost every small-business and startup model, and EVY computes all of them the same in the browser and on its server: `SUM`, `AVERAGE`, `MIN`, `MAX`, `ROUND`, `ABS`, `IF`, `AND`, `OR`, `IFERROR`, `SUMIF`, `SUMIFS`, `COUNTIF`, `SUMPRODUCT`, `INDEX`, `MATCH`, `XLOOKUP`, `CHOOSE`, `DATE`, `EDATE`, `EOMONTH`, `YEAR`, `MONTH`, `NPV`, `IRR`, `PMT`, plus arithmetic, ranges, references across sheets and named cells. Use another function only when you have checked it computes (below).

## Check it with EVY's engine

openpyxl writes formulas without values, so you cannot see your numbers until something computes them. Compute and check them with `evy_model.py`, the script in this skill's folder (in a session without this plugin, `read_model` without an id gives it). It runs IronCalc, the engine of EVY's model page, so the numbers it prints are the numbers the person will see.

```
pip install ironcalc==0.9.1
python3 evy_model.py check model.xlsx          # inputs, key results, checks, formula errors; exit 1 on a problem
python3 evy_model.py set model.xlsx "Visitors=50000" -o try.xlsx   # try an input, see what moves
python3 evy_model.py moved before.xlsx after.xlsx                  # what moved between two versions
```

`check` and `set` exit 1 while a check fails or a formula gives an error; add `--json` for the whole answer. `set` says which cell it wrote: an input the scenario picks is written into the shown case's column, as the page does.

Fix every `Problem:` line before you hand the model over: a formula error (`#NAME?` means a function or a name it does not know), a failing check, an input without a named cell. Then try one or two inputs with `set` and see that the results move the way the business would (more visitors, more revenue). Keep the script and test files in your run folder, never in the space folder.

## Hand it over

- **A new model**: list the .xlsx as an output of your report. EVY keeps it whole in Tables and opens it on its model page.
- **A new version of a model EVY holds** (a new line, a new sheet, a fix): `read_model` with its note id gives its inputs and results and a `file_url` for the file as it is now, with any inputs the person changed on the page. Download it into your run folder, edit that file with openpyxl, check it, and save it with `save_file_version` on the same note id. Its history keeps the version before, and the upload's answer says what moved.
- **Only inputs change** ("set visitors to 50,000", "try High"): use `set_model_input`, never a new file. EVY writes the value where the page would, recomputes and says what moved. The person can also type inputs on the model page or say them to Talk to EVY.
- **A typed cell changes** (any workbook, with or without an Inputs sheet): `set_model_input` with `cell` ("Revenue!B4") in place of `input`; the value is read in that cell's own format, and a cell holding a formula is refused. `evy_model.py set model.xlsx "Revenue!B4=15%"` tries it locally. The person can also change any typed cell on the model page.

## Say what moved

After any change, say in your report what moved, in the words the tools give: "Operating profit, Year 1: 266,752 → 281,004". The headline names the change and the result that matters most ("Added merchandise: operating profit Year 1 rises to 281,004"). The model page shows the same lines under the model until the next change. When nothing a key result shows moved, say so.

When the person asks why a number is what it is, read the model with `read_model` and answer from its lines and inputs; the model page's explain card shows the same working.
