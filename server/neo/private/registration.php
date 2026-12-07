<?php
/* The registration of an installation for Sked and Neo, switched on by the owner only: while the file
 * private/registration.on exists, a line to the chat, a sked added to the board and a line to Neo are
 * taken only from an installation the owner approved in the status app. While it is absent nothing here
 * opens the database, and the endpoints answer as they always did.
 *
 * The registrations are rows of private/neo.sqlite (WAL, made on first use), one per installation by
 * the hash of its id (`neo_id_hash`): state `asked`, `approved` or `refused`. The endpoints only add
 * `asked` rows; the status app decides. Without PDO sqlite the switch counts as off, and the log says so. */
declare(strict_types=1);

const REG_SWITCH = SITE_ROOT . '/private/registration.on';
const REG_DB     = SITE_ROOT . '/private/neo.sqlite';
const REG_TABLE  = <<<'SQL'
CREATE TABLE IF NOT EXISTS registrations (
  installation TEXT PRIMARY KEY,
  callsign TEXT NOT NULL,
  version TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('asked', 'approved', 'refused')),
  asked INTEGER NOT NULL,
  decided INTEGER
)
SQL;

function reg_on(): bool
{
    return is_file(REG_SWITCH);
}

/** The database, made on first use; null when PDO sqlite is missing or the file cannot be opened. */
function reg_db(): ?PDO
{
    if (!extension_loaded('pdo_sqlite')) {
        neo_log('registration', 'PDO sqlite is missing: registration is not required');
        return null;
    }
    try {
        $fresh = !is_file(REG_DB);
        $db = new PDO('sqlite:' . REG_DB, null, null, [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
        $db->exec('PRAGMA busy_timeout = 5000');
        $db->exec('PRAGMA journal_mode = WAL');
        $db->exec(REG_TABLE);
        if ($fresh) @chmod(REG_DB, 0600);
        return $db;
    } catch (Throwable $e) {
        neo_log('registration', 'the database could not be opened: ' . get_class($e));
        return null;
    }
}

/** Where the installation of this hash stands: `none`, `asked`, `approved` or `refused`. */
function reg_state(PDO $db, string $hash): string
{
    $query = $db->prepare('SELECT state FROM registrations WHERE installation = ?');
    $query->execute([$hash]);
    $state = $query->fetchColumn();
    return is_string($state) ? $state : 'none';
}

/** A write is refused with 403 `register` and where the installation stands, unless the switch is off or it is approved. */
function reg_require(string $hash): void
{
    if (!reg_on()) return;
    $db = reg_db();
    if ($db === null) return;
    try {
        $state = reg_state($db, $hash);
    } catch (Throwable $e) {
        neo_log('registration', 'the state was not read: ' . get_class($e));
        return;
    }
    if ($state !== 'approved') neo_answer(403, ['ok' => false, 'reason' => 'register', 'registration' => $state]);
}

/** Records the request of an installation that never asked; the state it has then. */
function reg_ask(PDO $db, string $hash, string $call, string $version, int $now): string
{
    $insert = $db->prepare("INSERT OR IGNORE INTO registrations (installation, callsign, version, state, asked) VALUES (?, ?, ?, 'asked', ?)");
    $insert->execute([$hash, $call, $version, $now]);
    return reg_state($db, $hash);
}
