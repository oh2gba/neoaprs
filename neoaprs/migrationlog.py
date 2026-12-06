"""The migrations logger. Its lines also go to stderr, because migrations change stored data."""

import logging

MIGRATION_LOG = "neoaprs.migrations"
STEP_LOGS = "neoaprs.migrationsteps"  # the later steps log under their own module's name
log = logging.getLogger(MIGRATION_LOG)


def is_migration_line(name: str) -> bool:
    """Whether a record of the logger `name` is a line of a migration."""
    return name == MIGRATION_LOG or name.startswith(STEP_LOGS)
