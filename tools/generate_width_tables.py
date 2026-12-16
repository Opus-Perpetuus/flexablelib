"""
Generate the Unicode width tables used by the C extension.

The C code cannot call `unicodedata`, so the character categories it needs are
baked into sorted range tables at build-preparation time and searched with a
binary search at runtime.

Both tables are derived from the same `unicodedata` module the pure-Python
fallback consults, so the two implementations agree by construction. Run this
after a CPython upgrade brings in a new Unicode revision:

    python3 tools/generate_width_tables.py

It rewrites flexablelib/_width_tables.h in place, together with
flexablelib/_width_data.py, the same ranges as Python tuples. The pure-Python
fallback reads those instead of asking `unicodedata` at runtime: otherwise
the answer depends on the interpreter's Unicode revision (12.1 on 3.8, 15.1
on 3.13, 16.0 on 3.14) while the extension's tables are fixed when they are
generated, and the two backends drew the same table at different widths.
"""

import sys
import unicodedata

MAX_CODEPOINT = 0x110000
HEADER_PATH = 'flexablelib/_width_tables.h'
PYTHON_PATH = 'flexablelib/_width_data.py'
# The frame extension ships its own copy (it is a separate distribution).
EXTRA_HEADER_PATHS = ['packages/speedups/flexablelib_speedups/_width_tables.h']


def classify(codepoint: int) -> int:
    """
    Width of a codepoint: 0, 1, or 2.

    This is the single definition of character width: both the C tables and
    the Python tables that `text_width.char_width` searches come from it.
    """
    if codepoint == 0:
        return 0
    if codepoint < 32 or 0x7F <= codepoint < 0xA0:
        return 0
    char = chr(codepoint)
    if unicodedata.category(char) in ('Mn', 'Me', 'Cf'):
        return 0
    if 0x1160 <= codepoint <= 0x11FF or 0xD7B0 <= codepoint <= 0xD7FF:
        # Conjoining Hangul vowels and final consonants.
        return 0
    if unicodedata.east_asian_width(char) in ('W', 'F'):
        return 2
    return 1


def build_ranges(width: int):
    """Collapse every codepoint of the given width into (start, end) ranges."""
    ranges = []
    start = None
    for codepoint in range(MAX_CODEPOINT):
        if classify(codepoint) == width:
            if start is None:
                start = codepoint
        elif start is not None:
            ranges.append((start, codepoint - 1))
            start = None
    if start is not None:
        ranges.append((start, MAX_CODEPOINT - 1))
    return ranges


def format_table(name: str, ranges) -> str:
    lines = [f'static const struct width_range {name}[] = {{']
    for start, end in ranges:
        lines.append(f'    {{0x{start:05X}, 0x{end:05X}}},')
    lines.append('};')
    lines.append(f'#define {name.upper()}_COUNT '
                 f'(sizeof({name}) / sizeof({name}[0]))')
    return '\n'.join(lines)


def format_python(name: str, ranges) -> str:
    """Starts and ends as two parallel tuples, ready for `bisect`."""
    out = []
    for suffix, values in (('STARTS', [start for start, _ in ranges]),
                           ('ENDS', [end for _, end in ranges])):
        out.append(f'{name}_{suffix} = (')
        for index in range(0, len(values), 8):
            chunk = values[index:index + 8]
            out.append('    ' + ' '.join(f'0x{value:05X},' for value in chunk))
        out.append(')')
    return '\n'.join(out)


def main() -> int:
    zero_ranges = build_ranges(0)
    wide_ranges = build_ranges(2)

    header = f'''/*
 * Unicode width tables for the flexablelib C extension.
 *
 * GENERATED FILE -- do not edit by hand.
 * Regenerate with: python3 tools/generate_width_tables.py
 *
 * Built against Unicode {unicodedata.unidata_version} (CPython
 * {sys.version_info.major}.{sys.version_info.minor}).
 *
 * Codepoints absent from both tables are one column wide.
 */

#ifndef FLEXABLELIB_WIDTH_TABLES_H
#define FLEXABLELIB_WIDTH_TABLES_H

struct width_range {{
    unsigned int start;
    unsigned int end;
}};

/* Zero-width: control characters, combining marks, format characters,
   conjoining Hangul vowels and final consonants. */
{format_table('zero_width_ranges', zero_ranges)}

/* Double-width: East Asian Wide and Fullwidth, which includes emoji. */
{format_table('wide_ranges', wide_ranges)}

#endif /* FLEXABLELIB_WIDTH_TABLES_H */
'''

    for path in [HEADER_PATH] + EXTRA_HEADER_PATHS:
        with open(path, 'w') as handle:
            handle.write(header)

    python_source = f'''"""
Unicode width tables for the pure-Python fallback.

GENERATED FILE -- do not edit by hand.
Regenerate with: python3 tools/generate_width_tables.py

Built against Unicode {unicodedata.unidata_version} (CPython {sys.version_info.major}.{sys.version_info.minor}), the same
ranges as _width_tables.h, so the C extension and the fallback agree on every
codepoint whatever Unicode revision the running interpreter ships.
"""

UNICODE_VERSION = '{unicodedata.unidata_version}'

{format_python('ZERO_WIDTH', zero_ranges)}

{format_python('WIDE', wide_ranges)}
'''
    with open(PYTHON_PATH, 'w') as handle:
        handle.write(python_source)

    print(f'Unicode {unicodedata.unidata_version}: '
          f'{len(zero_ranges)} zero-width ranges, '
          f'{len(wide_ranges)} wide ranges -> {HEADER_PATH}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
