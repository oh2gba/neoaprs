#!/usr/bin/env bash
# Fetch the start logs written by version.php and print a summary of how many copies of NeoAPRS
# asked.
#   usage-report.sh [--ignore FILE] [--local]
# Nothing in the logs identifies anyone: each line is
#   <UTC minute>  <program version>  <platform>  <id>
# where the id is the first 16 hex digits of the SHA-256 of the random number an installation made
# once for itself (older lines have the number itself, counted as the same installation, or - or no
# fourth column). The report counts the distinct ids per month, and per version and platform for the
# latest month, and says how many requests came without an id. The logs are kept in server/logs/
# (not in git).
#
# Two kinds of requests are not users' and are left out of every count, each said in one line at the
# end:
#   - id 0: a run from the source tree, or one with `neoaprs db set update/not_counted true`;
#   - the ids of the ignore list: a plain file of ids, one per line, with comments after #, blank
#     lines, CRLF line ends and a byte-order mark allowed. It is read from --ignore FILE, else from
#     the file USAGE_IGNORE of the settings (server/lib.sh), else from usage-ignore beside the
#     settings file. It is the owner's own file outside the repository: server/deploy.sh never
#     uploads it. It takes out ids sent before id 0 existed (your own and test machines), for every
#     month. An installation's id is the row update/install_id: `neoaprs db get update/install_id`
#     prints it; the list may hold the number itself or the 16 digits the log has.
# --local fetches nothing and needs no login: it reports on the logs already in server/logs/.
#
# The site's login, read with the settings of server/lib.sh; its paths are relative to its folder.
case "${1:-}" in -h|--help) awk 'NR>1 && /^#/ {sub(/^# ?/, ""); print; next} NR>1 {exit}' "$0"; exit 0 ;; esac
set -euo pipefail

IGNORE=""
LOCAL=""
while [ $# -gt 0 ]; do
  case "$1" in
    --ignore) [ $# -ge 2 ] || { echo "--ignore needs a file" >&2; exit 2; }; IGNORE="$2"; shift 2 ;;
    --local) LOCAL=1; shift ;;
    *) echo "usage: usage-report.sh [--ignore FILE] [--local]" >&2; exit 2 ;;
  esac
