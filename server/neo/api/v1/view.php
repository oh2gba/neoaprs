<?php
/* A page view or a Masterclass deck read on neo.oh2gba.eu, sent by the page (site.js, masterclass/mc.js) as a POST of
 * JSON of at most 2048 bytes:
 *
 *   {"path": "/faq.html", "ref": "https://example.org/x", "w": 1280, "zone": "Europe/Helsinki", "lang": "en"}
 *   {"kind": "deck", "path": "/masterclass/path/", "slide": 7, "slides": 19, "zone": ..., "lang": "fi", "w": 390}
 *
 * Each is one JSON line in log/views-YYYY-MM.log beside version.php's starts (log/ is never served):
 * t (unix seconds), k ("view" or "deck"), v (the visitor's mark for the UTC day), p (path), l (language),
 * c (country from the time zone), r (the referring host), w ("phone", "tablet" or "desktop"), and for a deck
 * s (the furthest slide) and n (its slides). The mark is the first 8 hex of sha256(salt|address|user agent)
 * under a salt replaced each UTC day (private/views/salt), so days cannot be linked; the address and the
 * user agent are written nowhere. A robot, a bad path or anything else that is no view writes nothing, and
 * neither does a view past VIEW_PER_DAY of one address (an IPv6 one by its /64) in the UTC day, counted by
 * the address's hash under the day's salt in private/views/rate.json.
 * A POST is always answered 204 with no body. */
declare(strict_types=1);

ini_set('display_errors', '0');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');

const VIEW_SITE     = __DIR__ . '/../..';
const VIEW_MAX      = 2048;
const VIEW_LOG_MAX  = 20 * 1024 * 1024;
const VIEW_ROBOT    = '/bot|crawl|spider|slurp|preview|headless|monitor/i';
const VIEW_HOST     = 'neo.oh2gba.eu';
const VIEW_PER_DAY  = 300;

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    http_response_code(405);
    header('Allow: POST');
    exit;
}
http_response_code(204);

/** The salt of the UTC day `day`, made anew when the kept one is of another day; '' when it cannot be kept. */
function view_salt(string $dir, string $day): string
{
    if (!is_dir($dir) && !@mkdir($dir, 0700, true) && !is_dir($dir)) return '';
    if (!is_file("$dir/.htaccess")) @file_put_contents("$dir/.htaccess", "Require all denied\n");
    $h = @fopen("$dir/salt", 'c+');
    if ($h === false) return '';
    flock($h, LOCK_EX);
    $kept = explode(' ', trim((string) stream_get_contents($h)), 2);
    $salt = count($kept) === 2 && $kept[0] === $day && preg_match('/\A[0-9a-f]{32}\z/', $kept[1]) ? $kept[1] : '';
    if ($salt === '') {
        $salt = bin2hex(random_bytes(16));
        ftruncate($h, 0);
        rewind($h);
        fwrite($h, "$day $salt\n");
        fflush($h);
    }
    flock($h, LOCK_UN);
    fclose($h);
    return $salt;
}

/** The page's path as it is logged, or null when it is not one. */
function view_path(mixed $value): ?string
{
    if (!is_string($value) || strlen($value) > 120 || !preg_match('#\A/[A-Za-z0-9/_.-]*\z#', $value)) return null;
    return str_ends_with($value, '/index.html') ? substr($value, 0, -strlen('index.html')) : $value;
}

function view_lang(mixed $value): string
{
    $form = '/\A([A-Za-z]{2})(?:[-_][A-Za-z0-9]{1,8})*\z/';
    return is_string($value) && preg_match($form, $value, $m) ? strtolower($m[1]) : '';
}

function view_country(mixed $zone): string
{
    $table = VIEW_SITE . '/private/zones.php';
    if (!is_string($zone) || !preg_match('#\A[A-Za-z0-9/_+-]{1,64}\z#', $zone) || !is_file($table)) return '';
    $zones = require $table;
    $code = is_array($zones) ? ($zones[$zone] ?? '') : '';
    return is_string($code) && preg_match('/\A[A-Z]{2}\z/', $code) ? $code : '';
}

