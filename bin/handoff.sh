# shellcheck shell=bash
# The hand-off both halves share, sourced by bin/worldpoint: the toast, the
# failure line, the Markdown report written whole or copied, and the Ask agent
# launcher. One copy of what the two older plugins' report scripts each had
# (docs/space-decisions.md D33, D66).
# It never removes a file but its own temp files and, a day on, the files it
# wrote for an AI (handoff_clear_old).

# The glyph on every toast, U+F250 (fa-hourglass_o), as UTF-8 bytes: $'\u…'
# needs a UTF-8 locale, and a launch may have none. A toast paints a font
# glyph in the theme's colour, and the light cone has none; this hourglass,
# bars and open cones, is the font's nearest to it, and the toast's font
# (monospace, JetBrainsMono Nerd Font) has it (M45).
handoff_glyph=$'\xef\x89\x90'
handoff_app="Worldpoint"
handoff_tag=worldpoint

# --app-name and -u always: the default app name, omarchy-action, would break
# through Do Not Disturb (Disk Space D66). notify-send when Omarchy's sender
# is missing; nothing when neither is there.
# Under the test suite nothing that writes or hands off runs on the real
# account's folders (M282): a scratch environment that sets HOME and keeps
# the session's XDG_STATE_HOME would write the real state. Asked only under
# the suite, so a real run starts no process for it. Exits 3, saying so.
handoff_never_real() {
  [[ ${WORLDPOINT_TESTING:-} == 1 ]] || return 0
  "$python" -I "$plugin/python/standins.py" "$1" || exit 3
}

handoff_notify() {
  omarchy-notification-send --app-name "$handoff_app" -u normal -g "$handoff_glyph" "$@" >/dev/null 2>&1 ||
    notify-send -a "$handoff_app" -u normal "$@" >/dev/null 2>&1 || true
}

# One short reason on the toast; the whole error goes to the journal.
handoff_fail() {
  local reason=$1 detail=${2:-}
  [[ -n $detail ]] && logger -t "$handoff_tag" -- "$detail" 2>/dev/null
  handoff_notify "Report failed" "$reason${detail:+ Details: journalctl -t $handoff_tag}"
  exit 1
}

# The last line of a command's complaint: its stderr file, else its stdout's.
handoff_complaint() {
  local msg
  msg=$(tail -n 1 "$1" 2>/dev/null)
  [[ -z $msg ]] && msg=$(tail -n 1 "$2" 2>/dev/null)
  printf '%s' "${msg:-the engine failed}"
}

# handoff_folder DIR: DIR is there. Worldpoint's own state folder is made
# private (M223): under the usual umask one made here, before the first
# tick, was open for every account to list. Any other folder, and every
# folder above, is the user's and keeps their umask. One that is there
# already is left as it is: the tick sets an older one private.
handoff_folder() {
  if [[ -n ${state:-} && $1 == "$state" ]]; then
    mkdir -p -m 700 "$1"
  else
    mkdir -p "$1"
  fi
}

