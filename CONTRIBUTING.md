# Contributing to orpt

Thanks for your interest in improving **orpt** (OpenROAD PPA Dashboard).

## Quick start

```bash
git clone https://github.com/fusang991/openroad_show.git
cd openroad_show
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -v
```

## Development guidelines

1. **Use real OpenROAD/ORFS report files** when adding or changing parsers.
2. **Prefer ORFS standard output formats** (`metrics.json`, `6_finish.rpt`).
3. **Parsing failures must not abort the run** ¡ª missing fields should render as `N/A`.
4. **Add pytest coverage** for every parser change, with fixtures under `tests/fixtures/`.
5. **Keep the dashboard self-contained** ¡ª one HTML file, no build step for end users.

For OpenROAD-specific behavior, consult the knowledge base referenced in `CLAUDE.md` or the official OpenROAD docs before guessing report formats.

## Pull requests

1. Fork the repo and create a feature branch from `main`.
2. Run `pytest -v` locally before opening the PR.
3. Update `CHANGELOG.md` for user-visible changes.
4. Keep PRs focused ¡ª one logical change per PR when possible.

CI must pass on Python 3.11, 3.12, and 3.13 before merge.

## Reporting issues

Use the GitHub issue templates when possible:

- **Bug report** ¡ª parsing errors, wrong metrics, dashboard rendering issues
- **Feature request** ¡ª new report formats, dashboard views, CLI commands

Include:

- `orpt` version (`orpt --help` or `python -c "import orpt; print(orpt.__version__)"`)
- Python version
- Sample report files or a minimal repro directory (redact sensitive design names if needed)
- Expected vs actual behavior

## Release process (maintainers)

Releases are published to PyPI via GitHub Actions when a GitHub Release is published.

1. Bump `version` in `pyproject.toml` and add a `CHANGELOG.md` entry.
2. Commit and push to `main`.
3. Create a GitHub Release with tag `vX.Y.Z` (e.g. `v0.3.0`).
4. The **Publish to PyPI** workflow uploads the package automatically.

### First-time PyPI setup

1. Create an account at [pypi.org](https://pypi.org/) and register the project name `orpt`.
2. In PyPI ¡ú Account settings ¡ú Publishing, add a trusted publisher:
   - **Owner:** `fusang991`
   - **Repository:** `openroad_show`
   - **Workflow:** `publish.yml`
   - **Environment:** `pypi`
3. In GitHub ¡ú Settings ¡ú Environments, create environment `pypi` (no secrets required for trusted publishing).
4. Publish a release to trigger the first upload.

## Code style

- Python 3.11+
- Line length 100 (ruff)
- Match existing naming and module layout in `orpt/`

## Questions

Open a [GitHub Discussion](https://github.com/fusang991/openroad_show/discussions) or issue if you are unsure about scope before starting large changes.