/** The referring page's host, lowercase; '' when there is none, it is too long, or it is this site. */
function view_referrer(mixed $ref): string
{
    $host = is_string($ref) ? parse_url($ref, PHP_URL_HOST) : null;
    if (!is_string($host)) return '';
    $host = strtolower(rtrim($host, '.'));
    if (strlen($host) > 60 || !preg_match('/\A[a-z0-9.-]+\z/', $host)) return '';
    $own = strtolower((string) preg_replace('/:\d+\z/', '', (string) ($_SERVER['HTTP_HOST'] ?? '')));
    return $host === VIEW_HOST || $host === $own ? '' : $host;
}

function view_width(mixed $w): string
{
    if (!is_int($w) && !is_float($w)) return 'desktop';
    return $w < 600 ? 'phone' : ($w < 1000 ? 'tablet' : 'desktop');
}

/** The log line of the request's view, or null when it writes nothing. */
function view_line(array $in, int $now): ?array
{
    $ua = (string) ($_SERVER['HTTP_USER_AGENT'] ?? '');
    if (trim($ua) === '' || preg_match(VIEW_ROBOT, $ua)) return null;
    $kind = $in['kind'] ?? 'view';
    if ($kind !== 'view' && $kind !== 'deck') return null;
    $path = view_path($in['path'] ?? null);
    if ($path === null) return null;
    $line = [
        't' => $now,
        'k' => $kind,
        'v' => '',
        'p' => $path,
        'l' => view_lang($in['lang'] ?? null),
        'c' => view_country($in['zone'] ?? null),
        'r' => view_referrer($in['ref'] ?? null),
        'w' => view_width($in['w'] ?? null),
    ];
    if ($kind === 'deck') {
        $s = $in['slide'] ?? null;
        $n = $in['slides'] ?? null;
        if (!is_int($s) || !is_int($n) || $s < 1 || $n < $s || $n > 200) return null;
        $line += ['s' => $s, 'n' => $n];
    }
    $salt = view_salt(VIEW_SITE . '/private/views', gmdate('Y-m-d', $now));
    if ($salt === '') return null;
    $line['v'] = substr(hash('sha256', $salt . '|' . (string) ($_SERVER['REMOTE_ADDR'] ?? '') . '|' . $ua), 0, 8);
    return $line;
}

/** Count a view of the address on the day of the salt; false past VIEW_PER_DAY. */
function view_allowed(string $dir, string $day, string $salt): bool
{
    $ip = (string) ($_SERVER['REMOTE_ADDR'] ?? '');
    $raw = @inet_pton($ip);
    $address = $raw === false ? $ip : (strlen($raw) === 16 ? substr($raw, 0, 8) : $raw);
    $key = substr(hash('sha256', $salt . '|rate|' . $address), 0, 16);
    $h = @fopen("$dir/rate.json", 'c+');
    if ($h === false) return false;
    flock($h, LOCK_EX);
    $kept = json_decode((string) stream_get_contents($h), true);
    $counts = is_array($kept) && ($kept['day'] ?? null) === $day && is_array($kept['n'] ?? null) ? $kept['n'] : [];
    $mine = is_int($counts[$key] ?? null) ? $counts[$key] : 0;
    $ok = $mine < VIEW_PER_DAY;
    if ($ok) $counts[$key] = $mine + 1;
    ftruncate($h, 0);
    rewind($h);
    fwrite($h, (string) json_encode(['day' => $day, 'n' => $counts]));
    flock($h, LOCK_UN);
    fclose($h);
    return $ok;
}

$raw = (string) @file_get_contents('php://input', false, null, 0, VIEW_MAX + 1);
$in = strlen($raw) <= VIEW_MAX ? json_decode($raw, true, 4) : null;
if (!is_array($in) || array_is_list($in)) exit;
$now = time();
$line = view_line($in, $now);
if ($line === null) exit;
$day = gmdate('Y-m-d', $now);
if (!view_allowed(VIEW_SITE . '/private/views', $day, view_salt(VIEW_SITE . '/private/views', $day))) exit;
$log = VIEW_SITE . '/log/views-' . gmdate('Y-m', $now) . '.log';
clearstatcache(true, $log);
if (is_dir(dirname($log)) && (!is_file($log) || (int) filesize($log) < VIEW_LOG_MAX)) {
    @file_put_contents($log, json_encode($line, JSON_UNESCAPED_SLASHES) . "\n", FILE_APPEND | LOCK_EX);
}
