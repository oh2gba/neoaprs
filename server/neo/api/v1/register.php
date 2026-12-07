<?php
/* The registration of an installation for Sked and Neo, served at neo.oh2gba.eu/api/v1/register.php.
 * It matters only while the owner has switched it on (private/registration.php); then a line to the chat,
 * a sked added to the board and a line to Neo are refused with 403 {"ok": false, "reason": "register",
 * "registration": "none" | "asked" | "refused"} until the owner approves the installation.
 *
 * A POST of application/json, at most 1024 bytes:
 *
 *   {"installation": "<32 hex>", "call": "OH2GBA", "version": "0.41.0"}  -> {"ok": true, "registration": STATE}
 *   {"action": "state", "installation": "<32 hex>"}                       -> {"ok": true, "registration": STATE}
 *
 * STATE is `not_needed` while the switch is off (nothing is read or kept), else `none`, `asked`,
 * `approved` or `refused`. The first asks: it keeps one row `asked` for the installation with its call
 * and version, and tells the owner; asking again changes nothing, whatever the state. The second only
 * says where it stands. The installation is the id the update check sends, checked as the chat checks
 * it (403 unknown, young, closed), and the call as the chat's. A refusal is {"ok": false, "reason": CODE}
 * as the chat's: 405 method, 413 too_large, 415 and 400 bad_request, 429 rate, 500 storage. The brake:
 * 10 requests an hour from one address and 200 in all; the state is counted apart, 60 an hour from one
 * address and 5000 in all. */
declare(strict_types=1);

ini_set('display_errors', '0');
if (!is_file(__DIR__ . '/../../private/endpoint.php') || !is_file(__DIR__ . '/../../private/registration.php')) {
    http_response_code(503);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
    exit('{"ok":false,"reason":"storage"}');
}
require __DIR__ . '/../../private/endpoint.php';
require __DIR__ . '/../../private/registration.php';
neo_headers();

const STORE            = SITE_ROOT . '/private/register';
const MAX_BODY         = 1024;
const RATE_PER_ADDRESS = 10;      // requests an hour from one address
const RATE_IN_ALL      = 200;     // requests an hour from everyone
const STATE_PER_ADDRESS = 60;     // state reads an hour from one address, counted apart
const STATE_IN_ALL     = 5000;
const RATE_WINDOW_SEC  = 3600;
const VERSION_FORM     = '/\A[0-9A-Za-z.+-]{1,30}\z/';

/** Once the answer has gone: tell the status page, when it is installed beside the site, of the request. */
function register_tell_owner(): void
{
    if (function_exists('fastcgi_finish_request')) fastcgi_finish_request();
    $notify = SITE_ROOT . '/status/lib/notify.php';
    if (!is_file($notify)) return;
    try {
        require_once $notify;
        if (function_exists('status_registration_asked')) status_registration_asked();
    } catch (Throwable $e) {
        neo_log('registration', 'the status page was not told: ' . get_class($e));
    }
}

function register_receive(): never
{
    $in = neo_request(MAX_BODY);
    if (!reg_on()) neo_answer(200, ['ok' => true, 'registration' => 'not_needed']);
    $now = time();
    $reading = ($in['action'] ?? null) === 'state';
    if (!$reading && array_key_exists('action', $in)) neo_refuse(400, 'bad_request');
    $hash = neo_id_hash($in['installation'] ?? null);
    $call = $reading ? '' : neo_call($in['call'] ?? null);
    $version = $in['version'] ?? '-';
    if ($hash === null || $call === null || !is_string($version) || !preg_match(VERSION_FORM, $version)) neo_refuse(400, 'bad_request');
    if (!$reading && neo_is_blocked($call, neo_blocked())) neo_refuse(403, 'closed');
    $known = neo_id_state($hash, $now);
    if ($known === 'blocked') neo_refuse(403, 'closed');
    if ($known !== 'ok') neo_refuse(403, $known);
    $dir = neo_folder(STORE);
    [$file, $per, $inAll] = $reading ? ['state.json', STATE_PER_ADDRESS, STATE_IN_ALL] : ['rate.json', RATE_PER_ADDRESS, RATE_IN_ALL];
    if (!neo_allowed($dir, neo_address(), $now, $file, $per, $inAll, RATE_WINDOW_SEC)) neo_refuse(429, 'rate', ['Retry-After: 600']);
    $db = reg_db();
    if ($db === null) neo_answer(200, ['ok' => true, 'registration' => 'not_needed']);
    if ($reading) neo_answer(200, ['ok' => true, 'registration' => reg_state($db, $hash)]);
    $before = reg_state($db, $hash);
    $state = reg_ask($db, $hash, $call, $version, $now);
    if ($before === 'none') register_shutdown_function(register_tell_owner(...));
    neo_answer(200, ['ok' => true, 'registration' => $state]);
}

try {
    register_receive();
} catch (Throwable $e) {
    neo_log('registration', 'error: ' . get_class($e) . ': ' . str_replace(["\r", "\n"], ' ', $e->getMessage()));
    neo_refuse(500, 'storage');
}
