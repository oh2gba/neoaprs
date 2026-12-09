#!/usr/bin/env bash
# Upload the version page, and with --site the project page, to the project's host with the site's
# own login (server/lib.sh), whose folder is the site's: every path below is relative to it.
#
#   server/deploy.sh          # the version page (version.php, latest.php, log/.htaccess):
#                             #   neo.oh2gba.eu/version.php (the old address oh2gba.eu/neoaprs/ is
#                             #   one redirect file put there once; nothing is uploaded to it)
#   server/deploy.sh --site   # first, in a session of its own, the rules that close private/ and
#                             private/keep/ (their .htaccess, mode 644), then Neo's keep: private/keep/pack.txt
#                             and private/keep/lang/<code>.txt (a file for each language of the
#                             page), made now by scripts/neo-pack from this checkout, and
#                             private/keep/claude.key, the Claude API key (the entry NEO_KEY_ENTRY
#                             of the settings, read with the login's token, else with that of
#                             NEO_KEY_TOKEN_FILE), both created with mode 600; then, in a second
#                             session, the version page and the project page (site/ as it is, and
#                             server/neo/ as it is but lang/, whose guidance reaches the server only
#                             inside the keep's language files: the .htaccess, the page-view endpoint with its
#                             zone table private/zones.php, the Send logs endpoint
#                             support/send.php with its .user.ini, the sked board's endpoint
#                             api/v1/skeds.php, the chat's endpoint api/v1/chat.php, what both
#                             share (private/endpoint.php), the satellites' endpoint
#                             api/v1/satellites.php with its list private/satellites-list.json, the
#                             Masterclass remarks' endpoint api/v1/deckfeedback.php, and Neo: neo/say.php,
#                             neo/tick.php, neo/read.php with their .user.ini, neo/c/.htaccess and its probes,
#                             private/neo.php, private/reply.php) to neo.oh2gba.eu; at the end
#                             scripts/site-check asks the live site, and a finding fails the deploy loudly
#   server/deploy.sh --list   # show what would be uploaded, don't touch the network
#
# Only these files, and of the folders only what git tracks (`git ls-files`): an untracked or
# ignored file is never uploaded, and the skipped ones are named. message.txt, the logs, the stored
# support files and skeds, the satellites' elements (private/satellites/), the sked board skeds.json
# with its past tests skeds-past.json, and the chat chat.json with its lines (private/chat/), and the
# Masterclass remarks (private/deckfeedback/) live on the server only and are never uploaded or
# removed (any of the three in site/ would overwrite the live one, so the upload refuses to start
# while there is one). Nothing git tracks may lie in private/keep/ but its .htaccess, so the upload
# of the folders never meets the key, the pack or the language files. The login, the token and the entries' names come
# from the settings file (server/lib.sh); nothing secret is stored in this repository or printed.
case "${1:-}" in -h|--help) awk 'NR>1 && /^#/ {sub(/^# ?/, ""); print; next} NR>1 {exit}' "$0"; exit 0 ;; esac
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"  # server/
SITE="$(cd "$ROOT/../site" && pwd)"
PAGE=(version.php latest.php log/.htaccess)
SITE_URL=https://neo.oh2gba.eu
KEEP=private/keep  # Neo's key, pack and language files (server/neo/private/neo.php neo_private)
RULES=(private/.htaccess "$KEEP/.htaccess")  # under server/neo: they close the keep, so they go up before it

# local path and remote path relative to the site's folder, tab-separated: the version page, and
# with --site the project page.
manifest() {
  local f
  for f in "${PAGE[@]}"; do printf '%s\t%s\n' "$ROOT/$f" "$f"; done
  if [ "$with_site" = 1 ]; then
    tracked "$SITE" | while IFS= read -r f; do printf '%s\t%s\n' "$SITE/$f" "$f"; done
    # private/ first: the endpoints require what it holds, and a station may post while the upload runs
    tracked "$ROOT/neo" | { grep '^private/' || true; } | { grep -v -x -F -e "${RULES[0]}" -e "${RULES[1]}" || true; } | while IFS= read -r f; do printf '%s\t%s\n' "$ROOT/neo/$f" "$f"; done
    tracked "$ROOT/neo" | { grep -v -e '^private/' -e '^lang/' || true; } | while IFS= read -r f; do printf '%s\t%s\n' "$ROOT/neo/$f" "$f"; done
  fi
}

