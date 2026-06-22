# Contributing to bungee-py

Thanks for your interest in improving `bungee-py`! This is a small, focused
client library, so the contribution loop is intentionally simple.

## Setup

```bash
git clone https://github.com/robertruben98/bungee-py
cd bungee-py
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Quality gates

All of these run in CI and must pass before a PR is merged:

```bash
ruff check .            # lint
ruff format --check .   # formatting
mypy                    # strict type checking
pytest -q               # unit tests (offline, respx-mocked)
```

The unit tests never touch the network. Live integration tests are marked
`integration` and deselected by default; run them explicitly with:

```bash
pytest -m integration
```

The Bungee API is keyless, so integration tests need no credentials. They are
rate-limited (~100 requests/minute per IP), so keep additions lightweight.

## Conventions

- **Python 3.9+.** Annotations are re-evaluated at runtime by pydantic, so use
  `typing.Optional`/`Union`/`List`/`Dict` rather than PEP 604 (`X | None`) or
  bare `list`/`dict` builtins in models. Ruff is configured to enforce this.
- **Typed and documented.** New public methods need docstrings (Google style),
  and model fields use `Field(description=...)`.
- **Forward-compatible models.** Models use `extra="allow"` so new server fields
  don't break parsing.
- **Verify against the live API.** When changing request/response shapes, check
  them against the real endpoints — the API is the source of truth.

## Pull requests

1. Create a feature branch.
2. Make your change with tests.
3. Ensure all quality gates pass.
4. Update `CHANGELOG.md` under `[Unreleased]`.
5. Open a PR against `main`.
