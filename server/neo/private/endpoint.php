<?php
/* What the endpoints of neo.oh2gba.eu that keep a list share (api/v1/skeds.php, the sked board, and
 * api/v1/chat.php, the chat of the HF tests tab): the JSON answer and refusal, the request's body,
 * the private folder, the log, the rate limit by a salted hash of the address, the one lock, the
 * token's hash, the form of a call, the block list and the reserved calls, a line of text, and a served
 * file written whole. It lives in private/, which Apache never serves; an endpoint requires it. */
declare(strict_types=1);

const SITE_ROOT     = __DIR__ . '/..';  // neo/ on the host: this file is neo/private/endpoint.php
const LOG_MAX_BYTES = 256 * 1024;       // each application logs under its own private/logs/, each file at most 256 KB
const CALL_FORM     = '/\A(?=[A-Z0-9]*[0-9])(?=[A-Z0-9]*[A-Z])[A-Z0-9]{3,6}(-([0-9]|1[0-5]))?\z/';  // as neoaprs/callsign.py checks our own call: an amateur call with its SSID
const PLACEHOLDERS  = ['N0CALL', 'NOCALL', 'MYCALL'];
const TOKEN_FORM    = '/\A[0-9a-f]{32}\z/';
const BLOCKED       = SITE_ROOT . '/private/skeds/blocked.txt';  // the board's block list, which the chat shares
// {"OH2GBA": ["<sha256 of an installation id>", ...]}: a call (any SSID) only those installations may use in Sked
const RESERVED      = SITE_ROOT . '/private/reserved.json';
const NEO_IDS       = SITE_ROOT . '/private/ids';  // version.php keeps the first time it saw each installation here; blocked.txt holds the blocked ones
const ANON_MAILS_AN_HOUR = 6;  // mails of posts anyone may send (deckfeedback.php, support/send.php), together
const MAIL_BRAKE    = SITE_ROOT . '/private/mail-brake.json';
const KNOWN_AFTER_SEC = 600;  // Sked and Neo take a line of an installation this long after the update check first saw it
// The white space of Unicode, made one plain space in a line of text.
const SPACES        = '/[\x{0009}-\x{000D}\x{0020}\x{0085}\x{00A0}\x{1680}\x{2000}-\x{200A}\x{2028}\x{2029}\x{202F}\x{205F}\x{3000}]+/u';
// What a line keeps of the invisible characters inside an emoji (neoaprs/chat.py `clean_text`): a joiner
// between two pictographs (the nearest non-mark before it So or Sk, the next So), and the 1 to 8 tags after a
// black flag that end with the cancel tag (a longer run would carry hidden text).
// Blank letters and marks, and the braille blank, which a line loses first (neoaprs/chat.py FILLERS).
const CHAT_FILLERS  = '\x{034F}\x{115F}\x{1160}\x{17B4}\x{17B5}\x{2800}\x{3164}\x{FFA0}';
const EMOJI_KEPT    = '[\p{So}\p{Sk}]\p{M}*\x{200D}(?=\p{So})|\x{1F3F4}[\x{E0020}-\x{E007E}]{1,8}\x{E007F}';

/** Answers the JSON and ends. */
function neo_answer(int $status, array $body, array $headers = []): never
{
    http_response_code($status);
    foreach ($headers as $line) header($line);
    echo neo_json($body), "\n";
    exit;
}

/**
 * The JSON of an answer. A station's text in it stays text: every string is quoted with its quotes
 * escaped, < > & are written as \u escapes, and the answer is application/json with nosniff, so no
 * browser reads it as markup. Psalm is told so here, since it cannot follow the encoding.
 *
 * @psalm-taint-escape html
 * @psalm-taint-escape has_quotes
 */
function neo_json(array $body): string
{
    return (string) json_encode($body, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_HEX_TAG | JSON_HEX_AMP | JSON_INVALID_UTF8_SUBSTITUTE);
}

