<?php
/* The worker's next run, served at neo.oh2gba.eu/neo/tick.php: a POST with no body. Our own lines that
 * server/neo.sh put in private/neo/outbox/ go into their chats, and the queue is worked as by
 * say.php (private/neo.php), unless a worker already does; once a day what is kept past its days goes (neo_tidy). The worker asks here when it leaves more
 * in the queue than it could answer in one run. The answer is {"ok": true} at once. */
declare(strict_types=1);

ini_set('display_errors', '0');
if (!is_file(__DIR__ . '/../private/endpoint.php') || !is_file(__DIR__ . '/../private/neo.php')) {
    http_response_code(503);
    exit;
}
require __DIR__ . '/../private/endpoint.php';
require __DIR__ . '/../private/neo.php';
neo_headers();

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') neo_refuse(405, 'method', ['Allow: POST']);
try {
    $dir = neo_folder(NEO_STORE);
    if (!neo_allowed($dir, '', time(), 'tick.json', 120, 120, 60)) neo_refuse(429, 'rate', ['Retry-After: 60']);
    neo_answer_then(200, ['ok' => true]);
    neo_outbox($dir, time());
    neo_tidy($dir, time(), true);
    neo_work();
} catch (Throwable $e) {
    neo_log('neo', 'error: ' . get_class($e) . ': ' . str_replace(["\r", "\n"], ' ', $e->getMessage()));
}
