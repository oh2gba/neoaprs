<?php
/* A remark on a slide of the Masterclass, served at neo.oh2gba.eu/api/v1/deckfeedback.php: the feedback
 * box of each deck on the site posts what a reader found wrong on the slide shown.
 *
 * A POST of application/json, at most 8192 bytes, refused from its Content-Length before anything is read:
 *
 *   {"deck": "email", "slide": 7, "lang": "nl", "text": "The arrow points the wrong way"}  -> {"ok": true}
 *
 * deck is one of DF_DECKS, slide a whole number 1..200, lang one of DF_LANGS, and text 3..1000
 * characters once its control and invisible characters are removed (line breaks kept) and it is
 * trimmed; no other field. A refusal is {"ok": false, "reason": CODE}: 405 method, 413 too_large,
 * 415 bad_request (not application/json), 400 bad_request, 429 rate (5 an hour from one address, 60
 * an hour in all), 507 full, 500 storage.
 *
 * What is kept: one JSON line per remark in private/deckfeedback/remarks.jsonl (time, deck, slide, lang,
 * text; never the address, which is hashed under the folder's own salt for the rate and forgotten after
 * the hour), appended under the one lock. The file holds at most DF_FILE_MAX bytes; past that a remark is
 * refused as full and the project gets one mail saying so (full.flag), not one per remark. Each kept
 * remark is mailed to the project as plain text, the reader's text in the body only, under the brake it
 * shares with Send logs (endpoint.php neo_mail_brake): past it the remark is kept without a mail, and the
 * next mail says how many came without one. A mail that fails is logged and the remark is kept all the same. Nothing here is ever served. */
declare(strict_types=1);

ini_set('display_errors', '0');
if (!is_file(__DIR__ . '/../../private/endpoint.php') || !is_file(__DIR__ . '/../../private/neo.php')) {
    http_response_code(503);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
    exit('{"ok":false,"reason":"storage"}');
}
require __DIR__ . '/../../private/endpoint.php';
require __DIR__ . '/../../private/neo.php';
neo_headers();

const DF_STORE       = SITE_ROOT . '/private/deckfeedback';
const DF_MAX_BODY    = 8192;
const DF_MIN_TEXT    = 3;
const DF_MAX_TEXT    = 1000;
const DF_MAX_SLIDE   = 200;
const DF_FILE_MAX    = 2 * 1024 * 1024;
const DF_PER_ADDRESS = 5;     // remarks an hour from one address
const DF_IN_ALL      = 60;    // remarks an hour from everyone
const DF_WINDOW_SEC  = 3600;
const DF_DECKS       = ['basics', 'path', 'messages', 'email'];
const DF_LANGS       = ['en', 'de', 'es', 'fi', 'fr', 'it', 'ja', 'nl', 'pt-BR'];

/**
 * The reader's text: UTF-8, line breaks made \n and at most one empty line in a row, tabs made spaces,
 * every other control, format, private or unassigned character removed, long runs of marks cut, trimmed;
 * null when it is not text or not 3..1000 characters.
 */
function df_text(mixed $value): ?string
{
    if (!is_string($value) || !preg_match('//u', $value)) return null;
    $text = str_replace(["\r\n", "\r", "\t"], ["\n", "\n", ' '], $value);
    $text = (string) preg_replace('/[^\P{C}\n]/u', '', $text);
    $text = (string) preg_replace('/(\p{M}{3})\p{M}+/u', '$1', $text);
    $text = (string) preg_replace('/[ ]+\n/', "\n", $text);
    $text = trim((string) preg_replace('/\n{3,}/', "\n\n", $text));
    $length = preg_match_all('/./su', $text);
    return $length >= DF_MIN_TEXT && $length <= DF_MAX_TEXT ? $text : null;
}