# handoff_clear_old: the files earlier hand-offs wrote for an AI (figures,
# plans, reports), once they are over a day old (M238). Each holds app,
# file and folder names, nothing reads one once its AI has, and without
# this every started row left its files for good. Only a plain file
# directly in Worldpoint's own state folder, only by a hand-off's exact
# name (or its temp copy's): never a folder, never a link, never an engine's
# file. It stops nothing: what cannot be removed is left.
handoff_old=86400
handoff_task_name='task-[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{6}(-[0-9]+)?-[a-z-]+\.json'
handoff_report_name='report-[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{6}\.md'
handoff_clear_old() {
  local file name now written
  [[ -n ${state:-} && -d $state ]] || return 0
  now=$(date +%s) || return 0
  for file in "$state"/task-*.json "$state"/report-*.md "$state"/.task-*.tmp "$state"/.report-*.tmp; do
    [[ -f $file && ! -L $file ]] || continue
    name=${file##*/}
    [[ $name =~ ^($handoff_task_name|$handoff_report_name)$ ||
      $name =~ ^\.($handoff_task_name|$handoff_report_name)\.[A-Za-z0-9]{6}\.tmp$ ]] || continue
    written=$(stat -c %Y -- "$file" 2>/dev/null) || continue
    ((now - written > handoff_old)) || continue
    rm -f -- "$file" 2>/dev/null || true # own-file: a hand-off file Worldpoint wrote over a day ago
  done
  return 0
}

# handoff_write PATH CMD...: CMD's stdout to PATH, through a temp file in the
# same folder, so the rename is atomic and never leaves a partial file. On a
# failure nothing is left and the toast carries the complaint.
handoff_write() {
  local path=$1 dir tmp err msg
  shift
  dir=$(dirname "$path")
  handoff_folder "$dir" || handoff_fail "Cannot create $dir."
  tmp=$(mktemp "$dir/.$(basename "$path").XXXXXX.tmp") || handoff_fail "Cannot write in $dir."
  err=$(mktemp) || {
    rm -f "$tmp" # own-file: the temp file made above
    handoff_fail "No temp file."
  }
  if ! "$@" >"$tmp" 2>"$err"; then
    msg=$(handoff_complaint "$err" "$tmp")
    rm -f "$tmp" "$err" # own-file: the temp files made above
    handoff_fail "The report could not be written." "$msg"
  fi
  rm -f "$err" # own-file: the temp file made above
  if ! mv -f "$tmp" "$path"; then # own-file: the temp file made above, put in its place
    rm -f "$tmp" # own-file: the temp file made above
    handoff_fail "Cannot save $path."
  fi
}

# handoff_copy CMD...: CMD's stdout to the clipboard, whole or not at all.
handoff_copy() {
  local out err msg
  out=$(mktemp) && err=$(mktemp) || handoff_fail "No temp file."
  if ! "$@" >"$out" 2>"$err"; then
    msg=$(handoff_complaint "$err" "$out")
    rm -f "$out" "$err" # own-file: the temp files made above
    handoff_fail "The report could not be written." "$msg"
  fi
  if ! wl-copy <"$out"; then
    rm -f "$out" "$err" # own-file: the temp files made above
    handoff_fail "The clipboard refused it."
  fi
  rm -f "$out" "$err" # own-file: the temp files made above
  # a body like the other toasts', so it has their size and icon (Disk Space D68)
  handoff_notify "Report copied" "On the clipboard as Markdown"
}

# Why no agent can open, as one line for the card; nothing when one can
# (M64). The same two checks as handoff_agent_ready, without its toast.
handoff_agent_reason() {
  local agent
  agent=$(omarchy-default-agent 2>/dev/null)
  if [[ -z $agent ]]; then
    echo "No AI is chosen yet. Use Copy report."
  elif ! command -v -- "$agent" >/dev/null &&
    ! { [[ $agent == openclaw ]] && omarchy-pkg-present openclaw >/dev/null 2>&1; }; then
    echo "Your AI ($agent) is not installed. Use Copy report."
  fi
}

# Two checks made before anything is written, the two Omarchy's own launcher
# makes: no AI chosen, or the chosen one not installed. It says either on
# stderr only, which from the bar's detached launch is no sign at all.
handoff_agent_ready() {
  local agent
  agent=$(omarchy-default-agent 2>/dev/null)
  if [[ -z $agent ]]; then
    handoff_notify "No AI chosen — use Copy report" "Choose one in Omarchy menu › Install › AI"
    return 1
  fi
  # OpenClaw's package stands in for its command, as in Omarchy's launcher
  if ! command -v -- "$agent" >/dev/null &&
    ! { [[ $agent == openclaw ]] && omarchy-pkg-present openclaw >/dev/null 2>&1; }; then
    handoff_notify "Your AI ($agent) is not installed — use Copy report" \
      "Choose another in Omarchy menu › Install › AI"
    return 1
  fi
}

# Whether the default AI may run a plan's commands itself once the user said
# yes: Claude alone, which Worldpoint starts in its ask-first mode, where
# each command that changes something meets Claude Code's own prompt
# (handoff_open_agent, M183). Every other AI is told to show them.
handoff_plans_first() {
  [[ $(omarchy-default-agent 2>/dev/null) == claude ]] && command -v claude >/dev/null
}

# handoff_launch AGENT HOME_ENV COMMAND...: an AI's window the way
# Omarchy's own launcher opens it: the same window class, the same account home, and
# ~/Work instead of $HOME (an AI never remembers trust for $HOME).
handoff_launch() {
  local agent=$1 home_env=$2 pin home launch=()
  shift 2
  pin="OMARCHY_AGENT_${agent^^}_HOME"
  if [[ -v $pin && ${!home_env:-} == "${!pin}" ]]; then
    unset "$home_env"
  fi
  unset "$pin"
  [[ $PWD == "$HOME" && -d $HOME/Work ]] && cd "$HOME/Work"
  if [[ -z ${!home_env:-} ]]; then
    home=$(omarchy-agent-account-home "$agent" 2>/dev/null)
    launch=(env -u "$home_env" "$pin=$home")
    [[ -n $home ]] && launch+=("$home_env=$home")
  fi
  exec omarchy-launch-tui --app-id=org.omarchy.agent "${launch[@]}" "$@"
}

# Claude Code's ask-first mode by its own name: "manual" where this Claude
# has it, "default" on an older one. Named outright on every launch, so the
# user's own default mode (it may be to ask nothing) never applies.
handoff_claude_ask_first() {
  # (no grep: a launch from the bar may have a bare PATH)
  if [[ $(claude --help 2>/dev/null) == *'"manual"'* ]]; then echo manual; else echo default; fi
}

# handoff_paste PROMPT: the prompt to the clipboard, for the user to paste
# into the AI they chose, and nothing opened (M182). The report or the
# figures it names are written by now. It ends the script: a caller counts
# on handoff_open_agent never coming back.
handoff_paste() {
  printf '%s' "$1" | wl-copy || handoff_fail "The clipboard refused it."
  handoff_notify "Prompt copied — paste it into your AI" \
    "Worldpoint opens only Claude Code and Grok itself, in a mode that asks first"
  exit 0
}

# handoff_open_agent PROMPT [act RULE...]: the default AI, with the prompt,
# only in a mode of its own that stops to ask (M92, M182). Omarchy's own
# launcher starts most AIs free to run commands unasked, so Worldpoint
# never opens one through it: it starts the two it knows an enforced mode
# for itself, and opens no other.
#   Claude  a task that only reads, and the plain Ask: plan mode, as before
#           (Disk Space's D33). A task that acts (`act`): its ask-first
#           mode, with RULEs: what the task may read, and the few commands
#           that only read, wait or write Worldpoint's own bookkeeping.
#           Every command that changes the user's files, apps or settings
#           is on no list: it meets Claude Code's own approval, every time
#           (M183). Tried headless on Claude Code 2.1.332. For 1.0.3 the
#           flags were read again in 2.1.357's own --help and are there
#           as written; they were not tried again: that round started
#           no AI. Try them before changing how one starts.
#   Grok    its ask-first mode (`--permission-mode default`), for every
#           hand-off: it had run in "always-approve".
# Any other AI, and one of these two whose command is missing, is opened
# by the user: the prompt goes to the clipboard (handoff_paste). A flag
# for another AI that nobody tried here would be a guess, so there is none.
handoff_open_agent() {
  local prompt=$1 mode=${2:-read} rules=("${@:3}") flags=()
  case "$(omarchy-default-agent 2>/dev/null)" in
    claude)
      command -v claude >/dev/null || handoff_paste "$prompt"
      if [[ $mode == act ]]; then
        flags=(--permission-mode "$(handoff_claude_ask_first)")
        ((${#rules[@]})) && flags+=(--allowedTools "${rules[@]}")
      else
        flags=(--permission-mode plan)
      fi
      handoff_launch claude CLAUDE_CONFIG_DIR claude "${flags[@]}" -- "$prompt"
      ;;
    grok)
      command -v grok >/dev/null || handoff_paste "$prompt"
      handoff_launch grok GROK_HOME grok --permission-mode default -- "$prompt"
      ;;
    *) handoff_paste "$prompt" ;;
  esac
}