# The files of a folder that git tracks and that exist, relative to it, sorted. One that git does
# not track (new, or ignored) is not among them, and neither is a link or a submodule: only a
# regular file (mode 100644 or 100755).
tracked() { git -C "$1" ls-files -s -z | while IFS= read -r -d '' e; do if [[ $e == 100644\ * || $e == 100755\ * ]] && [ -f "$1/${e#*$'\t'}" ]; then printf '%s\n' "${e#*$'\t'}"; fi; done; }

# Stops (exit 2) when git tracks, under the two folders, a link or a submodule (curl would send what
# it points at), a name with a control character (a line end or a tab would make it two paths in
# the manifest) or a file that would land in the keep folder beside the key.
refuse_odd() {
  local d e mode f
  for d in "$SITE" "$ROOT/neo"; do
    while IFS= read -r -d '' e; do
      mode="${e%% *}"; f="${e#*$'\t'}"
      case "$mode" in 100644|100755) ;; *) echo "deploy.sh: $d/$f is tracked as a link or a submodule, not a file: nothing is uploaded" >&2; exit 2 ;; esac
      if [[ $f == *[[:cntrl:]]* ]]; then echo "deploy.sh: a tracked name under $d has a control character: nothing is uploaded" >&2; exit 2; fi
      if [[ $f == "$KEEP/"* && $f != "$KEEP/.htaccess" ]]; then echo "deploy.sh: $d/$f is tracked, and $KEEP/ holds only Neo's key, pack and language files: nothing is uploaded" >&2; exit 2; fi
    done < <(git -C "$d" ls-files -s -z)
  done
}

# Stops (exit 2) when git does not track one of the rules that close the keep: the keep never goes up without them.
need_rules() {
  local f
  for f in "${RULES[@]}"; do
    tracked "$ROOT/neo" | grep -x -F -e "$f" >/dev/null || { echo "deploy.sh: $ROOT/neo/$f is not tracked by git: nothing is uploaded" >&2; exit 2; }
  done
}

# Says on stderr which files of the two folders are left out because git does not track them.
say_skipped() {
  local d f
  for d in "$SITE" "$ROOT/neo"; do
    git -C "$d" ls-files -z --others | sort -z | while IFS= read -r -d '' f; do printf 'skipped, not tracked by git: %s/%s\n' "$d" "$f" >&2; done
  done
}

git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "deploy.sh: $ROOT is no git checkout: only tracked files are uploaded" >&2; exit 2; }
for f in "${PAGE[@]}"; do
  git -C "$ROOT" ls-files --error-unmatch -- "$f" >/dev/null 2>&1 || { echo "deploy.sh: $ROOT/$f is not tracked by git" >&2; exit 2; }
done

with_site=0
case "${1:-}" in
  --site) with_site=1; refuse_odd; need_rules; say_skipped ;;
  --list)
    with_site=1; refuse_odd; need_rules; say_skipped
    langs="$(python3 "$ROOT/../scripts/neo-pack" --languages)"
    printf '  %s\n' "${RULES[@]}"
    printf '  %s\n' "$KEEP/pack.txt"
    while IFS= read -r code; do [ -z "$code" ] || printf '  %s\n' "$KEEP/lang/$code.txt"; done <<< "$langs"
    printf '  %s\n' "$KEEP/claude.key"
    manifest | awk -F'\t' '{printf "  %s\n", $2}'; exit 0 ;;
  "") ;;
  *) echo "deploy.sh: unknown option $1" >&2; exit 2 ;;
