<?php
/* A line to Neo, served at neo.oh2gba.eu/neo/say.php: the program posts here the line its operator wrote
 * in the Neo conversation, as multipart/form-data:
 *
 *   id (the installation id the update check sends), chat (the chat's key, 32 hex; none from 0.43.0 and
 *   older), version, platform, lang (the page's language), text (the line), logs (a text of the logs and the
 *   radio traffic, at most 64 KB), and the file bundle (the support zip, optional, at most 10 MB)
 *
 * The answer comes at once: {"ok": true, "state": "queued" | "done", "line": ID} with the id of the line
 * in the chat, which the program then reads through neo/read.php, or {"ok": false, "reason": CODE}: 405 method,
 * 413 too_large, 400 bad_request, 403 unknown (the update check never saw the id), 403 young (it saw
 * it less than ten minutes ago), 403 blocked, 403 key (not the chat's key: neo_key_check, which also makes the first
 * key that comes the chat's), 429 day (twenty lines today), 429 rate (also for any request from
 * an address past COARSE_PER_ADDRESS a minute, before its id is looked at), 500 storage.
 * Then the same request works the queue, unless a worker already does. A version older than the
 * latest release is answered like any other; its item names the latest one, so the answer can end with
 * a word that an update is out. A line in a chat the owner is in (neo_quiet) is taken without any reply and goes to
 * no queue; otherwise a line that Neo would not answer today (neo_held: the installation's answers of the day, a full
 * queue) gets the fixed `received` at once and goes to no queue. While the owner requires a
 * registration (private/registration.php), a line of an installation not approved is refused with 403 register. */
declare(strict_types=1);

ini_set('display_errors', '0');
if (!is_file(__DIR__ . '/../private/endpoint.php') || !is_file(__DIR__ . '/../private/neo.php')) {
    http_response_code(503);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
    exit('{"ok":false,"reason":"storage"}');
}
require __DIR__ . '/../private/endpoint.php';
require __DIR__ . '/../private/neo.php';
if (is_file(__DIR__ . '/../private/registration.php')) require __DIR__ . '/../private/registration.php';
neo_headers();

const MAX_SAY_BODY     = MAX_BUNDLE + MAX_LOGS + 64 * 1024;
const COARSE_PER_ADDRESS = 30;    // requests a minute from one address, known id or not
const COARSE_IN_ALL      = 6000;  // requests a minute from everyone
const RATE_PER_ADDRESS = 10;   // lines a minute from one address
const RATE_IN_ALL      = 120;  // lines a minute from everyone
const HOUR_PER_ADDRESS = 30;   // lines an hour from one address
const HOUR_IN_ALL      = 600;  // lines an hour from everyone

/**
 * A word of the form: only the characters of `keep`, at most `max`.
 *
 * @psalm-taint-escape html
 * @psalm-taint-escape has_quotes
 * @psalm-taint-escape header
 */
function say_word(mixed $value, string $keep, int $max, string $default = ''): string
{
    $word = is_string($value) ? substr((string) preg_replace('/[^' . $keep . ']/', '', $value), 0, $max) : '';
    return $word === '' ? $default : $word;
}

/** The latest release when `version` is older than it, else '' (unknown: ''). */
function say_newer(string $version): string
{
    if (!is_file(SITE_ROOT . '/latest.php')) return '';
    require_once SITE_ROOT . '/latest.php';
    $latest = neoaprs_latest_version();
    $older = $latest !== '' && preg_match('/\A\d+(\.\d+)*/', $version, $m) === 1 && version_compare($m[0], $latest, '<');
    return $older ? $latest : '';
}

/** The bytes of the files in a folder. */
function say_held(string $folder): int
{
    return array_sum(array_map(fn(string $path): int => (int) @filesize($path), glob("$folder/*") ?: []));
}

/**
 * Keep the logs' text and the support zip of a line as `<name>.txt` and `<name>.zip`; their names, '' for one not
 * kept. The logs are not kept once logs/ holds MAX_LOGS_TOTAL, the zip once bundles/ holds MAX_BUNDLES_TOTAL.
 */
function say_keep_files(string $dir, string $name): array
{
    $logs = is_string($_POST['logs'] ?? null) ? substr($_POST['logs'], 0, MAX_LOGS) : '';
    $logsDir = neo_sub($dir, 'logs');
    if ($logs !== '' && ($heldLogs = say_held($logsDir)) + strlen($logs) > MAX_LOGS_TOTAL) {
        neo_log('neo', 'the logs of a line were not kept: logs/ holds ' . intdiv($heldLogs, 1048576) . ' MB');
        $logs = '';
    }
    $logsName = $logs !== '' && @file_put_contents("$logsDir/$name.txt", $logs) !== false ? "$name.txt" : '';
    $file = $_FILES['bundle'] ?? null;
    if (!is_array($file) || ($file['error'] ?? 1) !== UPLOAD_ERR_OK || !is_string($file['tmp_name'] ?? null)) return [$logsName, ''];
    $size = (int) @filesize($file['tmp_name']);
    $head = (string) @file_get_contents($file['tmp_name'], false, null, 0, 4);
    $bundles = neo_sub($dir, 'bundles');
    $held = say_held($bundles);
    if ($held + $size > MAX_BUNDLES_TOTAL) {
        neo_log('neo', 'a support zip was not kept: bundles/ holds ' . intdiv($held, 1048576) . ' MB');
        return [$logsName, ''];
    }
    $kept = $size > 0 && $size <= MAX_BUNDLE && $head === "PK\x03\x04" && @move_uploaded_file($file['tmp_name'], "$bundles/$name.zip");
    return [$logsName, $kept ? "$name.zip" : ''];
}