function neo_refuse(int $status, string $reason, array $headers = []): never
{
    neo_answer($status, ['ok' => false, 'reason' => $reason], $headers);
}

/** The JSON headers every answer of an endpoint carries. */
function neo_headers(): void
{
    ini_set('display_errors', '0');
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
    header('X-Content-Type-Options: nosniff');
}

/**
 * The request's JSON object: a POST of application/json of at most `max` bytes, refused from its
 * Content-Length before anything is read.
 */
function neo_request(int $max): array
{
    if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') neo_refuse(405, 'method', ['Allow: POST']);
    if ((int) ($_SERVER['CONTENT_LENGTH'] ?? 0) > $max) neo_refuse(413, 'too_large');
    $type = strtolower(trim(explode(';', (string) ($_SERVER['CONTENT_TYPE'] ?? ''))[0]));
    if ($type !== 'application/json') neo_refuse(415, 'bad_request');
    $raw = (string) @file_get_contents('php://input', false, null, 0, $max + 1);
    if (strlen($raw) > $max) neo_refuse(413, 'too_large');
    $in = json_decode($raw, true, 4);
    if (!is_array($in) || array_is_list($in)) neo_refuse(400, 'bad_request');
    return $in;
}

/**
 * A folder under private/ with its own .htaccess (private/ is refused by its own and the site's
 * rule already).
 */
function neo_folder(string $dir): string
{
    if (!is_dir($dir) && !@mkdir($dir, 0700, true) && !is_dir($dir)) neo_refuse(500, 'storage');
    if (!is_file("$dir/.htaccess")) @file_put_contents("$dir/.htaccess", "Require all denied\n");
    return $dir;
}

/**
 * A line in private/logs/NAME.log; the older half goes past 256 KB. No address, token or text is
 * written.
 */
function neo_log(string $name, string $line): void
{
    $folder = SITE_ROOT . '/private/logs';
    if (!is_dir($folder) && !@mkdir($folder, 0700, true) && !is_dir($folder)) return;
    $path = "$folder/$name.log";
    if (is_file($path) && filesize($path) > LOG_MAX_BYTES) @file_put_contents($path, substr((string) file_get_contents($path), (int) (LOG_MAX_BYTES / 2)), LOCK_EX);
    @file_put_contents($path, gmdate('Y-m-d\TH:i:s\Z') . "  $line\n", FILE_APPEND | LOCK_EX);
}

/**
 * The address as it is hashed: an IPv6 address by its first 56 bits (a home is given a /56 or a /64, and the rest is the
 * household's to choose).
 */
function neo_address(): string
{
    $ip = (string) ($_SERVER['REMOTE_ADDR'] ?? '');
    $raw = @inet_pton($ip);
    if ($raw === false) return $ip;
    return strlen($raw) === 16 ? substr($raw, 0, 7) : $raw;
}

/**
 * Count this request against the address and the whole in `file` of the folder; false when either
 * has used its share of the last `window` seconds (`inAll` 0: no share of the whole). Only hashes under the folder's own
 * salt are kept.
 */
function neo_allowed(string $dir, string $address, int $now, string $file, int $per, int $inAll, int $window): bool
{
    $saltFile = "$dir/salt";
    if (!is_file($saltFile)) @file_put_contents($saltFile, bin2hex(random_bytes(16)), LOCK_EX);
    $key = substr(hash('sha256', trim((string) @file_get_contents($saltFile)) . '|' . $address), 0, 16);
    $h = @fopen("$dir/$file", 'c+');
    if ($h === false) neo_refuse(500, 'storage');
    flock($h, LOCK_EX);
    $seen = json_decode((string) stream_get_contents($h), true);
    $seen = is_array($seen) ? $seen : [];
    $kept = [];
    $all = 0;
    foreach ($seen as $k => $times) {
        if (!is_array($times)) continue;
        $times = array_values(array_filter($times, fn($t) => is_int($t) && $t > $now - $window));
        if ($times) { $kept[$k] = $times; $all += count($times); }
    }
    $mine = count($kept[$key] ?? []);
    $ok = $mine < $per && ($inAll === 0 || $all < $inAll);
    if ($ok) $kept[$key][] = $now;
    ftruncate($h, 0);
    rewind($h);
    fwrite($h, json_encode($kept));
    flock($h, LOCK_UN);
    fclose($h);
    return $ok;
}

