<?php
// Version check for NeoAPRS, served at neo.oh2gba.eu/version.php (the old address
// oh2gba.eu/neoaprs/version.php is redirected here). The daemon calls this every six hours with
//   version.php?v=<its version>&os=<platform>
// and its installation id in the header X-NeoAPRS-Id (0.43.0 and older send it in the address, as &id=, which
// is still read), and gets back the latest released version, the address of the project page, an optional
// short message, and "neo": true when a Neo chat waits for that installation (private/neo.php), so that one
// that never wrote to Neo learns of a line the project wrote to it first. The latest version is read from the
// GitHub releases of the project and kept in log/latest.json for ten minutes, so
// a new release needs nothing done here; while GitHub does not answer, the last
// good answer is served (latest.php, which download.php uses too). message.txt
// beside this file, when it exists, is the message (its first line, 200
// characters at most).
//
// Each call is appended to a monthly log file in log/ (not web-readable, see
// log/.htaccess, and only the account's own) as time, version, platform and id, tab-separated: the id
// stands for the random number the installation made once for itself (32 lowercase hex characters) by the
// first 16 hex digits of its SHA-256, since the number names the installation on the site (private/ids/); or
// it is the one character 0 that a run from the source tree or of a test sends, which the project's own count
// leaves out (server/usage-report.sh); anything else is ignored and logged as -. Older lines hold the number
// itself; the readers count both as one installation. So installations can be counted. No IP address or anything else about the caller is kept: past LOG_CROWDED a salted hash of
// it, for a day, in log/crowded.json.

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');

const PROJECT_URL  = 'https://neo.oh2gba.eu/';

require __DIR__ . '/latest.php';

$clean = static function (mixed $value, int $max): string {
    return is_string($value) ? substr(preg_replace('/[^0-9A-Za-z._ -]/', '', $value), 0, $max) : '';
};
$version = $clean($_GET['v'] ?? '', 20);
$os      = $clean($_GET['os'] ?? '', 40);

$id      = $_SERVER['HTTP_X_NEOAPRS_ID'] ?? $_GET['id'] ?? '';
// ("0" is false in PHP: the column is chosen by the length, not by ?:)
if (!is_string($id) || !preg_match('/\A(?:[0-9a-f]{32}|0)\z/', $id)) {
    $id = '';
}

// A month's file stops growing at LOG_FULL, whoever asks and however often. Past LOG_CROWDED only a start
// with an installation's number is written, and at most CROWDED_LINES a day from one address, so that a
// flood of made-up calls cannot keep the real starts out for the rest of the month.
const LOG_CROWDED    = 4 * 1024 * 1024;
const LOG_FULL       = 5 * 1024 * 1024;
const CROWDED_LINES  = 12;

// Where the site has private/ (neo.oh2gba.eu), the first time an installation's number is seen is
// kept as a file named by the number's SHA-256, holding that time: Sked and Neo take a line from
// that installation ten minutes after it (private/neo.php). One address (an IPv6 one by its /64) makes at
// most NEW_IDS_A_DAY new ones, one network (an IPv4 /16, an IPv6 /32) NEW_IDS_A_NETWORK, so that one holder of
// many addresses cannot take the day's share of everyone, and everyone together NEW_IDS_IN_ALL; only a salted
// hash of the address is kept, for a day.
const NEW_IDS_A_DAY     = 5;
const NEW_IDS_A_NETWORK = 50;
const NEW_IDS_IN_ALL    = 5000;

/** The address as it is counted: an IPv6 address by its first 64 bits, or with `network` an IPv4 /16, an IPv6 /32. */
function new_id_address(bool $network = false): string
{
    $ip = (string) ($_SERVER['REMOTE_ADDR'] ?? '');
    $raw = @inet_pton($ip);
    if ($raw === false) return $ip;
    if ($network) return (strlen($raw) === 16 ? '6' : '4') . substr($raw, 0, strlen($raw) === 16 ? 4 : 2);
    return strlen($raw) === 16 ? substr($raw, 0, 8) : $raw;
}

/**
 * Count a request of this address in `file` of the folder; false when it made `per`, its network `perNetwork` (0: not
 * counted), or everyone `inAll`, in the last day. Only a hash of the address under the folder's salt is kept; a
 * network's key begins with "n:" and is not counted in the whole.
 */