/** One mail to the project when the file first has no room; full.flag records it until there is room again. */
function df_full_notice(string $dir, int $now): void
{
    if (is_file("$dir/full.flag")) return;
    @file_put_contents("$dir/full.flag", neo_iso($now) . "\n");
    try {
        $mailed = neo_send_mail('Masterclass feedback: the file is full', "The file of the Masterclass remarks (private/deckfeedback/remarks.jsonl) is full, and new remarks are refused until it is fetched and emptied.\n");
    } catch (Throwable $e) {
        $mailed = false;
    }
    if (!$mailed) neo_log('deckfeedback', 'the mail that the file is full was not sent');
}

function df_receive(): never
{
    $in = neo_request(DF_MAX_BODY);
    if (array_diff(array_map('strval', array_keys($in)), ['deck', 'slide', 'lang', 'text']) !== []) neo_refuse(400, 'bad_request');
    $deck = $in['deck'] ?? null;
    $slide = $in['slide'] ?? null;
    $lang = $in['lang'] ?? null;
    $text = df_text($in['text'] ?? null);
    if (!in_array($deck, DF_DECKS, true) || !is_int($slide) || $slide < 1 || $slide > DF_MAX_SLIDE || !in_array($lang, DF_LANGS, true) || $text === null) {
        neo_refuse(400, 'bad_request');
    }
    // from here the fields are the fixed words of the lists and a number
    $deck = DF_DECKS[(int) array_search($deck, DF_DECKS, true)];
    $lang = DF_LANGS[(int) array_search($lang, DF_LANGS, true)];

    $now = time();
    $dir = neo_folder(DF_STORE);
    if (!neo_allowed($dir, neo_address(), $now, 'rate.json', DF_PER_ADDRESS, DF_IN_ALL, DF_WINDOW_SEC)) {
        neo_refuse(429, 'rate', ['Retry-After: ' . DF_WINDOW_SEC]);
    }
    $line = json_encode(['at' => neo_iso($now), 'deck' => $deck, 'slide' => $slide, 'lang' => $lang, 'text' => $text], JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE);
    if ($line === false) neo_refuse(400, 'bad_request');
    $file = "$dir/remarks.jsonl";
    $lock = neo_lock($dir);
    clearstatcache(true, $file);
    $size = is_file($file) ? (int) filesize($file) : 0;
    if ($size + strlen($line) + 1 > DF_FILE_MAX) {
        df_full_notice($dir, $now);
        neo_refuse(507, 'full');
    }
    if (is_file("$dir/full.flag")) @unlink("$dir/full.flag");
    if (@file_put_contents($file, $line . "\n", FILE_APPEND) === false) neo_refuse(500, 'storage');
    @chmod($file, 0600);
    flock($lock, LOCK_UN);

    $subject = "Masterclass feedback: $deck, slide $slide, $lang";
    $body = "A remark on the Masterclass.\n\nDeck:     $deck\nSlide:    $slide\nLanguage: $lang\nTime:     " . gmdate('Y-m-d H:i', $now) . " UTC\n\n" . $text . "\n";
    $before = neo_mail_brake($now);
    if ($before === null) {
        neo_log('deckfeedback', 'the mail of a remark was not sent: ' . ANON_MAILS_AN_HOUR . ' mails in the last hour');
        neo_answer(200, ['ok' => true]);
    }
    if ($before > 0) $body .= "\n$before more came from Send logs or the Masterclass feedback box without a mail of their own; they are kept on the server.\n";
    try {
        $mailed = neo_send_mail($subject, $body);
    } catch (Throwable $e) {
        $mailed = false;
    }
    if (!$mailed) neo_log('deckfeedback', 'the mail of a remark was not sent');
    neo_answer(200, ['ok' => true]);
}

try {
    df_receive();
} catch (Throwable $e) {
    neo_log('deckfeedback', 'error: ' . get_class($e) . ': ' . str_replace(["\r", "\n"], ' ', $e->getMessage()));
    neo_refuse(500, 'storage');
}
