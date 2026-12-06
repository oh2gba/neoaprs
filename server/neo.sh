#!/usr/bin/env bash
# Look after Neo, the help and feedback conversation, on neo.oh2gba.eu over SFTP, since the host has
# no shell. server/neo/private/neo.php keeps its folder in private/neo/ and the chats in neo/c/.
#
#   server/neo.sh reply WHO TEXT    put our own line into the chat of WHO (the installation id, 32 hex,
#                                   or its SHA-256, 64 hex, as the mails name it); a chat that does not
#                                   exist yet is made, so any installation can be reached
#   server/neo.sh list [N]          the last N lines of the list (default 20): when, kind, installation,
#                                   the line and what was replied
#   server/neo.sh block WHO         refuse the lines of an installation in Neo and Sked, whatever call
#                                   it uses (private/ids/blocked.txt); its Sked lines are taken out at
#                                   the next refresh
#   server/neo.sh unblock WHO       take its lines again
#   server/neo.sh off               Claude is not asked: every line gets the fixed thank-you and waits
#                                   for us (the file private/neo/off)
#   server/neo.sh on                Claude answers again
#
# A reply is uploaded to private/neo/outbox/ and neo/tick.php is asked to put it into the chat.
# Credentials come from Bitwarden Secrets Manager (ftp_server/ftp_login/ftp_pw); the token is the
# first line of a .secrets file: SECRETS_FILE, else the first one found searching upwards, else
# ../../oh2gba/.secrets.
case "${1:-}" in -h|--help) awk 'NR>1 && /^#/ {sub(/^# ?/, ""); print; next} NR>1 {exit}' "$0"; exit 0 ;; esac
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"  # server/
REMOTE="${PROJECT_PAGE_REMOTE:-/public_html/neo}"
TICK="https://neo.oh2gba.eu/neo/tick.php"

usage() { echo "neo.sh: $1 (see --help)" >&2; exit 2; }

# The chat's name of WHO: the hash of an id, or a hash as it is.
hash_of() {
  if [[ "$1" =~ ^[0-9a-f]{32}$ ]]; then printf '%s' "$1" | sha256sum | cut -d' ' -f1
  elif [[ "$1" =~ ^[0-9a-f]{64}$ ]]; then printf '%s\n' "$1"
  else usage "not an installation id or its hash: $1"; fi
}

command="${1:-}"
[ $# -gt 0 ] && shift
case "$command" in
  reply) [ $# -eq 2 ] && [ -n "$2" ] || usage "reply needs WHO and a text"; who="$(hash_of "$1")" ;;
  block|unblock) [ $# -eq 1 ] || usage "$command needs WHO"; who="$(hash_of "$1")" ;;
  list) [ $# -le 1 ] || usage "list takes a number at most"; count="${1:-20}"; [[ "$count" =~ ^[1-9][0-9]{0,4}$ ]] || usage "not a number: $count" ;;
  off|on) [ $# -eq 0 ] || usage "$command takes nothing more" ;;
  "") usage "nothing to do" ;;
  *) usage "unknown command $command" ;;
esac

ENVFILE="${SECRETS_FILE:-$(d="$ROOT"; until [ -f "$d/.secrets" ] || [ "$d" = / ]; do d="$(dirname "$d")"; done; echo "${d%/}/.secrets")}"
[ -f "$ENVFILE" ] || [ -n "${SECRETS_FILE:-}" ] || ENVFILE="$ROOT/../../oh2gba/.secrets"  # a named file that is missing is never replaced by another one
[ -f "$ENVFILE" ] || { echo "no .secrets file (set SECRETS_FILE)" >&2; exit 1; }
BWS="${BWS:-$(command -v bws || echo "$HOME/.local/bin/bws")}"
export BWS_ACCESS_TOKEN="${BWS_ACCESS_TOKEN:-$(grep -v '^#' "$ENVFILE" | head -1 | tr -d '\r\n')}"
_all=""
sec() { [ -n "$_all" ] || _all="$("$BWS" secret list -o json --color no)"; python3 -c "import json,sys;print([s['value'] for s in json.load(sys.stdin) if s['key']=='$1'][0])" <<<"$_all"; }
FH=$(sec ftp_server); FU=$(sec ftp_login); FP=$(sec ftp_pw)
# The login goes to curl as a config on stdin, never on its command line.
quote() { local s=${1//\\/\\\\}; printf '%s' "${s//\"/\\\"}"; }
CURL_USER="user = \"$(quote "$FU"):$(quote "$FP")\""
fcurl() { curl -K - "$@" <<<"$CURL_USER"; }

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

# A file of the site into $WORK as NAME: empty when the server has none (curl's exit 78), a stop on
# any other failure.
fetch() {
  local code=0
  fcurl -sS --max-time 60 -o "$WORK/$2" "sftp://$FH$REMOTE/$1" 2>/dev/null || code=$?
  if [ "$code" -eq 78 ]; then
    : > "$WORK/$2"
  elif [ "$code" -ne 0 ]; then
    echo "neo.sh: $1 could not be read (curl exit $code); nothing was changed" >&2
    exit 1
  fi
}
upload() { fcurl -sS --max-time 60 --ftp-create-dirs -T "$1" "sftp://$FH$REMOTE/$2" >/dev/null; }

case "$command" in
  reply)
    printf '%s' "$2" > "$WORK/reply.txt"
    # uploaded as .part and renamed when whole: tick.php takes only *.txt
    name="private/neo/outbox/$who.$(date +%s).txt"
    fcurl -sS --max-time 60 --ftp-create-dirs -T "$WORK/reply.txt" -Q "-rename $REMOTE/$name.part $REMOTE/$name" \
      "sftp://$FH$REMOTE/$name.part" >/dev/null
    if curl -fsS --max-time 30 -X POST "$TICK" >/dev/null; then
      echo "put into the chat ${who:0:8}: https://neo.oh2gba.eu/neo/c/$who.json"
    else
      echo "uploaded; it goes into the chat ${who:0:8} at the next tick: https://neo.oh2gba.eu/neo/c/$who.json"
    fi ;;
  list)
    fetch private/neo/list.jsonl list.jsonl
    tail -n "$count" "$WORK/list.jsonl" | python3 -c '
import json, sys
for row in sys.stdin:
    try:
        r = json.loads(row)
    except ValueError:
        continue
    print("%s  %-9s %s  %s" % (r.get("at"), r.get("kind"), str(r.get("hash", ""))[:8], " ".join(str(r.get("line", "")).split())))
    print("    -> %s" % " ".join(str(r.get("reply", "")).split()))
' ;;
  block|unblock)
    fetch private/ids/blocked.txt blocked.txt
    grep -vx "$who" "$WORK/blocked.txt" > "$WORK/kept.txt" || true
    [ "$command" = unblock ] || echo "$who" >> "$WORK/kept.txt"
    upload "$WORK/kept.txt" private/ids/blocked.txt
    echo "${command}ed: ${who:0:8}" ;;
  off)
    : > "$WORK/off"
    upload "$WORK/off" private/neo/off
    echo "off: every line gets the fixed thank-you and waits for us" ;;
  on)
    fcurl -sS --max-time 60 -Q "*rm $REMOTE/private/neo/off" "sftp://$FH$REMOTE/" >/dev/null
    echo "on: Claude answers" ;;
esac
