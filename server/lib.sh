#!/usr/bin/env bash
# What the scripts of server/ that reach the project's host share; sourced by them, never run.
# Everything that describes the maintainer's own setup (the token file, the names of the Bitwarden
# entries) comes from one settings file outside the repository: NEOAPRS_SERVER_SETTINGS, else
# ~/.neoaprs/settings. Its form is in docs/MAINTAINING.md, "The server's login".

SERVER_SETTINGS="${NEOAPRS_SERVER_SETTINGS:-$HOME/.neoaprs/settings}"
BWS="${BWS:-$(command -v bws || echo "$HOME/.local/bin/bws")}"

lib_fail() { echo "$(basename "$0"): $*" >&2; exit 1; }

# The value of KEY in the settings file, taken literally (no quotes are removed and nothing is
# expanded but a leading ~/); empty when the file or the key is not there. The first line wins.
setting() {
  local line value
  [ -f "$SERVER_SETTINGS" ] || return 0
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line%$'\r'}"
    line="${line#"${line%%[![:space:]]*}"}"
    [[ $line == "$1="* ]] || continue
    value="${line#*=}"
    if [ "${value:0:1}" = "~" ] && [ "${value:1:1}" = / ]; then value="$HOME/${value:2}"; fi
    printf '%s' "$value"
    return 0
  done <"$SERVER_SETTINGS"
}

# The value of KEY, or a stop that names the settings file and the key.
required() {
  local value
  [ -f "$SERVER_SETTINGS" ] || lib_fail "no settings file $SERVER_SETTINGS (set NEOAPRS_SERVER_SETTINGS; docs/MAINTAINING.md)"
  value="$(setting "$1")"
  [ -n "$value" ] || lib_fail "$1 is missing in $SERVER_SETTINGS"
  printf '%s' "$value"
}

# A file named by KEY, else NAME in the settings file's folder.
setting_file() {
  local value
  value="$(setting "$1")"
  if [ -n "$value" ]; then printf '%s' "$value"; else printf '%s/%s' "$(dirname "$SERVER_SETTINGS")" "$2"; fi
}

# Reads a token file into TOKEN and TOKEN_URL: the first line that is no comment is the machine
# account's token (BWS_ACCESS_TOKEN= before it is allowed), a line BWS_SERVER_URL=... its server.
read_token() {
  local line
  TOKEN="" TOKEN_URL=""
  [ -f "$1" ] || lib_fail "no token file $1 (TOKEN_FILE in $SERVER_SETTINGS)"
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line%$'\r'}"
    line="${line#"${line%%[![:space:]]*}"}"
    line="${line%"${line##*[![:space:]]}"}"
    case "$line" in
      "" | "#"*) ;;
      BWS_SERVER_URL=*) TOKEN_URL="${line#*=}" ;;
      BWS_ACCESS_TOKEN=*) [ -n "$TOKEN" ] || TOKEN="${line#*=}" ;;
      *) [ -n "$TOKEN" ] || TOKEN="$line" ;;
    esac
  done <"$1"
  [ -n "$TOKEN" ] || lib_fail "no token in $1"
}

# bws's list of the secrets that the token of TOKEN and TOKEN_URL sees, as JSON. The token goes to
# bws in its environment, never on a command line.
bws_list() {
  (
    export BWS_ACCESS_TOKEN="$TOKEN"
    if [ -n "$TOKEN_URL" ]; then export BWS_SERVER_URL="$TOKEN_URL"; else unset BWS_SERVER_URL; fi
    "$BWS" secret list -o json --color no
  )
}

# Reads bws's list on stdin; the arguments are the script's name, the mode, the entry's name and where
# that name comes from. `value`: the entry's value. `login`: the entry's JSON
# login, checked, as six lines (protocol, host, port, user, folder without its last slash, password).
# Exit 3 when the entry is not in the list. A message names the entry and the field, never a value.
LIB_ENTRY_PY='
import json, re, sys
prog, mode, name, where = sys.argv[1:5]
def stop(text, code=1):
    sys.stderr.write("%s: %s\n" % (prog, text))
    sys.exit(code)
