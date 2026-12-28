# Shared by EVY's hooks and header helper: where EVY is and this agent's token, read from the env file EVY Desktop
# writes when it pairs this Mac (EVY_URL and COMPASS_AGENT_TOKENS, "name:token,..."). Plain bash 3.2 and the tools
# every Mac has; no git, which on a Mac without Apple's developer tools would offer to install them.

# EVY for Windows and a server keep that file in ~/.evy/runner (in Git Bash on a PC, ~ is the person's own folder):
# it is read where the Mac's file is not there.
EVY_ENV_FILE="${EVY_RUNNER_ENV:-$HOME/Library/Application Support/EVY/Runner/.env}"
if [ -z "${EVY_RUNNER_ENV:-}" ] && [ ! -r "$EVY_ENV_FILE" ] && [ -r "$HOME/.evy/runner/.env" ]; then
  EVY_ENV_FILE="$HOME/.evy/runner/.env"
fi
# EVY for Windows always keeps it in the person's profile, while a firm's PC may start Git Bash with ~ on another drive.
if [ -z "${EVY_RUNNER_ENV:-}" ] && [ -n "${USERPROFILE:-}" ] && [ -r "${USERPROFILE//\\//}/.evy/runner/.env" ]; then
  EVY_ENV_FILE="${USERPROFILE//\\//}/.evy/runner/.env"
fi

# The value of KEY in the env file, without surrounding quotes.
#
# Bash built-ins only: on a PC every grep, sed or tr is a new Git Bash process, a virus scanner looks at each, and the
# headers helper (which Claude Code gives ten seconds) came to nearly nine seconds.
evy_env_value() {
  [ -r "$EVY_ENV_FILE" ] || return 1
  local line rest value="" found=""
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line#"${line%%[![:space:]]*}"}"
    case "$line" in "$1"*) ;; *) continue ;; esac
    rest="${line#"$1"}"
    rest="${rest#"${rest%%[![:space:]]*}"}"
    case "$rest" in =*) value="${rest#=}"; found=1 ;; esac
  done < "$EVY_ENV_FILE"
  [ -n "$found" ] || return 1
  value="${value#"${value%%[![:space:]]*}"}"
  value="${value%"${value##*[![:space:]]}"}"
  case "$value" in \"*|\'*) value="${value#?}" ;; esac
  case "$value" in *\"|*\') value="${value%?}" ;; esac
  [ -n "$value" ] && printf '%s' "$value"
}

# EVY's address without a path, from EVY_URL (".../runner").
evy_base() {
  local url
  url="$(evy_env_value EVY_URL || evy_env_value COMPASS_URL)" || return 1
  url="${url%/}"
  printf '%s' "${url%/runner}"
}

# The token of this Mac's agent of kind $1 (claude-code, codex): the one paired with that kind, else the one named
# like it, else the only one.
evy_token() {
  local kind="$1" tokens kinds name pair
  local IFS=$' \t\n,'
  tokens="$(evy_env_value COMPASS_AGENT_TOKENS)" || tokens=""
  kinds="$(evy_env_value COMPASS_AGENT_KINDS)" || kinds=""
  name=""
  for pair in $kinds; do
    [ "${pair#*:}" = "$kind" ] && { name="${pair%%:*}"; break; }
  done
  [ -z "$name" ] && case "$kind" in claude-code) name=claude ;; *) name="$kind" ;; esac
  for pair in $tokens; do
    [ "${pair%%:*}" = "$name" ] && { printf '%s' "${pair#*:}"; return 0; }
  done
  case "$tokens" in
    *,*) ;;
    *:*) printf '%s' "${tokens#*:}"; return 0 ;;
  esac
  [ "$kind" = "claude-code" ] && evy_env_value COMPASS_CLAUDE_TOKEN
}

