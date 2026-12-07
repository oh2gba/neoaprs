<?php
/* The chat of NeoAPRS, served at neo.oh2gba.eu/api/v1/chat.php: one room where the operators of the
 * HF tests tab say a line to each other, over the Internet, never on the air. The program posts here
 * only a line its operator wrote.
 *
 * Reading is not done here: every accepted line writes the chat to chat.json in the site root (CHAT),
 * which Apache serves as a static file with its ETag and Last-Modified, so that a reader that sends
 * them back is answered 304 with no body while nothing changed. The chat is {"v": 1, "written": TIME,
 * "closed": false, "lines": [{"id", "at", "call", "text"}, ...]}, oldest first: the newest 100 lines,
 * never a token or its hash. An id is a whole number that grows by one
 * with each line accepted, so a reader knows which lines are new to it.
 *
 * Writing is a POST of application/json, at most 1024 bytes, refused from its Content-Length before
 * anything is read:
 *
 *   {"action": "say", "token": "<32 hex>", "call": "OH2GBA", "text": "QRV on 7.0541", "key": "<16 hex>"}
 *                                                       -> {"ok": true, "id": ID, "chat": CHAT}
 *   {"action": "refresh"}                               -> {"ok": true, "chat": CHAT}
 *
 * The key (16 to 32 lowercase hex, optional) names the line in its installation: a line said again with
 * the key of a kept line of the same token, as after an answer that was lost, is answered with that
 * line's id and kept once. Without a key, the same text from the same token within SAME_TEXT_SEC is
 * answered so.
 *
 * A refusal is {"ok": false, "reason": CODE} with the board's codes and statuses: 405 method,
 * 413 too_large, 415 bad_request (not application/json), 400 bad_request, 429 rate, 403 closed (the
 * chat closed, the call or the installation blocked, or the call reserved for other installations), 500 storage, and 403 unknown or young: the token
 * is the installation id the update check sends, and a line is taken only when version.php first saw
 * it at least ten minutes ago (private/ids/), or when that installation has a kept line already.
 *
 * Few limits: the call has the form of an amateur call (as the board's), the text is one line of at
 * most 200 characters, its control and invisible characters removed (but the joiner and the tags
 * inside an emoji, EMOJI_KEPT) and its white space made single spaces, and not empty. A brake stops
 * a flood: 6 lines a minute from one address and 200 a minute in all. A line is never removed by a
 * request.
 *
 * What is kept: every line in private/chat/lines.json with the hash of the token that said it, its key and
 * the next id, written to a .part and renamed under one lock (the file `lock`), as chat.json is, so that
 * two writers never lose a line and a reader never gets half a file. The address is hashed under the
 * folder's own salt for the brake and forgotten after the minute; a refresh is counted apart
 * (refresh.json, 60 an hour from one address and 2000 from everyone).
 *
 * Moderation (server/chat.sh, over SFTP): a file `closed` in private/chat/ makes every line answer
 * `closed` and the chat say "closed": true; `removed.txt` there holds an id per line that is taken
 * out; the board's private/skeds/blocked.txt holds the calls whose lines are refused and taken out;
 * private/reserved.json (endpoint.php RESERVED) the calls only some installations may use.
 * A refresh after a change writes the chat again. What the endpoints share is in
 * private/endpoint.php; the registration the owner may require, 403 register, in private/registration.php. */
declare(strict_types=1);

ini_set('display_errors', '0');
if (!is_file(__DIR__ . '/../../private/endpoint.php')) {
    http_response_code(503);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
    exit('{"ok":false,"reason":"storage"}');
}
require __DIR__ . '/../../private/endpoint.php';
if (is_file(__DIR__ . '/../../private/registration.php')) require __DIR__ . '/../../private/registration.php';
neo_headers();

const CHAT             = SITE_ROOT . '/chat.json';
const STORE            = SITE_ROOT . '/private/chat';
const MAX_BODY         = 1024;
const MAX_TEXT         = 200;
// the history, so that a station that was offline still finds what was said: the newest lines, kept and served
const MAX_LINES        = 100;
const RATE_PER_ADDRESS = 6;       // lines a minute from one address
const RATE_IN_ALL      = 200;     // lines a minute from everyone
const RATE_WINDOW_SEC  = 60;
const RATE_REFRESH     = 60;      // refreshes an hour from one address, counted apart from the lines
const REFRESH_IN_ALL   = 2000;    // refreshes an hour from everyone
const TEXT_KEPT        = '\P{C}';  // what a line keeps: every character but the control, format, private and unassigned ones
const TIME_FORM        = '/\A\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\z/';
const KEY_FORM         = '/\A[0-9a-f]{16,32}\z/';
const SAME_TEXT_SEC    = 10;      // a line without a key: the same text from the same token this soon is the same line

