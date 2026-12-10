<!--
Thanks for the contribution! Please read CONTRIBUTING.md first.
Keep the pull request focused on one change.
-->

## What and why

<!-- One or two sentences: what does this change and what problem does it solve?
     Link the issue: Fixes #123 -->

## Type of change

<!-- Keep the ones that apply. -->

- [ ] Bug fix (non-breaking change that fixes an issue)
- [ ] New feature (non-breaking change that adds behaviour)
- [ ] Breaking change (existing public behaviour changes)
- [ ] New or changed border style / theme
- [ ] Documentation only
- [ ] Tests, tooling or CI only

## How it was tested

<!-- Paste the table, frame or traceback before and after, if the output changed. -->

```text

```

## Checklist

- [ ] A test in `tests/` fails without this change (golden-output tests are the norm)
- [ ] `python -m pytest` passes locally from the repository root
- [ ] The C and pure-Python paths still agree (`FLEXABLELIB_FRAMES=python python -m pytest` if you touched frame, width or measuring code)
- [ ] `CHANGELOG.md` has an *Unreleased* entry if behaviour changed (the version is bumped by maintainers)
- [ ] No new runtime dependency in the core package
- [ ] Documentation updated (`README.md`, `docs/`) if the public API or behaviour changed
- [ ] My contributions are licensed under the project's MIT license and I follow the [Code of Conduct](../CODE_OF_CONDUCT.md)