function address_allowed(string $dir, string $file, int $per, int $inAll, int $now, int $perNetwork = 0): bool
{
    $saltFile = "$dir/ids-salt";
    if (!is_file($saltFile)) @file_put_contents($saltFile, bin2hex(random_bytes(16)), LOCK_EX);
    $salt = trim((string) @file_get_contents($saltFile));
    $key = substr(hash('sha256', $salt . '|' . new_id_address()), 0, 16);
    $net = 'n:' . substr(hash('sha256', $salt . '|' . new_id_address(true)), 0, 16);
    $h = @fopen("$dir/$file", 'c+');
    if ($h === false) return false;
    flock($h, LOCK_EX);
    $seen = json_decode((string) stream_get_contents($h), true);
    $kept = [];
    $all = 0;
    foreach (is_array($seen) ? $seen : [] as $k => $times) {
        $times = is_array($times) ? array_values(array_filter($times, fn($t) => is_int($t) && $t > $now - 86400)) : [];
        if (!$times) continue;
        $kept[$k] = $times;
        if (!str_starts_with((string) $k, 'n:')) $all += count($times);
    }
    $full = $all >= $inAll;
    $ok = count($kept[$key] ?? []) < $per && !$full && ($perNetwork === 0 || count($kept[$net] ?? []) < $perNetwork);
    if ($ok) {
        $kept[$key][] = $now;
        if ($perNetwork > 0) $kept[$net][] = $now;
    }
    ftruncate($h, 0);
    rewind($h);
    fwrite($h, (string) json_encode($kept));
    flock($h, LOCK_UN);
    fclose($h);
    if ($full && $perNetwork > 0) new_ids_full_note($dir, $now);
    return $ok;
}

/** Say once a UTC day in private/logs/version.log that the new ids of everyone were used up. */
function new_ids_full_note(string $dir, int $now): void
{
    $day = gmdate('Y-m-d', $now);
    if (trim((string) @file_get_contents("$dir/ids-full")) === $day) return;
    @file_put_contents("$dir/ids-full", "$day\n", LOCK_EX);
    if (!is_dir("$dir/logs") && !@mkdir("$dir/logs", 0700) && !is_dir("$dir/logs")) return;
    @file_put_contents("$dir/logs/version.log", gmdate('Y-m-d\TH:i:s\Z', $now) . '  the ' . NEW_IDS_IN_ALL . " new ids of the day were made: no more today\n", FILE_APPEND | LOCK_EX);
}

$logged = strlen($id) === 32 ? substr(hash('sha256', $id), 0, 16) : ($id !== '' ? $id : '-');
$line = gmdate('Y-m-d\TH:i') . "Z\t" . ($version ?: '-') . "\t" . ($os ?: '-') . "\t" . $logged . "\n";
$log = __DIR__ . '/log/starts-' . gmdate('Y-m') . '.log';
clearstatcache(true, $log);
$size = is_file($log) ? (int) filesize($log) : 0;
if ($size < LOG_CROWDED || ($size < LOG_FULL && strlen($id) === 32 && address_allowed(__DIR__ . '/log', 'crowded.json', CROWDED_LINES, PHP_INT_MAX, time()))) {
    @file_put_contents($log, $line, FILE_APPEND | LOCK_EX);
    if ($size === 0) @chmod($log, 0600);
}

if (strlen($id) === 32 && is_dir(__DIR__ . '/private')) {
    $ids = __DIR__ . '/private/ids';
    $kept = $ids . '/' . hash('sha256', $id);
    if ((is_dir($ids) || @mkdir($ids, 0700)) && !is_file($kept) && address_allowed(__DIR__ . '/private', 'ids-new.json', NEW_IDS_A_DAY, NEW_IDS_IN_ALL, time(), NEW_IDS_A_NETWORK)) {
        $first = @fopen($kept, 'x');
        if ($first !== false) {
            fwrite($first, (string) time());
            fclose($first);
        }
    }
}

$message = '';
if (is_readable(__DIR__ . '/message.txt')) {
    $message = substr(trim(strtok((string)file_get_contents(__DIR__ . '/message.txt'), "\n") ?: ''), 0, 200);
}

$answer = [
    'version' => neoaprs_latest_version() ?: '0.0.0',
    'url'     => PROJECT_URL,
    'message' => $message,
];
if (strlen($id) === 32 && is_file(__DIR__ . '/neo/c/' . hash('sha256', $id) . '.json')) $answer['neo'] = true;
echo json_encode($answer, JSON_UNESCAPED_SLASHES), "\n";
