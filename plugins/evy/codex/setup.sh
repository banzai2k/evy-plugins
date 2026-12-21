#!/bin/bash
# Gives Codex EVY's skill (in its skills folder), EVY's tools and its start-of-session, prompt, after-each-tool (steps and news) and end-of-turn hooks, in
# ~/.codex/config.toml between EVY's markers, replacing what an earlier run wrote there and touching nothing else.
# Codex runs a hook only after the person trusts it once in /hooks, and again after every change to it. Untested until CX1 (Codex on a new Mac).
# Usage: codex/setup.sh   (from the installed plugin; reads EVY's address from EVY Desktop's env file)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
. "$ROOT/bin/evy-lib.sh"

base="$(evy_base)" || { echo "EVY is not set up on this Mac: pair it in EVY Desktop first." >&2; exit 1; }
config="${CODEX_HOME:-$HOME/.codex}/config.toml"
mkdir -p "$(dirname "$config")"
touch "$config"
outside="$(awk -v s="# >>> EVY" -v e="# <<< EVY" 'index($0,s)==1{skip=1} !skip{print} index($0,e)==1{skip=0}' "$config")"
if printf '%s\n' "$outside" | grep -q '^\[mcp_servers\.evy\]'; then
  echo "$config already has an [mcp_servers.evy] of its own: remove it (codex mcp remove evy), then run this again." >&2
  exit 1
fi

start="# >>> EVY (written by EVY's setup; edits here are replaced)"
end="# <<< EVY"
block="$start
[mcp_servers.evy]
url = \"$base/mcp\"
http_headers_helper = \"$ROOT/codex/evy-headers\"

[[hooks.SessionStart]]
matcher = \"startup|clear|compact\"
[[hooks.SessionStart.hooks]]
type = \"command\"
command = \"$ROOT/codex/evy-session-start\"
timeout = 15

[[hooks.UserPromptSubmit]]
[[hooks.UserPromptSubmit.hooks]]
type = \"command\"
command = \"$ROOT/codex/evy-prompt\"
timeout = 8

[[hooks.Stop]]
[[hooks.Stop.hooks]]
type = \"command\"
command = \"$ROOT/codex/evy-stop\"
timeout = 10

[[hooks.PreToolUse]]
[[hooks.PreToolUse.hooks]]
type = \"command\"
command = \"$ROOT/bin/evy-guard-folders\"
timeout = 10

[[hooks.PreToolUse]]
[[hooks.PreToolUse.hooks]]
type = \"command\"
command = \"$ROOT/codex/evy-merge-check\"
timeout = 10

[[hooks.PostToolUse]]
[[hooks.PostToolUse.hooks]]
type = \"command\"
command = \"$ROOT/codex/evy-step\"
timeout = 10

[[hooks.PostToolUse]]
[[hooks.PostToolUse.hooks]]
type = \"command\"
command = \"$ROOT/codex/evy-turn-news\"
timeout = 8

[[hooks.PostToolUse]]
[[hooks.PostToolUse.hooks]]
type = \"command\"
command = \"$ROOT/codex/evy-documents\"
timeout = 30
$end"

kept="$(awk -v s="$start" -v e="$end" '$0==s{skip=1} !skip{print} $0==e{skip=0}' "$config")"
printf '%s\n\n%s\n' "${kept%$'\n'}" "$block" > "$config.evy-tmp"
mv "$config.evy-tmp" "$config"

# EVY's skill, the same file Claude Code reads from this plugin (JT1), in Codex's skills folder. A skill there that
# EVY did not write (no .evy-managed beside it) stays as it is.
skill="$(dirname "$config")/skills/evy"
if [ ! -f "$skill/SKILL.md" ] || [ -f "$skill/.evy-managed" ]; then
  mkdir -p "$skill"
  cp "$ROOT/skills/evy/SKILL.md" "$skill/SKILL.md.evy-tmp"
  mv "$skill/SKILL.md.evy-tmp" "$skill/SKILL.md"
  echo "Written by EVY. Delete this file to keep your own SKILL.md here." > "$skill/.evy-managed"
fi
# EVY's models skill with the script that checks a model with the model page's engine (FM6), the same way
models="$(dirname "$config")/skills/evy-models"
if [ ! -f "$models/SKILL.md" ] || [ -f "$models/.evy-managed" ]; then
  mkdir -p "$models"
  for file in SKILL.md evy_model.py; do
    cp "$ROOT/skills/models/$file" "$models/$file.evy-tmp"
    mv "$models/$file.evy-tmp" "$models/$file"
  done
  chmod +x "$models/evy_model.py"
  echo "Written by EVY. Delete this file to keep your own SKILL.md here." > "$models/.evy-managed"
fi
# EVY's findable skill with its references (FD2): Findable's writing on the person's own plan
findable="$(dirname "$config")/skills/evy-findable"
if [ ! -f "$findable/SKILL.md" ] || [ -f "$findable/.evy-managed" ]; then
  mkdir -p "$findable/references"
  for file in SKILL.md references/questions.md references/moves.md references/page-rules.md references/background.md; do
    cp "$ROOT/skills/findable/$file" "$findable/$file.evy-tmp"
    mv "$findable/$file.evy-tmp" "$findable/$file"
  done
  echo "Written by EVY. Delete this file to keep your own SKILL.md here." > "$findable/.evy-managed"
fi
# EVY's quick-site skill (CX3): publish a new quick page or site on a temporary link the person can claim
quick="$(dirname "$config")/skills/evy-quick-site"
if [ ! -f "$quick/SKILL.md" ] || [ -f "$quick/.evy-managed" ]; then
  mkdir -p "$quick"
  cp "$ROOT/skills/quick-site/SKILL.md" "$quick/SKILL.md.evy-tmp"
  mv "$quick/SKILL.md.evy-tmp" "$quick/SKILL.md"
  echo "Written by EVY. Delete this file to keep your own SKILL.md here." > "$quick/.evy-managed"
fi
echo "EVY added to $config and its skill to $skill. Open Codex and trust EVY's hooks in /hooks."
