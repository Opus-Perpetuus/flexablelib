# Security policy

## Supported versions

| Version | Supported |
| --- | --- |
| 3.x (latest release) | ✓ |
| < 3.0 | ✗ |

Fixes ship in a new 3.x release; please upgrade to the latest. This applies
to all four packages (`flexablelib`, `flexablelib-tui`, `flexablelib-components`
and `flexablelib-speedups`), which are released together with one version
number.

## Reporting a vulnerability

Please **do not** open a public issue for security problems. Use GitHub's
private reporting instead:
<https://github.com/Opus-Perpetuus/flexablelib/security/advisories/new>.

Include the affected version, a minimal reproduction and the impact you
expect. We aim to acknowledge reports within 5 business days and to publish a
fix and advisory as soon as one is ready.

## Scope notes

flexablelib renders data you give it. These areas deserve care in your own
code, and reports about them are welcome:

- **Terminal escape sequences.** Cell text is printed as-is; if you render
  untrusted input to a terminal, strip control characters first.
- **HTML export.** `to_html` escapes cell text. Report any case where
  untrusted cell content can inject markup or script.
- **Pictures.** `Image` can download an `http(s)` URL (5 s timeout, 64 MB cap);
  `Authorization`, `Proxy-Authorization` and `Cookie` headers are not forwarded
  on redirects. Decoding of damaged or hostile image files is in scope.
- **Terminal input and links.** Components that open links or files do so only
  on an explicit user action. Report any path that runs something without one.

Conduct problems are not security issues; see the
[Code of Conduct](CODE_OF_CONDUCT.md).