esac
for board in skeds.json skeds-past.json chat.json; do
  [ ! -e "$SITE/$board" ] || { echo "deploy.sh: site/$board would be uploaded over the live one of the server; remove it" >&2; exit 1; }
done

# shellcheck source=server/lib.sh
. "$ROOT/lib.sh"
server_login

# Neo's key: the entry NEO_KEY_ENTRY, read with the login's token, else with that of NEO_KEY_TOKEN_FILE.
neo_key() {
  local entry other code=0
  entry="$(setting NEO_KEY_ENTRY)"
  [ -n "$entry" ] || return 1
  entry_value "$entry" "$LOGIN_TOKEN_FILE" 2>/dev/null || code=$?
  [ "$code" -eq 3 ] || return "$code"
  other="$(setting NEO_KEY_TOKEN_FILE)"
  [ -n "$other" ] || return 1
  entry_value "$entry" "$other"
}

if [ "$with_site" = 1 ]; then
  NEOWORK="$(umask 077; mktemp -d)"
  trap 'rm -rf "$NEOWORK"' EXIT
  python3 "$ROOT/../scripts/neo-pack" "$NEOWORK/pack.txt" >/dev/null
  kept=(pack.txt)
  for f in "$NEOWORK"/lang/*.txt; do [ ! -f "$f" ] || kept+=("lang/${f##*/}"); done
  if (umask 077; neo_key > "$NEOWORK/claude.key") && [ -s "$NEOWORK/claude.key" ]; then
    kept+=(claude.key)
  else
    echo "deploy.sh: no key of Neo (NEO_KEY_ENTRY in $SERVER_SETTINGS): the key on the server stays as it is (none: Neo gives the fixed reply)" >&2
  fi
  KEEPARGS=()
  for f in "${RULES[@]}"; do KEEPARGS+=(-T "$ROOT/neo/$f" "$SFTP$REMOTE_ROOT/$f" -Q "-*chmod 644 $REMOTE_ROOT/$f"); done
  for f in "${kept[@]}"; do KEEPARGS+=(-T "$NEOWORK/$f" "$SFTP$REMOTE_ROOT/$KEEP/$f" -Q "-*chmod 600 $REMOTE_ROOT/$KEEP/$f"); done
  # the rules first, then the keep created with mode 600, before the code that reads it; the chmod after
  # each file (failure taken: it runs after every transfer of the session) gives the rules the mode the
  # web server reads, and puts right a kept file made otherwise
  fcurl -sS --max-time 120 --ftp-create-dirs --create-file-mode 600 "${KEEPARGS[@]}" >/dev/null
  echo "Neo's keep: ${kept[*]} -> $KEEP/, after its rules"
fi

ARGS=()
n=0
while IFS=$'\t' read -r local remote; do ARGS+=(-T "$local" "$SFTP$REMOTE_ROOT/$remote"); n=$((n + 1)); done < <(manifest)

echo "$n files in one session -> the site's folder"
fcurl -sS --max-time 600 --ftp-create-dirs "${ARGS[@]}" >/dev/null
manifest | awk -F'\t' 'NR <= 12 {printf "  -> %s\n", $2}'  # awk reads the whole list: `| head -12` would end awk by SIGPIPE and, under pipefail, the script with 141
[ "$n" -le 12 ] || echo "  ... and $((n - 12)) more"
if [ "$with_site" = 1 ]; then
  # the uploaded site against what is committed, its private places and the probes of the keyed chats
  if ! python3 "$ROOT/../scripts/site-check" "$SITE_URL"; then
    echo "deploy.sh: FAILED: scripts/site-check found the live site wrong (above): a private place or a keyed chat may be open; put it right now" >&2
    exit 1
  fi
fi
echo "done. Try: curl '$SITE_URL/version.php?v=0.1.0&os=linux'"
