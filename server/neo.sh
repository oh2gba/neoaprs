#!/usr/bin/env bash
# Look after Neo, the help and feedback conversation, on neo.oh2gba.eu over SFTP, since the host has
# no shell. server/neo/private/neo.php keeps its folder in private/neo/ and the chats in neo/c/, which a
# program reads through neo/read.php with its chat's key.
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
#   server/neo.sh unkey WHO         forget the key of its chat (an installation whose data folder came
#                                   back from an older backup): the next key that comes is the chat's
#   server/neo.sh off               Claude is not asked: every line gets the fixed thank-you and waits
#                                   for us (the file private/neo/off)
#   server/neo.sh on                Claude answers again
#
# A reply is uploaded to private/neo/outbox/ and neo/tick.php is asked to put it into the chat.
# The site's login, read with the settings of server/lib.sh; its paths are relative to its folder.
case "${1:-}" in -h|--help) awk 'NR>1 && /^#/ {sub(/^# ?/, ""); print; next} NR>1 {exit}' "$0"; exit 0 ;; esac
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"  # server/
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
  block|unblock|unkey) [ $# -eq 1 ] || usage "$command needs WHO"; who="$(hash_of "$1")" ;;
  list) [ $# -le 1 ] || usage "list takes a number at most"; count="${1:-20}"; [[ "$count" =~ ^[1-9][0-9]{0,4}$ ]] || usage "not a number: $count" ;;
  off|on) [ $# -eq 0 ] || usage "$command takes nothing more" ;;
  "") usage "nothing to do" ;;
  *) usage "unknown command $command" ;;
esac

# shellcheck source=server/lib.sh
. "$ROOT/lib.sh"
server_login
REMOTE="$REMOTE_ROOT"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

# A file of the site into $WORK as NAME: empty when the server has none (curl's exit 78), a stop on
# any other failure.
fetch() {
  local code=0
  fcurl -sS --max-time 60 -o "$WORK/$2" "$SFTP$REMOTE/$1" 2>/dev/null || code=$?
  if [ "$code" -eq 78 ]; then
    : > "$WORK/$2"
  elif [ "$code" -ne 0 ]; then
    echo "neo.sh: $1 could not be read (curl exit $code); nothing was changed" >&2
    exit 1
  fi
}
upload() { fcurl -sS --max-time 60 --ftp-create-dirs -T "$1" "$SFTP$REMOTE/$2" >/dev/null; }

case "$command" in
  reply)
    printf '%s' "$2" > "$WORK/reply.txt"
    # uploaded as .part and renamed when whole: tick.php takes only *.txt
    name="private/neo/outbox/$who.$(date +%s).txt"
    fcurl -sS --max-time 60 --ftp-create-dirs -T "$WORK/reply.txt" -Q "-rename $REMOTE/$name.part $REMOTE/$name" \
      "$SFTP$REMOTE/$name.part" >/dev/null
    if curl -fsS --max-time 30 -X POST "$TICK" >/dev/null; then
      echo "put into the chat ${who:0:8}"
    else
      echo "uploaded; it goes into the chat ${who:0:8} at the next tick"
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
  unkey)
    removed=()
    for f in "private/neo/keys/$who" "neo/c/$who.keyed"; do
      if fcurl -sS --max-time 60 -Q "rm $REMOTE/$f" "$SFTP$REMOTE/" >/dev/null 2>&1; then removed+=("$f"); fi
    done
    if [ "${#removed[@]}" -eq 0 ]; then
      echo "neo.sh: neither the key nor the mark of ${who:0:8} could be removed (not there, or no connection): nothing was changed" >&2
      exit 1
    fi
    echo "unkeyed: ${who:0:8} (removed: ${removed[*]}); its next key is the chat's" ;;
  off)
    : > "$WORK/off"
    upload "$WORK/off" private/neo/off
    echo "off: every line gets the fixed thank-you and waits for us" ;;
  on)
    fcurl -sS --max-time 60 -Q "*rm $REMOTE/private/neo/off" "$SFTP$REMOTE/" >/dev/null
    echo "on: Claude answers" ;;
esac