done

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"  # server/
# shellcheck source=server/lib.sh
. "$ROOT/lib.sh"
EXPLICIT_IGNORE="$IGNORE"
[ -n "$IGNORE" ] || IGNORE="$(setting_file USAGE_IGNORE usage-ignore)"
if [ -n "$EXPLICIT_IGNORE" ] && [ ! -f "$IGNORE" ]; then echo "no ignore list at $IGNORE" >&2; exit 1; fi
if [ -z "$LOCAL" ]; then
  server_login
  REMOTE="$REMOTE_ROOT"

  mkdir -p "$ROOT/logs"
  # The lines the old folder oh2gba.eu/neoaprs had when it became a redirect (7 Dec 2026) are kept here in
  # logs/old/ and go into their months.
  for f in "$ROOT"/logs/old/starts-*.log; do [ -f "$f" ] && cat "$f" >> "$ROOT/logs/$(basename "$f").new"; done
  for f in $(fcurl -sS --max-time 60 "$SFTP$REMOTE/log/" | awk '{print $NF}' | grep -E '^starts-[0-9]{4}-[0-9]{2}\.log$'); do
    fcurl -sS --max-time 120 -o "$ROOT/logs/$f.part" "$SFTP$REMOTE/log/$f"
    cat "$ROOT/logs/$f.part" >> "$ROOT/logs/$f.new" && rm -f "$ROOT/logs/$f.part"
  done
  for f in "$ROOT"/logs/*.new; do [ -f "$f" ] && sort -u "$f" > "${f%.new}" && rm -f "$f"; done
fi

compgen -G "$ROOT/logs/starts-*.log" > /dev/null || { echo "no start logs in $ROOT/logs" >&2; exit 1; }

# An id as version.php writes it now: a 32-digit number of an older line, in the log or the ignore list,
# becomes the first 16 hex digits of its SHA-256, so that an installation is one id across the change.
NORMAL_PY='
import hashlib, re, sys
def normal(x):
    return hashlib.sha256(x.encode()).hexdigest()[:16] if re.fullmatch(r"[0-9a-f]{32}", x) else x
text = sys.stdin.buffer.read().decode("utf-8-sig", "surrogateescape")
for line in text.splitlines():
    if sys.argv[1:] == ["ignore"]:
        words = line.split("#")[0].split()
        x = re.sub(r"[^0-9a-f]", "", words[0].lower()) if words else ""
        if x:
            print(normal(x))
    else:
        f = line.split("\t")
        if len(f) > 3:
            f[3] = normal(f[3])
        sys.stdout.buffer.write(("\t".join(f) + "\n").encode("utf-8", "surrogateescape"))
'
starts() { cat "$ROOT"/logs/starts-*.log 2>/dev/null | python3 -c "$NORMAL_PY"; }

# The ignore list's ids (when there is one) go to awk in IGNORED, a line each; `left_out` says whether a request is not
# a user's, and counts it.
NOTE=""
[ -f "$IGNORE" ] || { NOTE="(no ignore list at $IGNORE)"; IGNORE=""; }
IGNORED=""
[ -z "$IGNORE" ] || IGNORED="$(python3 -c "$NORMAL_PY" ignore < "$IGNORE")"
export IGNORED
PRELUDE='
  BEGIN { k = split(ENVIRON["IGNORED"], w, "\n"); for (i = 1; i <= k; i++) if (w[i] != "") listed[w[i]] = 1; delete w }
  function left_out(id) {
    if (id == "0") { dev++; return 1 }
    if (id in listed) { ign++; seen[id] = 1; return 1 }
    return 0
  }'

starts | awk -F'\t' -v ignore="$IGNORE" "$PRELUDE"'
  { if (left_out($4)) next; day=substr($1,1,10); days[day]++; ver[$2]++; os[$3]++; n++ }
  END {
    printf "%d starts in total\n\nPer day:\n", n
    for (d in days) printf "  %s  %d\n", d, days[d] | "sort"
    close("sort")
    printf "\nPer version:\n"; for (v in ver) printf "  %-12s %d\n", v, ver[v] | "sort"
    close("sort")
    printf "\nPer platform:\n"; for (o in os) printf "  %-16s %d\n", o, os[o] | "sort"
  }'

starts | awk -F'\t' -v ignore="$IGNORE" "$PRELUDE"'
  { if (left_out($4)) next; n++; m = substr($1,1,7); if (m > last) last = m
    if ($4 ~ /^[0-9a-f]+$/) { id[m SUBSEP $4] = 1; ver[m SUBSEP $2 SUBSEP $4] = 1; plat[m SUBSEP $3 SUBSEP $4] = 1 } else none++ }
  END {
    for (k in id) { split(k, a, SUBSEP); months[a[1]]++ }
    printf "\nInstallations (distinct ids) per month:\n"
    for (m in months) printf "  %s  %d\n", m, months[m] | "sort"
    close("sort")
    for (k in ver) { split(k, a, SUBSEP); if (a[1] == last) v[a[2]]++ }
    for (k in plat) { split(k, a, SUBSEP); if (a[1] == last) p[a[2]]++ }
    printf "\nInstallations in %s, per version:\n", last; for (x in v) printf "  %-12s %d\n", x, v[x] | "sort"
    close("sort")
    printf "\nInstallations in %s, per platform:\n", last; for (x in p) printf "  %-16s %d\n", x, p[x] | "sort"
    close("sort")
    printf "\n%d of %d requests came without an id (older versions)\n", none, n
    printf "%d requests came from developers\047 runs (id 0)\n", dev
    if (ignore != "") { for (k in seen) kept++; printf "%d requests came from %d number%s of the ignore list\n", ign, kept, (kept == 1 ? "" : "s") }
  }'
[ -n "$NOTE" ] && echo "$NOTE"
exit 0
