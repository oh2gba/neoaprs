<?php
// Version check for NeoAPRS, served at neo.oh2gba.eu/version.php and at oh2gba.eu/neoaprs/version.php (the
// same file in both places). The daemon calls this every six hours with
//   version.php?v=<its version>&os=<platform>
// and gets back the latest released version, the address of the project page
// and an optional short message, as JSON. The latest version is read from the
// GitHub releases of the project and kept in log/latest.json for ten minutes, so
// a new release needs nothing done here; while GitHub does not answer, the last
// good answer is served (latest.php, which download.php uses too). message.txt
// beside this file, when it exists, is the message (its first line, 200
// characters at most).
//
// Each call is appended to a monthly log file in log/ (not web-readable, see
// log/.htaccess) as time, version, platform and id, tab-separated: the id is the
// random number the installation made once for itself (32 lowercase hex
// characters, or the one character 0 that a run from the source tree or of a test sends, which the project's
// own count leaves out (server/usage-report.sh); anything else is ignored and logged as -), so that installations
// can be counted. The call is handed to the status application as version and
// platform, except a call with the id 0, which is not a user's. No IP address or anything else about the caller is kept.

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');

const PROJECT_URL  = 'https://neo.oh2gba.eu/';

require __DIR__ . '/latest.php';

$clean = static function (mixed $value, int $max): string {
    return is_string($value) ? substr(preg_replace('/[^0-9A-Za-z._ -]/', '', $value), 0, $max) : '';
};
$version = $clean($_GET['v'] ?? '', 20);
$os      = $clean($_GET['os'] ?? '', 40);

$id      = $_GET['id'] ?? '';
// ("0" is false in PHP: the column is chosen by the length, not by ?:)
if (!is_string($id) || !preg_match('/\A(?:[0-9a-f]{32}|0)\z/', $id)) {
    $id = '';
}

$line = gmdate('Y-m-d\TH:i') . "Z\t" . ($version ?: '-') . "\t" . ($os ?: '-') . "\t" . ($id !== '' ? $id : '-') . "\n";
$log = __DIR__ . '/log/starts-' . gmdate('Y-m') . '.log';
// a month's file stops growing at 5 MB, whoever asks and however often
clearstatcache(true, $log);
if (!is_file($log) || (int) filesize($log) < 5 * 1024 * 1024) {
    @file_put_contents($log, $line, FILE_APPEND | LOCK_EX);
}

// Where the site has private/ (neo.oh2gba.eu), the first time an installation's number is seen is
// kept as a file named by the number's SHA-256, holding that time: Sked and Neo take a line from
// that installation ten minutes after it (private/neo.php). One address (an IPv6 one by its /64) makes at
// most NEW_IDS_A_DAY new ones, and everyone together NEW_IDS_IN_ALL; only a salted hash of the address
// is kept, for a day.
const NEW_IDS_A_DAY  = 5;
const NEW_IDS_IN_ALL = 2000;

/** The address as it is counted: an IPv6 address by its first 64 bits. */
function new_id_address(): string
{
    $ip = (string) ($_SERVER['REMOTE_ADDR'] ?? '');
    $raw = @inet_pton($ip);
    if ($raw === false) return $ip;
    return strlen($raw) === 16 ? substr($raw, 0, 8) : $raw;
}

/** Count a new id of this address; false when it or everyone made their share in the last day. */
function new_id_allowed(string $dir, int $now): bool
{
    $saltFile = "$dir/ids-salt";
    if (!is_file($saltFile)) @file_put_contents($saltFile, bin2hex(random_bytes(16)), LOCK_EX);
    $key = substr(hash('sha256', trim((string) @file_get_contents($saltFile)) . '|' . new_id_address()), 0, 16);
    $h = @fopen("$dir/ids-new.json", 'c+');
    if ($h === false) return false;
    flock($h, LOCK_EX);
    $seen = json_decode((string) stream_get_contents($h), true);
    $kept = [];
    $all = 0;
    foreach (is_array($seen) ? $seen : [] as $k => $times) {
        $times = is_array($times) ? array_values(array_filter($times, fn($t) => is_int($t) && $t > $now - 86400)) : [];
        if ($times) { $kept[$k] = $times; $all += count($times); }
    }
    $ok = count($kept[$key] ?? []) < NEW_IDS_A_DAY && $all < NEW_IDS_IN_ALL;
    if ($ok) $kept[$key][] = $now;
    ftruncate($h, 0);
    rewind($h);
    fwrite($h, (string) json_encode($kept));
    flock($h, LOCK_UN);
    fclose($h);
    return $ok;
}

if (strlen($id) === 32 && is_dir(__DIR__ . '/private')) {
    $ids = __DIR__ . '/private/ids';
    $kept = $ids . '/' . hash('sha256', $id);
    if ((is_dir($ids) || @mkdir($ids, 0700)) && !is_file($kept) && new_id_allowed(__DIR__ . '/private', time())) {
        $first = @fopen($kept, 'x');
        if ($first !== false) {
            fwrite($first, (string) time());
            fclose($first);
        }
    }
}

// The version, the platform and the number also go to the status application on this account,
// which shows them on status.oh2gba.eu. Its library connects with its own
// credentials; a missing or failing library must never change the answer.
$lib = neoaprs_env('STATUS_LIB', neoaprs_env('HOME', '/usr/home/ohjgba') . '/public_html/status/private/lib');
if ($id !== '0' && is_readable("$lib/starts.php")) {
    try {
        require_once "$lib/starts.php";
        // the installation's random number tells the copies apart; the address is
        // handed over for the country alone and kept nowhere
        app_start_record(status_db(), 'neoaprs', $version, $os, (string) ($_SERVER['REMOTE_ADDR'] ?? ''), $id);
    } catch (Throwable $e) {
        // nothing: the file log above already has the line
    }
}

$message = '';
if (is_readable(__DIR__ . '/message.txt')) {
    $message = substr(trim(strtok((string)file_get_contents(__DIR__ . '/message.txt'), "\n") ?: ''), 0, 200);
}

echo json_encode([
    'version' => neoaprs_latest_version() ?: '0.0.0',
    'url'     => PROJECT_URL,
    'message' => $message,
], JSON_UNESCAPED_SLASHES), "\n";
