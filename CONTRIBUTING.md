# Contributing

NeoAPRS is a Python daemon (`neoaprs/`) with a Vue page (`ui/`). You can try a change without a radio: the Dummy radios
make up traffic of their own.

## Running it from source

You need [uv](https://docs.astral.sh/uv/), git, and Node 22.22.2 or newer for the page.

```bash
git clone https://github.com/oh2gba/neoaprs.git && cd neoaprs
uv sync --frozen                            # Python and every dependency, in .venv
.venv/bin/python -m neoaprs --data data     # the daemon, with its data in ./data
```

Open http://localhost:7303 and, under **Add radio**, add one from **Without a radio** (a Dummy). After a change to `ui/`, run `scripts/build-page`
and restart the daemon, or work on the page with hot reload: `cd ui && npm ci && npm run dev` (port 5173, with the daemon
running beside it).

## Checks

`scripts/check` runs every check, the same ones CI runs. Run it before you open a pull request. While you work, one stage
or one test file is quicker:

```bash
scripts/check --list                         # the stages
scripts/check --stage mypy                   # one stage
.venv/bin/pytest -q tests/test_kiss.py       # one test file
cd ui && npx vitest run src/lib/hub.test.ts  # one test file of the page
```

The stages, and what each needs of the machine, are in [docs/development.md](docs/development.md#the-gate).

## What a change needs

- A test that fails without the change and passes with it: pytest for the daemon (`tests/`), vitest for the page.
- A line in `CHANGELOG.md` under **Unreleased** when a user would notice the change: one short line, said as the user
  sees it. Refactors, tests and internals get none.
- `ruff format` for Python and `prettier --write` for the page, both at 120 columns, on the files you changed.
- Every text the page shows in all nine languages (`ui/src/i18n/`). Leave a translation in English if you cannot write
  it, and say so in the pull request.

## Conventions

[CONVENTIONS.md](CONVENTIONS.md) has the rules the code is written by: the libraries allowed, the layers and the size
limits. [docs/design-notes.md](docs/design-notes.md) says why parts are built the way they are; read the part of the
module you change. A few that matter most:

- Few comments, in plain English: why, never the history of a change.
- The page speaks to operators, not programmers: no port numbers, file paths or library names on it, and no hint lines
  under a control. A control that needs explaining gets an (i).
- All radios are equal: there is no main radio, and each one is named by its name or its kind.
- The daemon sends codes to the page, and the page puts them into words.

## Questions and ideas

Open a [GitHub issue](https://github.com/oh2gba/neoaprs/issues), or write to [neo@oh2gba.eu](mailto:neo@oh2gba.eu).
For a larger change, open an issue first so we can agree on the shape before you write it.

## Security

Do not report a security fault in a public issue. [SECURITY.md](SECURITY.md) says how to report one.