function say_receive(): never
{
    if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') neo_refuse(405, 'method', ['Allow: POST']);
    $length = (int) ($_SERVER['CONTENT_LENGTH'] ?? 0);
    $postMax = ini_parse_quantity((string) ini_get('post_max_size'));
    if ($length > MAX_SAY_BODY || ($postMax > 0 && $length > $postMax)) neo_refuse(413, 'too_large');
    $now = time();
    $dir = neo_folder(NEO_STORE);
    if (!neo_allowed($dir, neo_address(), $now, 'rate-any.json', COARSE_PER_ADDRESS, COARSE_IN_ALL, 60)) neo_refuse(429, 'rate', ['Retry-After: 60']);
    $hash = neo_id_hash($_POST['id'] ?? null);
    $key = neo_token_hash($_POST['chat'] ?? null);
    $text = neo_line($_POST['text'] ?? null, MAX_LINE, NEO_TEXT_KEPT, EMOJI_KEPT, CHAT_FILLERS);
    if ($hash === null || $text === null || $text === '' || ($key === null && isset($_POST['chat']))) neo_refuse(400, 'bad_request');
    $state = neo_id_state($hash, $now);
    if ($state !== 'ok') neo_refuse(403, $state);
    if (!neo_allowed($dir, neo_address(), $now, 'rate.json', RATE_PER_ADDRESS, RATE_IN_ALL, 60)) neo_refuse(429, 'rate', ['Retry-After: 60']);
    if (!neo_allowed($dir, neo_address(), $now, 'rate-hour.json', HOUR_PER_ADDRESS, HOUR_IN_ALL, 3600)) neo_refuse(429, 'rate', ['Retry-After: 600']);
    if (function_exists('reg_require')) reg_require($hash);
    $version = say_word($_POST['version'] ?? null, '0-9A-Za-z.+-', 30, '-');
    $platform = say_word($_POST['platform'] ?? null, '0-9A-Za-z._ -', 40, '-');
    $lang = say_word($_POST['lang'] ?? null, 'a-zA-Z-', 10, 'en');

    $newer = say_newer($version);
    $lock = neo_lock($dir);
    $keyed = neo_key_check($hash, $key);
    if ($keyed !== 'ok') {
        flock($lock, LOCK_UN);
        if ($keyed === 'key') neo_refuse(403, 'key');
        neo_refuse(500, 'storage');
    }
    $chat = neo_chat($hash);
    if (neo_lines_today($chat, $now) >= DAY_LINES) {
        flock($lock, LOCK_UN);
        neo_refuse(429, 'day');
    }
    $quiet = neo_quiet($dir, $hash, $now);
    $held = $quiet ? '' : neo_held($dir, $chat, $now);
    $fixed = $held !== '' ? RECEIVED : '';
    $taken = $quiet || $fixed !== '';  // no queue: answered now, or passed
    $stamp = gmdate('Ymd-His', $now) . '-' . bin2hex(random_bytes(3));
    [$logsName, $bundleName] = say_keep_files($dir, "$hash-$stamp");
    $id = neo_next_id($chat);
    $chat['lines'][] = ['id' => $id, 'at' => neo_iso($now), 'from' => 'user', 'text' => $text, 'state' => $taken ? 'done' : 'queued'];
    if ($fixed !== '') $chat['lines'][] = ['id' => $id + 1, 'at' => neo_iso($now), 'from' => 'neo', 'code' => $fixed];
    $item = ['hash' => $hash, 'line' => $id, 'text' => $text, 'version' => $version, 'platform' => $platform, 'lang' => $lang, 'logs' => $logsName, 'bundle' => $bundleName, 'at' => neo_iso($now)]
        + ($newer !== '' ? ['newer' => $newer] : []);
    $queued = $taken ? '' : neo_sub($dir, 'queue') . "/$stamp.json";
    if (($queued !== '' && !neo_write_whole($queued, json_encode($item, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE)))
        || !neo_chat_write($hash, $chat)) {
        if ($queued !== '') @unlink($queued);
        foreach (['logs' => $logsName, 'bundles' => $bundleName] as $kind => $name) {
            if ($name !== '') @unlink("$dir/$kind/$name");
        }
        flock($lock, LOCK_UN);
        neo_refuse(500, 'storage');
    }
    flock($lock, LOCK_UN);
    if ($taken) {
        if ($held !== '') neo_note_cap($dir, $held, $now);
        if ($quiet) {
            neo_record($dir, $item, 'quiet', '', $now);
        } else {
            neo_record($dir, $item, 'waiting', FIXED_TEXT[$fixed], $now);
        }
        neo_answer_then(200, ['ok' => true, 'state' => 'done', 'line' => $id]);
        neo_tell_owner();
        exit;
    }
    neo_answer_then(200, ['ok' => true, 'state' => 'queued', 'line' => $id]);
    neo_tell_owner();
    neo_tidy($dir, $now);
    neo_work();
    exit;
}

try {
    say_receive();
} catch (Throwable $e) {
    neo_log('neo', 'error: ' . get_class($e) . ': ' . str_replace(["\r", "\n"], ' ', $e->getMessage()));
    if (!headers_sent()) neo_refuse(500, 'storage');
}