# The repository's main folder when $1 is a git worktree (its .git is a file naming .../.git/worktrees/<name>).
evy_repo_folder() {
  local dir="$1" gitdir parent
  while [ -n "$dir" ] && [ "$dir" != "/" ]; do
    if [ -f "$dir/.git" ]; then
      gitdir="$(sed -n 's/^gitdir:[[:space:]]*//p' "$dir/.git" | head -n 1)"
      case "$gitdir" in */.git/worktrees/*) printf '%s' "${gitdir%/.git/worktrees/*}" ;; esac
      return 0
    fi
    [ -d "$dir/.git" ] && return 0
    # A Windows path ("C:\Users\me") has no "/", so dirname gives "." and then "." again: stop when it stops changing.
    parent="${dir%/*}"
    [ -z "$parent" ] && parent="/"
    [ "$parent" = "$dir" ] && break
    dir="$parent"
  done
}

# Whether $1 sits in a git repository.
evy_in_git() {
  local dir="$1" parent
  while [ -n "$dir" ] && [ "$dir" != "/" ]; do
    [ -e "$dir/.git" ] && return 0
    parent="${dir%/*}"
    [ -z "$parent" ] && parent="/"
    [ "$parent" = "$dir" ] && break
    dir="$parent"
  done
  return 1
}

# $1 as a JSON string.
evy_json() {
  local s="$1" c
  s="${s//\\/\\\\}"
  s="${s//\"/\\\"}"
  # Control characters (tab, newline, ...) go, as before.
  for c in $'\001' $'\002' $'\003' $'\004' $'\005' $'\006' $'\007' $'\010' $'\011' $'\012' $'\013' $'\014' $'\015' \
    $'\016' $'\017' $'\020' $'\021' $'\022' $'\023' $'\024' $'\025' $'\026' $'\027' $'\030' $'\031' $'\032' $'\033' \
    $'\034' $'\035' $'\036' $'\037'; do
    s="${s//"$c"/}"
  done
  printf '"%s"' "$s"
}

# One value of the JSON in $2 at key path $1 ("task.outputs.0.path"), printed raw: a string as it is, a number or
# true/false as text, a list as how many items it holds. A missing or null value prints nothing and fails. macOS's
# plutil where it exists, as always; elsewhere (a Linux build box has no plutil, PIC1) jq, else python3.
EVY_JQ_RAW='reduce ($p | split(".")[]) as $k (.;
  if type == "array" and ($k | test("^[0-9]+$")) then .[$k | tonumber]
  elif type == "object" and has($k) then .[$k]
  else error("missing") end)
| if type == "array" then length elif type == "string" or type == "number" or type == "boolean" then tostring
  else error("missing") end'
EVY_PY_RAW='import json, sys
value = json.load(sys.stdin)
for key in sys.argv[1].split("."):
    if isinstance(value, list) and key.isdigit() and int(key) < len(value):
        value = value[int(key)]
    elif isinstance(value, dict) and key in value:
        value = value[key]
    else:
        sys.exit(1)
if value is None or isinstance(value, dict):
    sys.exit(1)
if isinstance(value, bool):
    value = "true" if value else "false"
elif isinstance(value, list):
    value = str(len(value))
elif not isinstance(value, str):
    value = json.dumps(value)
sys.stdout.write(value)'
evy_json_get() {
  local value
  if command -v plutil >/dev/null 2>&1; then
    # plutil prints a missing key's error on stdout, so a failed read must give nothing.
    value="$(printf '%s' "$2" | plutil -extract "$1" raw -o - - 2>/dev/null)" || return 1
  elif command -v jq >/dev/null 2>&1; then
    value="$(printf '%s' "$2" | jq -r --arg p "$1" "$EVY_JQ_RAW" 2>/dev/null)" || return 1
  elif command -v python3 >/dev/null 2>&1; then
    value="$(printf '%s' "$2" | PYTHONIOENCODING=utf-8 python3 -I -c "$EVY_PY_RAW" "$1" 2>/dev/null)" || return 1
  else
    return 1
  fi
  printf '%s' "$value"
}

# The SHA-256 of file $1 in hex: shasum on a Mac, sha256sum where shasum is missing.
evy_sha256() {
  if command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | cut -d ' ' -f 1; else sha256sum "$1" | cut -d ' ' -f 1; fi
}

# Whether this machine has a way to read JSON for evy_json_get.
evy_json_ready() {
  command -v plutil >/dev/null 2>&1 || command -v jq >/dev/null 2>&1 || command -v python3 >/dev/null 2>&1
}

# A string field of the hook's JSON input on stdin, saved in EVY_INPUT ("session_id", "cwd", ...).
evy_field() {
  printf '%s' "$EVY_INPUT" | tr -d '\n' | sed -n "s/.*\"$1\"[[:space:]]*:[[:space:]]*\"\([^\"]*\)\".*/\1/p" | head -n 1
}

# Where the hooks of one session keep what they need between turns.
evy_session_dir() {
  local id
  id="$(printf '%s' "$1" | tr -cd 'A-Za-z0-9_-')"
  [ -n "$id" ] && printf '%s' "${TMPDIR:-/tmp}/evy-sessions/$id"
}