/** The ids the owner took out (removed.txt, one on each line). */
function chat_removed(string $dir): array
{
    $lines = @file("$dir/removed.txt", FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
    return $lines === false ? [] : array_values(array_filter(array_map(fn($l) => trim((string) $l), $lines), fn($l) => ctype_digit($l)));
}

/**
 * The stored lines, oldest first, without those of a blocked call, taken out by the owner or not
 * well formed, at most MAX_LINES; and the next id. Under the lock only.
 */
function chat_stored(string $dir): array
{
    $kept = json_decode((string) @file_get_contents("$dir/lines.json"), true);
    $kept = is_array($kept) ? $kept : [];
    $blocked = neo_blocked();
    $blockedIds = neo_blocked_ids();
    $removed = chat_removed($dir);
    $next = is_int($kept['next'] ?? null) && $kept['next'] > 0 ? $kept['next'] : 1;
    $lines = [];
    foreach (is_array($kept['lines'] ?? null) ? $kept['lines'] : [] as $line) {
        if (!is_array($line) || !is_int($line['id'] ?? null) || !is_string($line['at'] ?? null) || !preg_match(TIME_FORM, $line['at'])) continue;
        $call = neo_call($line['call'] ?? null);
        if ($call === null || !is_string($line['text'] ?? null)) continue;
        $next = max($next, $line['id'] + 1);
        if (neo_is_blocked($call, $blocked) || in_array((string) $line['id'], $removed, true) || in_array($line['token'] ?? null, $blockedIds, true)) continue;
        $lines[] = $line;
    }
    usort($lines, fn($a, $b) => $a['id'] <=> $b['id']);
    return [array_slice($lines, -MAX_LINES), $next];
}

/** The chat as it is served: never a token. */
function chat_value(string $dir, array $lines, int $now): array
{
    $shown = array_map(fn($l) => ['id' => $l['id'], 'at' => (string) $l['at'], 'call' => (string) $l['call'], 'text' => (string) $l['text']], $lines);
    return ['v' => 1, 'written' => neo_iso($now), 'closed' => is_file("$dir/closed"), 'lines' => $shown];
}

/** Writes the kept lines (a .part, then renamed). Under the lock only. */
function chat_keep(string $dir, array $lines, int $next): void
{
    $json = json_encode(['next' => $next, 'lines' => $lines], JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE);
    $part = "$dir/lines.json.part";
    if ($json === false || @file_put_contents($part, $json . "\n") === false || !@rename($part, "$dir/lines.json")) {
        @unlink($part);
        neo_refuse(500, 'storage');
    }
    @chmod("$dir/lines.json", 0600);
}

/** Whether a line of this token's hash is among the kept ones: an installation that said lines before the rule came. */
function chat_said_before(string $dir, string $hash): bool
{
    $kept = json_decode((string) @file_get_contents("$dir/lines.json"), true);
    foreach (is_array($kept) && is_array($kept['lines'] ?? null) ? $kept['lines'] : [] as $line) {
        if (is_array($line) && ($line['token'] ?? null) === $hash) return true;
    }
    return false;
}

/** The chat served: the file when it says what `chat` says, else `chat`, written. Under the lock only. */
function chat_published(array $chat): array
{
    $served = json_decode((string) @file_get_contents(CHAT), true);
    if (is_array($served) && is_string($served['written'] ?? null) && array_merge($served, ['written' => $chat['written']]) === $chat) {
        return $served;
    }
    neo_publish(CHAT, $chat);
    return $chat;
}

/** The kept line this one says again: the same key of the same token, or without a key its same text of late. */
function chat_said_again(array $lines, string $hash, ?string $key, string $text, int $now): ?array
{
    foreach ($lines as $line) {
        if (($line['token'] ?? null) !== $hash) continue;
        if ($key !== null ? ($line['key'] ?? null) === $key : $line['text'] === $text && strtotime($line['at']) >= $now - SAME_TEXT_SEC) {
            return $line;
        }
    }
    return null;
}

function chat_say(string $dir, array $in, int $now): never
{
    if (is_file("$dir/closed")) neo_refuse(403, 'closed');
    $hash = neo_id_hash($in['token'] ?? null);
    $call = neo_call($in['call'] ?? null);
    $text = neo_line($in['text'] ?? null, MAX_TEXT, TEXT_KEPT, EMOJI_KEPT, CHAT_FILLERS);
    $key = $in['key'] ?? null;
    if ($hash === null || $call === null || $text === null || $text === '') neo_refuse(400, 'bad_request');
    if ($key !== null && !(is_string($key) && preg_match(KEY_FORM, $key))) neo_refuse(400, 'bad_request');
    if (neo_is_blocked($call, neo_blocked()) || neo_reserved_for_others($call, $hash)) neo_refuse(403, 'closed');
    $known = neo_id_state($hash, $now);
    if ($known === 'blocked') neo_refuse(403, 'closed');
    if ($known !== 'ok' && !chat_said_before($dir, $hash)) neo_refuse(403, $known);
    if (!neo_allowed($dir, neo_address(), $now, 'rate.json', RATE_PER_ADDRESS, RATE_IN_ALL, RATE_WINDOW_SEC)) {
        neo_refuse(429, 'rate', ['Retry-After: ' . RATE_WINDOW_SEC]);
    }
    if (function_exists('reg_require')) reg_require($hash);
    $lock = neo_lock($dir);
    [$lines, $next] = chat_stored($dir);
    $again = chat_said_again($lines, $hash, $key, $text, $now);
    if ($again !== null) {
        $chat = chat_published(chat_value($dir, $lines, $now));
        flock($lock, LOCK_UN);
        neo_answer(200, ['ok' => true, 'id' => $again['id'], 'chat' => $chat]);
    }
    $line = ['id' => $next, 'at' => neo_iso($now), 'call' => $call, 'text' => $text, 'token' => $hash];
    $lines[] = $key === null ? $line : $line + ['key' => $key];
    $lines = array_slice($lines, -MAX_LINES);
    chat_keep($dir, $lines, $next + 1);
    $chat = chat_value($dir, $lines, $now);
    neo_publish(CHAT, $chat);
    flock($lock, LOCK_UN);
    register_shutdown_function(chat_tell_owner(...));
    neo_answer(200, ['ok' => true, 'id' => $next, 'chat' => $chat]);
}

/** Once the answer has gone: tell the status page, when it is installed beside the site, of the new line. */
function chat_tell_owner(): void
{
    if (function_exists('fastcgi_finish_request')) fastcgi_finish_request();
    $notify = SITE_ROOT . '/status/lib/notify.php';
    if (!is_file($notify)) return;
    try {
        require_once $notify;
        if (function_exists('status_new_sked_line')) status_new_sked_line();
    } catch (Throwable $e) {
        neo_log('chat', 'the status page was not told: ' . get_class($e));
    }
}

/** The chat written again from the kept lines, only when what it says differs from what is served. */
function chat_refresh(string $dir, int $now): never
{
    if (!neo_allowed($dir, neo_address(), $now, 'refresh.json', RATE_REFRESH, REFRESH_IN_ALL, 3600)) {
        neo_refuse(429, 'rate', ['Retry-After: 3600']);
    }
    $lock = neo_lock($dir);
    [$lines, $next] = chat_stored($dir);
    chat_keep($dir, $lines, $next);
    $chat = chat_published(chat_value($dir, $lines, $now));
    flock($lock, LOCK_UN);
    neo_answer(200, ['ok' => true, 'chat' => $chat]);
}

function chat_receive(): never
{
    $in = neo_request(MAX_BODY);
    $now = time();
    $dir = neo_folder(STORE);
    $action = $in['action'] ?? null;
    if ($action === 'refresh') chat_refresh($dir, $now);
    if ($action !== 'say') neo_refuse(400, 'bad_request');
    chat_say($dir, $in, $now);
}

try {
    chat_receive();
} catch (Throwable $e) {
    neo_log('chat', 'error: ' . get_class($e) . ': ' . str_replace(["\r", "\n"], ' ', $e->getMessage()));
    neo_refuse(500, 'storage');
}
