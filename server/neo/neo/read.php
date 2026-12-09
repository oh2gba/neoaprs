<?php
/* The chat of Neo as the program reads it, served at neo.oh2gba.eu/neo/read.php: a GET with the installation id in the
 * header X-NeoAPRS-Id and the chat's key (32 hex) in X-NeoAPRS-Chat, never in the address (private/neo.php says how
 * the key is made and kept). The answer is the chat's JSON with its ETag, 304 when If-None-Match names that ETag, or
 * {"ok": false, "reason": CODE}: 405 method, 400 bad_request, 404 none (no chat yet, or an id the update check never
 * saw), 403 young or blocked (as say.php), 403 key (not the chat's key), 429 rate (READ_PER_ADDRESS a minute from one
 * address, an IPv6 one by its /56, counted only for a request of a known id), 500 storage. The first key that comes
 * for a known id that may write is the chat's from then on. Once a day a read also clears what is kept past its days
 * (neo_tidy). */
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

const READ_PER_ADDRESS = 60;    // reads a minute from one address: a line read every 5 s, and a few stations behind it
const READ_IN_ALL      = 0;     // reads a minute from everyone: no cap, so that no one can use it up for all

function read_chat(): never
{
    if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'GET') neo_refuse(405, 'method', ['Allow: GET']);
    $hash = neo_id_hash($_SERVER['HTTP_X_NEOAPRS_ID'] ?? null);
    $key = neo_token_hash($_SERVER['HTTP_X_NEOAPRS_CHAT'] ?? null);
    if ($hash === null || $key === null) neo_refuse(400, 'bad_request');
    $now = time();
    $state = neo_id_state($hash, $now);
    if ($state === 'unknown') neo_refuse(404, 'none');
    if ($state !== 'ok') neo_refuse(403, $state);
    $dir = neo_folder(NEO_STORE);
    if (!neo_allowed($dir, neo_address(), $now, 'rate-read.json', READ_PER_ADDRESS, READ_IN_ALL, 60)) neo_refuse(429, 'rate', ['Retry-After: 60']);
    neo_tidy($dir, $now, true);
    $lock = neo_lock($dir);
    $keyed = neo_key_check($hash, $key);
    flock($lock, LOCK_UN);
    if ($keyed === 'key') neo_refuse(403, 'key');
    if ($keyed !== 'ok') neo_refuse(500, 'storage');
    $body = @file_get_contents(NEO_CHATS . "/$hash.json");
    if ($body === false) neo_refuse(404, 'none');
    $etag = '"' . substr(hash('sha256', $body), 0, 32) . '"';
    header("ETag: $etag");
    if (trim((string) ($_SERVER['HTTP_IF_NONE_MATCH'] ?? '')) === $etag) {
        http_response_code(304);
        exit;
    }
    echo neo_json(neo_chat_of($body)), "\n";
    exit;
}

try {
    read_chat();
} catch (Throwable $e) {
    neo_log('neo', 'error: ' . get_class($e) . ': ' . str_replace(["\r", "\n"], ' ', $e->getMessage()));
    if (!headers_sent()) neo_refuse(500, 'storage');
}
