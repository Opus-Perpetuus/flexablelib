# Contributing to flexablelib

Thanks for helping! Bug reports, docs fixes, new styles and features are all
welcome. This project follows the [Code of Conduct](CODE_OF_CONDUCT.md); by
taking part you agree to it.

The [wiki](https://github.com/Opus-Perpetuus/flexablelib/wiki) has the user
guide, recipes and the API reference, and a longer
[Contributing](https://github.com/Opus-Perpetuus/flexablelib/wiki/Contributing)
page with the details behind this file.

## Ways to help

| You want to | Do this |
| --- | --- |
| report a bug | [open a bug report](https://github.com/Opus-Perpetuus/flexablelib/issues/new?template=bug_report.yml) |
| ask for a feature | [open a feature request](https://github.com/Opus-Perpetuus/flexablelib/issues/new?template=feature_request.yml) |
| fix or improve the docs | [open a documentation issue](https://github.com/Opus-Perpetuus/flexablelib/issues/new?template=question_or_docs.yml) or send a pull request |
| ask how to do something | [Discussions](https://github.com/Opus-Perpetuus/flexablelib/discussions) |
| report a security problem | **privately**: see [SECURITY.md](SECURITY.md) |

Issues labelled `good first issue` and `help wanted` are a good place to start.
Before a large change, open an issue to talk it through so nobody's time is
wasted.

## Quick start

```bash
git clone https://github.com/Opus-Perpetuus/flexablelib
cd flexablelib
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e .                  # also builds the optional C extension
pip install -r requirements-dev.txt
python -m pytest                  # run from the repository root
```

The package has **no runtime dependencies**; please keep it that way. Code
that needs a third-party library belongs behind an extra in `setup.py`
(`extras_require`) and an import inside the function that uses it.

The repository holds four distributions that are released together: the core
(`flexablelib/`) and the optional `packages/tui`, `packages/components` and
`packages/speedups`. [ARCHITECTURE.md](ARCHITECTURE.md) explains how they fit
together.

## Reporting a bug

Open an [issue](https://github.com/Opus-Perpetuus/flexablelib/issues/new/choose)
with the smallest script that reproduces it, what you expected, what you got
(paste the table as text), your OS, terminal and font, Python version, and the
output of:

```python
import sys
from importlib.metadata import version
from flexablelib.fast import implementation
print(version('flexablelib'), sys.version, implementation())
```

## Pull requests

1. Fork the repository, create a branch, and open the pull request against
   `main`. Keep it focused on one change.
2. Add a test in `tests/` that fails without your change. Golden-output tests
   (compare the rendered string) are the norm here.
3. `python -m pytest` must pass; CI runs Python 3.8 – 3.14, a job with no
   optional packages, and a job with the C extensions on Linux, Windows and
   macOS. The C and pure-Python measurement paths must agree exactly
   (`flexablelib/fast.py`, `text_width.py`, `flexablelib/_frames.py`):
   `FLEXABLELIB_FRAMES=python python -m pytest` and
   `FLEXABLELIB_CORE_ONLY=1 python -m pytest` run the other modes locally.
4. Public behaviour changes go into `CHANGELOG.md` under an *Unreleased*
   heading. Don't bump the version; maintainers do that at release time.
5. Use conventional commit messages (`fix: …`, `feat: …`, `docs: …`).
6. Fill in the pull request template. A maintainer reviews every pull request;
   CI must be green before it is merged.

## Code guidelines

- Python 3.8-compatible syntax; keep type hints useful (`py.typed` is shipped).
- Measure text only with the helpers in `flexablelib/text_width.py`; never call
  `len()` on user text (ANSI escapes take no columns, CJK and emoji take two).
- Colour is only emitted to a terminal by default and never when `NO_COLOR` is
  set; keep that behaviour.
- Do not add runtime dependencies to the core.

## Adding a border style

Styles are data in `flexablelib/style_compositions.py`. See
[ARCHITECTURE.md](ARCHITECTURE.md) for the field meanings, then regenerate
`style_examples.md` (`python tools/style_examples.py`) and add the name to the
style tests.

## Regenerating README images

```bash
pip install pillow
python3 tools/readme_gallery.py   # writes docs/img/*.png from the current code
```

## Versioning

flexablelib follows [semantic versioning](https://semver.org). Within a major
version, public `Table` attributes and methods are not removed or renamed
without a deprecation warning in at least one prior release.

## Documentation

User documentation lives in the [wiki](https://github.com/Opus-Perpetuus/flexablelib/wiki)
and in `docs/`. If you find a mistake in the wiki, open a documentation issue
or a Discussion with the correction.

## License

By contributing you agree that your contributions are licensed under the
[MIT License](LICENSE).