/**
 * The one lock every change of the folder and its served files is made under; released when the
 * request ends.
 */
function neo_lock(string $dir): mixed
{
    $h = @fopen("$dir/lock", 'c');
    if ($h === false || !flock($h, LOCK_EX)) neo_refuse(500, 'storage');
    return $h;
}

/** The hash of a token (32 lowercase hex digits) as it is kept, else null. */
function neo_token_hash(mixed $value): ?string
{
    return is_string($value) && preg_match(TOKEN_FORM, $value) ? hash('sha256', $value) : null;
}

function neo_iso(int $at): string
{
    return gmdate('Y-m-d\TH:i:s\Z', $at);
}

/** The call in its normal form (upper case, no SSID of 0) when it is an amateur call, else null. */
function neo_call(mixed $value): ?string
{
    if (!is_string($value)) return null;
    $call = strtoupper(trim($value));
    if (!preg_match(CALL_FORM, $call)) return null;
    if (str_ends_with($call, '-0')) $call = substr($call, 0, -2);
    return in_array(neo_base($call), PLACEHOLDERS, true) ? null : $call;
}

/** The call without its SSID: a blocked call is blocked with every SSID. */
function neo_base(string $call): string
{
    return explode('-', $call)[0];
}

/** The blocked calls (the board's blocked.txt, one on each line). */
function neo_blocked(): array
{
    $lines = @file(BLOCKED, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
    return $lines === false ? [] : array_values(array_filter(array_map(fn($l) => strtoupper(trim((string) $l)), $lines), fn($l) => $l !== '' && $l[0] !== '#'));
}

function neo_is_blocked(string $call, array $blocked): bool
{
    return in_array($call, $blocked, true) || in_array(neo_base($call), $blocked, true);
}

/**
 * Whether a mail of a post anyone may send may go now (MAIL_BRAKE, {"sent": [times], "held": N}, which
 * support/send.php keeps the same way): null when ANON_MAILS_AN_HOUR went in the last hour, and the post is counted
 * as held; else how many were held since the last mail.
 */
function neo_mail_brake(int $now): ?int
{
    $h = @fopen(MAIL_BRAKE, 'c+');
    if ($h === false) return 0;
    flock($h, LOCK_EX);
    $kept = json_decode((string) stream_get_contents($h), true);
    $sent = array_values(array_filter(is_array($kept['sent'] ?? null) ? $kept['sent'] : [], fn($t) => is_int($t) && $t > $now - 3600));
    $held = is_int($kept['held'] ?? null) ? $kept['held'] : 0;
    $ok = count($sent) < ANON_MAILS_AN_HOUR;
    if ($ok) $sent[] = $now;
    ftruncate($h, 0);
    rewind($h);
    fwrite($h, (string) json_encode(['sent' => $sent, 'held' => $ok ? 0 : $held + 1]));
    flock($h, LOCK_UN);
    fclose($h);
    return $ok ? $held : null;
}

/** Whether the call, any SSID of it, is reserved (RESERVED) for installations other than the one of `hash`. */
function neo_reserved_for_others(string $call, string $hash): bool
{
    $reserved = json_decode((string) @file_get_contents(RESERVED), true);
    if (!is_array($reserved)) return false;
    $base = neo_base($call);
    foreach ($reserved as $name => $hashes) {
        if (strtoupper(trim((string) $name)) !== $base) continue;
        $allowed = array_map(fn($h) => strtolower(trim((string) $h)), is_array($hashes) ? $hashes : []);
        return !in_array($hash, $allowed, true);
    }
    return false;
}

/**
 * One line of text: the characters of `dropped` (a character class) go, the white space of Unicode becomes
 * one space, every character outside `kept` (a character class) is removed but inside a match of `whole`
 * (a pattern), runs of spaces become one, cut to `max` characters. Null when not UTF-8 text.
 */
function neo_line(mixed $value, int $max, string $kept, string $whole = '', string $dropped = ''): ?string
{
    if (!is_string($value) || !preg_match('//u', $value)) return null;
    if ($dropped !== '') $value = (string) preg_replace('/[' . $dropped . ']/u', '', $value);
    $spaced = (string) preg_replace(SPACES, ' ', $value);
    $left = neo_kept($spaced, $kept, $whole);
    $left = (string) preg_replace('/(\p{M}{3})\p{M}+/u', '$1', $left);  // a longer run of marks paints over the lines beside it
    $left = trim((string) preg_replace('/ {2,}/', ' ', $left));
    $chars = preg_split('//u', $left, $max + 1, PREG_SPLIT_NO_EMPTY);
    $cut = implode('', array_slice($chars === false ? [] : $chars, 0, $max));
    // the cut may break a match of `whole`: what is left of it goes as it would anywhere else
    return trim($whole === '' ? $cut : neo_kept($cut, $kept, $whole));
}

/** The text without the characters outside `kept`, but for those inside a match of `whole`. */
function neo_kept(string $text, string $kept, string $whole): string
{
    if ($whole === '') return (string) preg_replace('/[^' . $kept . ']/u', '', $text);
    return (string) preg_replace_callback('/(' . $whole . ')|[^' . $kept . ']/u', fn($m) => $m[1] ?? '', $text);
}

/** Writes a served file whole (a .part, then renamed), so a reader never gets half of it. */
function neo_publish(string $path, array $value): void
{
    $json = json_encode($value, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_HEX_TAG | JSON_HEX_AMP);
    $part = $path . '.part';
    if ($json === false || @file_put_contents($part, $json . "\n") === false || !@rename($part, $path)) {
        @unlink($part);
        neo_refuse(500, 'storage');
    }
}

/**
 * The hash of an installation id (32 lowercase hex), else null. Only hex comes out, so it may name a file.
 *
 * @psalm-taint-escape file
 * @psalm-taint-escape html
 * @psalm-taint-escape has_quotes
 * @psalm-taint-escape header
 */
function neo_id_hash(mixed $id): ?string
{
    return is_string($id) && preg_match('/\A[0-9a-f]{32}\z/', $id) ? hash('sha256', $id) : null;
}

/**
 * A hash as it names a chat (64 lowercase hex), else null.
 *
 * @psalm-taint-escape file
 * @psalm-taint-escape html
 * @psalm-taint-escape has_quotes
 * @psalm-taint-escape header
 */
function neo_hash(mixed $value): ?string
{
    return is_string($value) && preg_match('/\A[0-9a-f]{64}\z/', $value) ? $value : null;
}

/** When the update check first saw the id of this hash; null when it never did. */
function neo_first_seen(string $hash): ?int
{
    $at = @file_get_contents(NEO_IDS . "/$hash");
    if ($at === false) return null;
    return ctype_digit(trim($at)) ? (int) trim($at) : (int) @filemtime(NEO_IDS . "/$hash");
}

/** Whether a line of this hash is taken now: `ok`, `unknown`, `young` or `blocked`. */
function neo_id_state(string $hash, int $now): string
{
    if (in_array($hash, neo_blocked_ids(), true)) return 'blocked';
    $seen = neo_first_seen($hash);
    if ($seen === null) return 'unknown';
    return $seen <= $now - KNOWN_AFTER_SEC ? 'ok' : 'young';
}

/** The blocked ids' hashes (private/ids/blocked.txt, one on each line), for Neo and Sked. */
function neo_blocked_ids(): array
{
    $lines = @file(NEO_IDS . '/blocked.txt', FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
    return $lines === false ? [] : array_values(array_filter(array_map(fn($l) => strtolower(trim((string) $l)), $lines), fn($l) => neo_hash($l) !== null));
}
