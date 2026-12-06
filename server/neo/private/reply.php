<?php
/* Add our own line to an installation's chat of Neo, from the command line where the site's files are:
 *
 *   php private/reply.php WHO TEXT
 *
 * WHO is the installation id (32 hex) or the chat's name (its SHA-256, 64 hex, as in list.jsonl and the
 * mail). The line goes through the outbox, as one uploaded by server/neo.sh does, so it is taken under the
 * same lock and kept in list.jsonl. Never served: private/ is denied, and anything but the command line
 * gets a 404.
 */

declare(strict_types=1);

if (PHP_SAPI !== 'cli') {
    http_response_code(404);
    exit;
}

require __DIR__ . '/endpoint.php';
require __DIR__ . '/neo.php';

/** @param list<string> $argv */
function neo_reply_main(array $argv): int
{
    $who = $argv[1] ?? '';
    $text = neo_reply_text($argv[2] ?? '');
    $hash = neo_id_hash($who) ?? neo_hash($who);
    if (count($argv) !== 3 || $hash === null || $text === '') {
        fwrite(STDERR, "usage: php reply.php WHO TEXT (WHO: the installation id or its SHA-256)\n");
        return 2;
    }
    $now = time();
    $outbox = NEO_STORE . '/outbox';
    if (!is_dir($outbox) && !@mkdir($outbox, 0700, true) && !is_dir($outbox)) {
        fwrite(STDERR, "reply.php: cannot make the outbox\n");
        return 1;
    }
    if (@file_put_contents("$outbox/$hash.$now.txt", $text) === false) {
        fwrite(STDERR, "reply.php: cannot write the line\n");
        return 1;
    }
    neo_outbox(NEO_STORE, $now);
    echo "added to $hash\n";
    return 0;
}

$args = $_SERVER['argv'] ?? [];
exit(neo_reply_main(is_array($args) ? array_values(array_map('strval', $args)) : []));