try:
    found = [s for s in json.load(sys.stdin) if isinstance(s, dict) and s.get("key") == name]
except ValueError:
    stop("bws did not answer with a list of secrets")
if not found:
    stop("the entry %s (%s) is not among the secrets its token sees" % (name, where), 3)
value = found[0].get("value")
if not isinstance(value, str):
    stop("the entry %s has no value" % name)
if mode == "value":
    print(value)
    sys.exit(0)
try:
    login = json.loads(value)
except ValueError:
    login = None
if not isinstance(login, dict):
    stop("the entry %s (%s) is not a JSON object" % (name, where))
fields = {}
for field in ("protocol", "host", "port", "user", "password", "folder"):
    item = login.get(field, "" if field in ("folder", "port") else None)
    if isinstance(item, int) and not isinstance(item, bool):
        item = str(item)
    if not isinstance(item, str) or (item == "" and field not in ("folder", "port")):
        stop("the entry %s (%s) has no field %s" % (name, where, field))
    if re.search(r"[\x00-\x1f\x7f]", item):
        stop("the field %s of the entry %s has a control character" % (field, name))
    fields[field] = item
if fields["protocol"] != "sftp":
    stop("the entry %s: the protocol is %s; these scripts speak sftp only" % (name, fields["protocol"]))
if not re.fullmatch(r"[A-Za-z0-9.-]+", fields["host"]):
    stop("the entry %s: the host is not a host name" % name)
port = fields["port"] or "22"
if not port.isascii() or not port.isdigit() or not 0 < int(port) < 65536:
    stop("the entry %s: the port is not a port number" % name)
folder = fields["folder"].rstrip("/")
if folder and (not re.fullmatch(r"(/[A-Za-z0-9._~-]+)+", folder) or "/.." in folder):
    stop("the entry %s: the folder is not an absolute path of plain names" % name)
print("\n".join([fields["protocol"], fields["host"], port, fields["user"], folder, fields["password"]]))
'

# The value of the entry NAME, read with the token of FILE; exit 3 when the token does not see it.
entry_value() {
  local list
  read_token "$2"
  list="$(bws_list)" || lib_fail "bws could not list the secrets of the token in $2"
  python3 -c "$LIB_ENTRY_PY" "$(basename "$0")" value "$1" "the token in $2" <<<"$list"
}

# Sets SFTP (sftp://host:port), REMOTE_ROOT (the site's folder as the login sees it, "" for its
# root) and fcurl from the login entry that LOGIN_ENTRY names, read with the token of TOKEN_FILE.
# shellcheck disable=SC2034   # SFTP and REMOTE_ROOT are read by the scripts that source this file
server_login() {
  local entry list text
  local -a field
  entry="$(required LOGIN_ENTRY)"
  LOGIN_TOKEN_FILE="$(setting_file TOKEN_FILE secrets)"
  read_token "$LOGIN_TOKEN_FILE"
  list="$(bws_list)" || lib_fail "bws could not list the secrets of the token in $LOGIN_TOKEN_FILE"
  text="$(python3 -c "$LIB_ENTRY_PY" "$(basename "$0")" login "$entry" "LOGIN_ENTRY in $SERVER_SETTINGS" <<<"$list")" || exit 1
  mapfile -t field <<<"$text"
  SFTP="sftp://${field[1]}:${field[2]}"
  REMOTE_ROOT="${field[4]}"
  CURL_USER="user = \"$(quote "${field[3]}"):$(quote "${field[5]}")\""
}

quote() {
  local s=${1//\\/\\\\}
  printf '%s' "${s//\"/\\\"}"
}

# curl with the login as a config on its stdin, never on its command line.
fcurl() { curl -K - "$@" <<<"$CURL_USER"; }