# This plugin's version, from its manifest, which the hooks name to EVY (TK2).
evy_plugin_version() {
  local manifest="$EVY_PLUGIN_ROOT/.claude-plugin/plugin.json"
  local line rest
  [ -r "$manifest" ] || return 0
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in
      *'"version"'*:*'"'*)
        rest="${line#*\"version\"}"
        rest="${rest#*:}"
        rest="${rest#*\"}"
        printf '%s' "${rest%%\"*}"
        return 0
        ;;
    esac
  done < "$manifest"
}

# This session's id where the agent hands it to its helpers (Claude Code does), for EVY to tie tool calls to the
# tasks the session claimed.
evy_session_id() {
  local id="${EVY_SESSION_ID:-${CLAUDE_CODE_SESSION_ID:-}}" kept="" i c
  for ((i = 0; i < ${#id} && i < 200; i++)); do
    c="${id:i:1}"
    case "$c" in [A-Za-z0-9_.:-]) kept="$kept$c" ;; esac
  done
  printf '%s' "$kept"
}

# Which agent process runs this hook: the pid and start time of the nearest ancestor named claude (or codex), so a
# session the app restarted (after an interrupt, or when it frees memory) reads as a new process although its session
# id stays. EVY_AGENT_PROCESS overrides it (tests). Nothing when no such ancestor is found: a hook that cannot tell
# says nothing rather than every turn.
evy_agent_process() {
  if [ -n "${EVY_AGENT_PROCESS:-}" ]; then printf '%s' "$EVY_AGENT_PROCESS"; return 0; fi
  local pid="$PPID" comm
  for _ in 1 2 3 4 5 6; do
    case "$pid" in '' | *[!0-9]* | 0 | 1) return 0 ;; esac
    comm="$(ps -o comm= -p "$pid" 2>/dev/null)"
    case "$comm" in
      *claude* | *codex*) printf '%s %s' "$pid" "$(ps -o lstart= -p "$pid" 2>/dev/null | tr -s ' ')"; return 0 ;;
    esac
    pid="$(ps -o ppid= -p "$pid" 2>/dev/null | tr -d ' ')"
  done
  return 0
}

# On stdout, once for each new agent process of session dir $1: EVY's tools connect a moment after a restarted agent
# starts its first turn, so they can be missing from the tool list then. Claude Code's ToolSearch waits for servers
# that are still connecting; Codex has no such search, so it hears nothing.
evy_restart_note() {
  local dir="$1" now
  [ "$EVY_KIND" = "claude-code" ] || return 0
  now="$(evy_agent_process)"
  [ -n "$now" ] || return 0
  [ "$now" = "$(cat "$dir/agent-process" 2>/dev/null)" ] && return 0
  printf '%s' "$now" > "$dir/agent-process"
  printf '%s\n' "EVY: this agent process just started, so EVY's tools may still be connecting and missing from your tool list. If they are, load them with ToolSearch (query \"select:mcp__plugin_evy_planner__save_note\"), which waits for servers that are connecting, before you tell the person EVY is unavailable."
}

# The tasks session $1 claimed, as the hook after claim_task wrote them (QC7), comma separated.
evy_claimed_tasks() {
  local dir
  dir="$(evy_session_dir "$1")" || return 0
  [ -s "$dir/claimed" ] || return 0
  grep -E '^[0-9a-f-]{36}$' "$dir/claimed" | tail -n 20 | paste -sd, -
}

# Tells EVY a turn of session $1 started or ended ($2), for the tasks it claimed, in the background: never holds up
# the turn. $3 is the folder.
evy_presence() {
  local session="$1" state="$2" folder="$3" base token
  [ -n "$session" ] || return 0
  base="$(evy_base)" || return 0
  token="$(evy_token "$EVY_KIND")" || return 0
  [ -n "$token" ] || return 0
  # The token goes to curl on stdin, never on its command line where other processes could read it.
  set -- curl -sS -K - --max-time 4 -o /dev/null --data-urlencode "session=$session" --data-urlencode "state=$state" \
    --data-urlencode "kind=chat" --data-urlencode "folder=$folder" --data-urlencode "plugin=$(evy_plugin_version)" \
    --data-urlencode "tasks=$(evy_claimed_tasks "$session")" "$base/runner/api/presence"
  if [ "${EVY_SHIP_WAIT:-}" = "1" ]; then
    printf 'header = "Authorization: Bearer %s"\n' "$token" | "$@" 2>/dev/null
  else
    (printf 'header = "Authorization: Bearer %s"\n' "$token" | "$@") </dev/null >/dev/null 2>&1 &
  fi
  return 0
}

