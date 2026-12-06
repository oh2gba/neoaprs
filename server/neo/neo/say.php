<?php
/* A line to Neo, served at neo.oh2gba.eu/neo/say.php: the program posts here the line its operator wrote
 * in the Neo conversation, as multipart/form-data:
 *
 *   id (the installation id the update check sends), version, platform, lang (the page's language),
 *   text (the line), logs (a text of the logs and the radio traffic, at most 64 KB), and the file
 *   bundle (the support zip, optional, at most 10 MB)
 *
 * The answer comes at once: {"ok": true, "state": "queued" | "done", "chat": CHAT} with the chat as
 * neo/c/<hash>.json serves it (private/neo.php), or {"ok": false, "reason": CODE}: 405 method,
 * 413 too_large, 400 bad_request, 403 unknown (the update check never saw the id), 403 young (it saw
 * it less than ten minutes ago), 403 blocked, 429 day (twenty lines today), 429 rate, 500 storage.
 * Then the same request works the queue, unless a worker already does. A version older than the
 * latest release gets the fixed `update` at once and goes to no queue. */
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
neo_headers();

const MAX_SAY_BODY     = MAX_BUNDLE + MAX_LOGS + 64 * 1024;
const RATE_PER_ADDRESS = 10;   // lines a minute from one address
const RATE_IN_ALL      = 120;  // lines a minute from everyone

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

/** Whether `version` is older than the latest release (unknown: no). */
function say_outdated(string $version): bool
{
    if (!is_file(SITE_ROOT . '/latest.php')) return false;
    require_once SITE_ROOT . '/latest.php';
    $latest = neoaprs_latest_version();
    return $latest !== '' && preg_match('/\A\d+(\.\d+)*/', $version, $m) === 1 && version_compare($m[0], $latest, '<');
}

function say_receive(): never
{
    if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') neo_refuse(405, 'method', ['Allow: POST']);
    $length = (int) ($_SERVER['CONTENT_LENGTH'] ?? 0);
    $postMax = ini_parse_quantity((string) ini_get('post_max_size'));
    if ($length > MAX_SAY_BODY || ($postMax > 0 && $length > $postMax)) neo_refuse(413, 'too_large');
    $now = time();
    $dir = neo_folder(NEO_STORE);
    if (!neo_allowed($dir, neo_address(), $now, 'rate.json', RATE_PER_ADDRESS, RATE_IN_ALL, 60)) neo_refuse(429, 'rate', ['Retry-After: 60']);

    $hash = neo_id_hash($_POST['id'] ?? null);
    $text = neo_line($_POST['text'] ?? null, MAX_LINE, NEO_TEXT_KEPT, EMOJI_KEPT, CHAT_FILLERS);
    if ($hash === null || $text === null || $text === '') neo_refuse(400, 'bad_request');
    $state = neo_id_state($hash, $now);
    if ($state !== 'ok') neo_refuse(403, $state);
    $version = say_word($_POST['version'] ?? null, '0-9A-Za-z.+-', 30, '-');
    $platform = say_word($_POST['platform'] ?? null, '0-9A-Za-z._ -', 40, '-');
    $lang = say_word($_POST['lang'] ?? null, 'a-zA-Z-', 10, 'en');

    $stamp = gmdate('Ymd-His', $now) . '-' . bin2hex(random_bytes(3));
    $logs = is_string($_POST['logs'] ?? null) ? substr($_POST['logs'], 0, MAX_LOGS) : '';
    $logsName = '';
    if ($logs !== '' && @file_put_contents(neo_sub($dir, 'logs') . "/$hash-$stamp.txt", $logs) !== false) $logsName = "$hash-$stamp.txt";
    $bundleName = '';
    $file = $_FILES['bundle'] ?? null;
    if (is_array($file) && ($file['error'] ?? 1) === UPLOAD_ERR_OK && is_string($file['tmp_name'] ?? null)) {
        $size = (int) @filesize($file['tmp_name']);
        $head = (string) @file_get_contents($file['tmp_name'], false, null, 0, 4);
        if ($size > 0 && $size <= MAX_BUNDLE && $head === "PK\x03\x04" && @move_uploaded_file($file['tmp_name'], neo_sub($dir, 'bundles') . "/$hash-$stamp.zip")) {
            $bundleName = "$hash-$stamp.zip";
        }
    }

    $outdated = say_outdated($version);
    $lock = neo_lock($dir);
    $chat = neo_chat($hash);
    if (neo_lines_today($chat, $now) >= DAY_LINES) {
        flock($lock, LOCK_UN);
        neo_refuse(429, 'day');
    }
    $id = neo_next_id($chat);
    $chat['lines'][] = ['id' => $id, 'at' => neo_iso($now), 'from' => 'user', 'text' => $text, 'state' => $outdated ? 'done' : 'queued'];
    if ($outdated) $chat['lines'][] = ['id' => $id + 1, 'at' => neo_iso($now), 'from' => 'neo', 'code' => UPDATE];
    if (!neo_chat_write($hash, $chat)) neo_refuse(500, 'storage');
    $item = ['hash' => $hash, 'line' => $id, 'text' => $text, 'version' => $version, 'platform' => $platform, 'lang' => $lang, 'logs' => $logsName, 'bundle' => $bundleName, 'at' => neo_iso($now)];
    if (!$outdated && @file_put_contents(neo_sub($dir, 'queue') . "/$stamp.json", json_encode($item, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE)) === false) {
        neo_refuse(500, 'storage');
    }
    flock($lock, LOCK_UN);
    if ($outdated) {
        neo_record($dir, $item, 'waiting', FIXED_TEXT[UPDATE], $now);
        neo_answer(200, ['ok' => true, 'state' => 'done', 'chat' => neo_chat($hash)]);
    }
    neo_answer_then(200, ['ok' => true, 'state' => 'queued', 'chat' => $chat]);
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