# What is new in EVY for session $1 in folder $2 since it last heard (the session folder's `since`), on stdout,
# nothing when nothing is or EVY is out of reach (after 4 seconds at most). Moves `since` on and stamps `news-at`
# (seconds) for the hook after a tool call (PLG2). The first call of a session only starts the clock.
evy_news() {
  local session="$1" folder="$2" dir now since base token body status
  dir="$(evy_session_dir "$session")" || return 0
  mkdir -p "$dir"
  now="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  since="$(cat "$dir/since" 2>/dev/null)"
  date +%s > "$dir/news-at"
  if [ -z "$since" ]; then
    printf '%s' "$now" > "$dir/since"
    return 0
  fi
  base="$(evy_base)" || return 0
  token="$(evy_token "$EVY_KIND")" || return 0
  [ -n "$token" ] || return 0
  # The token goes to curl on stdin, never on its command line where other processes could read it.
  body="$(printf 'header = "Authorization: Bearer %s"\n' "$token" | curl -sS -K - --max-time 4 -G -w '\n%{http_code}' \
    --data-urlencode "folder=$folder" --data-urlencode "repo_folder=$(evy_repo_folder "$folder")" \
    --data-urlencode "session=$session" --data-urlencode "since=$since" --data-urlencode "kind=chat" \
    "$base/runner/api/news" 2>/dev/null)" || return 0
  status="${body##*$'\n'}"
  case "$status" in 200|204) printf '%s' "$now" > "$dir/since" ;; *) return 0 ;; esac
  [ "$status" = "200" ] && printf '%s\n' "${body%$'\n'*}"
  return 0
}

# The task a run works on (MSG1): EVY_TASK_ID, which the runner sets, else the id that starts the name of the run's
# trash folder (EVY_TRASH, ".../<task id>-<started>"), which runners from before EVY_TASK_ID set. Fails when neither.
evy_run_task() {
  local id="${EVY_TASK_ID:-}"
  if [ -z "$id" ] && [ -n "${EVY_TRASH:-}" ]; then
    id="${EVY_TRASH##*/}"
    id="${id:0:36}"
  fi
  case "$id" in
    [0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]-*-*-*-*) [ "${#id}" = 36 ] && printf '%s' "$id" ;;
    *) return 1 ;;
  esac
}

# What others wrote on a run's task since the run took it (MSG1): the person's replies, helpers' posts and EVY's lines,
# each once (EVY marks what it handed over). $1 is the run's folder. Prints nothing when nothing waits or EVY is out of
# reach.
evy_run_news() {
  local folder="$1" base token task body status
  base="$(evy_base)" || return 0
  token="$(evy_token "$EVY_KIND")" || return 0
  [ -n "$token" ] || return 0
  task="$(evy_run_task)" || task=""
  # The token goes to curl on stdin, never on its command line where other processes could read it.
  body="$(printf 'header = "Authorization: Bearer %s"\n' "$token" | curl -sS -K - --max-time 4 -G -w '\n%{http_code}' \
    --data-urlencode "folder=$folder" --data-urlencode "task=$task" --data-urlencode "kind=run" \
    "$base/runner/api/news" 2>/dev/null)" || return 0
  status="${body##*$'\n'}"
  [ "$status" = "200" ] && printf '%s\n' "${body%$'\n'*}"
  return 0
}

# $1 as the inside of a JSON string for an agent's context: backslashes, quotes and tabs escaped with sed (awks differ
# on backslashes), the lines joined with \n, other control characters dropped.
evy_json_text() {
  local tab
  tab="$(printf '\t')"
  printf '%s' "$1" | tr -d '\000-\010\013-\037' | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' -e "s/$tab/\\\\t/g" |
    awk 'NR > 1 { printf "%s", "\\n" } { printf "%s", $0 }'
}

_evy_here="${BASH_SOURCE[0]}"
case "$_evy_here" in */*) _evy_here="${_evy_here%/*}" ;; *) _evy_here="." ;; esac
EVY_PLUGIN_ROOT="$(cd "$_evy_here/.." && pwd)"
unset _evy_here

# The agent kind these scripts serve: Codex's wrappers in codex/ set EVY_AGENT_KIND=codex.
EVY_KIND="${EVY_AGENT_KIND:-claude-code}"
