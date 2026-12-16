"""
DATA READERS

Builds tables from external sources. Reached through the Table class
methods rather than called directly::

    Table.from_csv('sales.csv')
    Table.from_pandas(dataframe)
    Table.from_html(markup)
    Table.from_excel('report.xlsx', sheet='Q3')
    Table.from_dicts([{'name': 'Ann', 'age': 30}])

CSV, HTML and dict input need nothing beyond the standard library. Only pandas
and Excel require their respective packages, and only when actually used, so
the base install stays dependency-free.

A note on number parsing. Text formats deliver everything as strings, and a
column of strings is left-aligned, so an unparsed CSV of numbers comes out
looking wrong. The readers therefore convert numeric-looking text by default.
That normalises the representation -- '0.0' is read as the float 0.0 and
renders as '0.0' only because the repr happens to agree, while '1.50' becomes
1.5. Where the exact text matters more than the alignment, pass
``parse_numbers=False`` and everything stays a string. This is the tradeoff
tabulate gets wrong in their #299.
"""

import csv as _csv
import io as _io
import re
from html.parser import HTMLParser
from collections.abc import Mapping
from typing import Any, Dict, Iterable, List, Optional, Sequence

# Numeric text that should become a number. Deliberately strict: no leading
# '+', no whitespace, no thousands separators, and no leading zeros, so
# identifiers survive as text.
#
# Leading zeros are the giveaway that a value is an identifier rather than a
# quantity -- postal codes, product references, zero-padded ids. Converting
# '007' to 7 silently destroys data that cannot be recovered from the table,
# so anything with a redundant leading zero stays a string. '0' and '0.5' are
# of course still numbers.
#
# Digits are ASCII only (re.ASCII): int() and float() also read other
# scripts' digits, so '1٣' or '1１' became 13 and 11 while '٣' alone stayed
# text.
_INT_TEXT = re.compile(r'^-?(?:0|[1-9]\d*)$', re.ASCII)
_FLOAT_TEXT = re.compile(r'^-?(?:(?:0|[1-9]\d*)\.\d*|\.\d+)$', re.ASCII)
_EXPONENT_TEXT = re.compile(
    r'^-?(?:(?:0|[1-9]\d*)(?:\.\d*)?|\.\d+)[eE][-+]?\d+$', re.ASCII
)


def parse_value(text: Any, parse_numbers: bool = True) -> Any:
    """
    Convert a string to int or float when it clearly is one.

    Leaves everything else untouched, including empty strings, which stay
    empty rather than becoming a missing value -- that decision belongs to the
    caller, not the parser.
    """
    if not parse_numbers or not isinstance(text, str):
        return text
    stripped = text.strip()
    if not stripped:
        return text
    if _INT_TEXT.match(stripped):
        try:
            return int(stripped)
        except ValueError:
            return text
    if _FLOAT_TEXT.match(stripped) or _EXPONENT_TEXT.match(stripped):
        try:
            number = float(stripped)
        except ValueError:
            return text
        # '1e400' is past what a float holds: keep the text rather than
        # turn it into inf, which would print (and export) as 'inf'.
        return number if number - number == 0 else text
    return text


def _new_table(table_class, headers: Sequence[str], rows: Iterable[Sequence],
               parse_numbers: bool, **options):
    """
    Assemble a Table from headers and rows. Shared by every reader.

    Built column by column, each with its name and data together. Declaring
    the empty columns first and then adding rows loses every header but the
    first, because appending a row wider than the data seen so far triggers
    the automatic column naming.
    """
    table = table_class(**options)
    rows = [list(row) for row in rows]
    for index, header in enumerate(headers):
        column = [
            parse_value(row[index], parse_numbers) if index < len(row) else ''
            for row in rows
        ]
        table.add_column(str(header), column)
    return table


def from_records(table_class, rows: Iterable[Sequence],
                 headers: Optional[Sequence[str]] = None,
                 parse_numbers: bool = True, **options):
    """
    Build from a sequence of rows.

    With no headers, the first row is used as the header row.
    """
    rows = list(rows)
    if rows and all(isinstance(row, Mapping) for row in rows):
        # ``list(dict)`` is its keys, so dict rows (what ``to_records``
        # returns) used to become a table of repeated header names.
        if headers is None:
            return from_dicts(table_class, rows, parse_numbers=parse_numbers,
                              **options)
        headers = list(headers)
        rows = [[row.get(key, '') for key in headers] for row in rows]
        return _new_table(table_class, headers, rows, parse_numbers, **options)
    rows = [list(row) for row in rows]
    if headers is None:
        if not rows:
            return table_class(**options)
        headers, rows = rows[0], rows[1:]
    return _new_table(table_class, headers, rows, parse_numbers, **options)


def from_dicts(table_class, records: Iterable[Dict[str, Any]],
               parse_numbers: bool = False, **options):
    """
    Build from a sequence of mappings, one per row.

    Columns are the union of every key, in the order first encountered, so
    records with differing keys still line up. Missing keys become the table's
    missing value.

    Number parsing is off by default here: a dict already carries typed values,
    so there is nothing to parse and converting would only risk mangling
    strings that happen to look numeric.
    """
    records = list(records)
    headers = []
    for record in records:
        for key in record:
            if key not in headers:
                headers.append(key)
    rows = [[record.get(key, '') for key in headers] for record in records]
    return _new_table(table_class, headers, rows, parse_numbers, **options)


def _csv_reader_kwargs(delimiter=',', dialect=None, quoting=None,
                       quotechar=None, escapechar=None, doublequote=None,
                       lineterminator=None, skipinitialspace=None,
                       strict=None):
    """Build kwargs for ``csv.reader`` / ``csv.writer`` from optional extras."""
    kwargs = {}
    if dialect is not None:
        kwargs['dialect'] = dialect
    else:
        kwargs['delimiter'] = delimiter
    for key, value in (
        ('quoting', quoting),
        ('quotechar', quotechar),
        ('escapechar', escapechar),
        ('doublequote', doublequote),
        ('lineterminator', lineterminator),
        ('skipinitialspace', skipinitialspace),
        ('strict', strict),
    ):
        if value is not None:
            kwargs[key] = value
    # dialect already carries delimiter; still allow override when both given
    if dialect is not None and delimiter is not None and delimiter != ',':
        kwargs['delimiter'] = delimiter
    return kwargs


_BOM = '\ufeff'


def from_csv(table_class, source, parse_numbers: bool = True,
             has_header: bool = True, delimiter: str = ',',
             encoding: str = 'utf-8', dialect=None, quoting=None,
             quotechar=None, escapechar=None, doublequote=None,
             lineterminator=None, skipinitialspace=None, strict=None,
             **options):
    """
    Build from a CSV file path, an open text handle, or CSV text.

    A string holding a line break that is not an existing file is read as
    CSV text, so ``Table.from_csv(table.to_csv())`` round-trips the way
    ``from_markdown`` and ``from_html`` already did with their writers.

    With ``has_header`` false, columns are named automatically.

    Extra ``csv`` dialect knobs (``quoting``, ``quotechar``, ``escapechar``,
    ``doublequote``, ``lineterminator``, ``skipinitialspace``, ``strict``,
    and a registered ``dialect`` name or Dialect instance) are forwarded to
    ``csv.reader``.
    """
    reader_kwargs = _csv_reader_kwargs(
        delimiter=delimiter, dialect=dialect, quoting=quoting,
        quotechar=quotechar, escapechar=escapechar,
        doublequote=doublequote, lineterminator=lineterminator,
        skipinitialspace=skipinitialspace, strict=strict,
    )
    if isinstance(source, str) and ('\n' in source or '\r' in source):
        import os
        if not os.path.isfile(source):
            source = _io.StringIO(source, newline='')
    if hasattr(source, 'read'):
        reader = _csv.reader(source, **reader_kwargs)
        rows = [row for row in reader]
    else:
        with open(source, 'r', newline='', encoding=encoding) as handle:
            rows = [row for row in _csv.reader(handle, **reader_kwargs)]

    if rows and rows[0] and rows[0][0].startswith(_BOM):
        # Excel and Notepad save UTF-8 CSV with a byte-order mark, which
        # ``encoding='utf-8'`` keeps as the first character of the first
        # header: ``table.headers[0] == '\ufeffName'`` and lookups by 'Name'
        # failed.
        rows[0][0] = rows[0][0][len(_BOM):]
    if not rows:
        return table_class(**options)
    if has_header:
        return _new_table(table_class, rows[0], rows[1:], parse_numbers,
                          **options)
    width = max(len(row) for row in rows)
    headers = [f'column {i + 1}' for i in range(width)]
    return _new_table(table_class, headers, rows, parse_numbers, **options)


class _TableExtractor(HTMLParser):
    """
    Pulls rows out of HTML <table> elements.

    Written against the standard library rather than lxml so that reading HTML
    needs no dependency. It handles the structure tables actually use -- thead,
    tbody, th, td, nested inline markup -- but it is not a general HTML
    sanitiser and does not evaluate scripts or styles.

    Nested tables are not descended into; the cell keeps the text of the inner
    table flattened, which is almost always what a reader wants.
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables: List[List[List[str]]] = []
        self._table_depth = 0
        self._current_table = None
        self._current_row = None
        self._current_cell = None
        self._header_flags: List[bool] = []
        self._row_is_header = False
        # Per table: which rows are <th> rows, and the rowspan/colspan blocks
        # as (row, column, last_row, last_column) in the expanded grid.
        self.header_flags: List[List[bool]] = []
        self.spans: List[List[tuple]] = []
        self._cell_span = (1, 1)

    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            self._table_depth += 1
            if self._table_depth == 1:
                self._current_table = []
                self._header_flags = []
            return
        if self._table_depth != 1:
            return
        if tag == 'tr':
            self._current_row = []
            self._row_is_header = False
        elif tag in ('td', 'th'):
            self._current_cell = []
            self._cell_span = (_span(attrs, 'rowspan'), _span(attrs, 'colspan'))
            if tag == 'th':
                self._row_is_header = True

    def handle_endtag(self, tag):
        if tag == 'table':
            if self._table_depth == 1 and self._current_table is not None:
                grid, spans = _expand_spans(self._current_table)
                self.tables.append(grid)
                self.spans.append(spans)
                self.header_flags.append(list(self._header_flags))
                self._current_table = None
            self._table_depth = max(0, self._table_depth - 1)
            return
        if self._table_depth != 1:
            return
        if tag in ('td', 'th') and self._current_cell is not None:
            text = ''.join(self._current_cell)
            # Collapse whitespace the way a browser would render it.
            cleaned = ' '.join(text.split())
            if self._current_row is not None:
                self._current_row.append((cleaned,) + self._cell_span)
            self._current_cell = None
        elif tag == 'tr' and self._current_row is not None:
            self._current_table.append(self._current_row)
            self._header_flags.append(self._row_is_header)
            self._current_row = None

    def handle_data(self, data):
        if self._current_cell is not None:
            self._current_cell.append(data)

    def header_row_index(self, table: int = 0) -> Optional[int]:
        """Index of the first row made of <th> cells in one table, if any."""
        for index, is_header in enumerate(self.header_flags[table]):
            if is_header:
                return index
        return None


def _span(attrs, name) -> int:
    """A rowspan/colspan attribute as a sane positive int (default 1)."""
    for key, value in attrs:
        if key == name:
            try:
                return max(1, min(int(str(value).strip()), 1000))
            except ValueError:
                return 1
    return 1


def _expand_spans(rows):
    """
    Lay ``(text, rowspan, colspan)`` cells out on a grid, as a browser does.

    The cells a span covers are absent from the markup, so reading cells in
    order slid every later value of those rows one column left. Covered
    cells become '' and each span is returned as a block.
    """
    cells, spans = {}, []
    for r, row in enumerate(rows):
        c = 0
        for text, rowspan, colspan in row:
            while (r, c) in cells:
                c += 1
            rowspan = min(rowspan, len(rows) - r)
            for dr in range(rowspan):
                for dc in range(colspan):
                    cells[(r + dr, c + dc)] = text if dr == dc == 0 else ''
            if rowspan > 1 or colspan > 1:
                spans.append((r, c, r + rowspan - 1, c + colspan - 1))
            c += colspan
    out = []
    for r in range(len(rows)):
        width = max([c + 1 for (rr, c) in cells if rr == r] + [0])
        out.append([cells.get((r, c), '') for c in range(width)])
    return out, spans


_PAYLOAD_RE = re.compile(r'^var DATA = (\{.*\});$', re.MULTILINE)


def _flexablelib_payload(markup: str):
    """The ``{headers, rows}`` JSON a ``to_html`` page embeds, or None."""
    import json
    match = _PAYLOAD_RE.search(markup)
    if match is None:
        return None
    try:
        payload = json.loads(match.group(1))
    except ValueError:
        return None
    if not isinstance(payload, dict):
        return None
    headers, rows = payload.get('headers'), payload.get('rows')
    if not isinstance(headers, list) or not isinstance(rows, list):
        return None
    return {'headers': headers, 'rows': rows}


def from_html(table_class, source, index: int = 0, parse_numbers: bool = True,
              encoding: str = 'utf-8', **options):
    """
    Build from an HTML table.

    ``source`` may be markup, a file path, or an open handle. ``index``
    selects which table in the document to read when there is more than one.

    Uses the standard library's HTML parser, so this needs no dependency.
    A row of <th> cells becomes the header; otherwise the first row does.
    """
    if hasattr(source, 'read'):
        markup = source.read()
    elif isinstance(source, str) and '<' in source:
        markup = source
    else:
        with open(source, 'r', encoding=encoding) as handle:
            markup = handle.read()

    extractor = _TableExtractor()
    extractor.feed(markup)
    extractor.close()

    if not extractor.tables:
        raise ValueError('no <table> element found')
    if not -len(extractor.tables) <= index < len(extractor.tables):
        raise IndexError(
            f'table index {index} out of range; '
            f'the document has {len(extractor.tables)}'
        )

    rows = extractor.tables[index]
    if len(extractor.tables) == 1 and len(rows) <= 1:
        # ``Table.to_html`` renders its rows from an inline JSON payload, so
        # the <tbody> is empty in the markup. Read that payload instead of
        # returning a header-only table for our own export.
        payload = _flexablelib_payload(markup)
        if payload is not None:
            return _new_table(table_class, payload['headers'],
                              payload['rows'], parse_numbers, **options)
    if not rows:
        return table_class(**options)

    header_index = extractor.header_row_index(index)
    if header_index is None or header_index >= len(rows):
        header_index = 0
    headers = rows[header_index]
    body = rows[:header_index] + rows[header_index + 1:]

    # Ragged rows are padded so every row reaches the column count.
    width = max([len(headers)] + [len(row) for row in body]) if body else len(headers)
    headers = list(headers) + [f'column {i + 1}' for i in range(len(headers), width)]
    body = [list(row) + [''] * (width - len(row)) for row in body]

    table = _new_table(table_class, headers, body, parse_numbers, **options)
    # Restore rowspan/colspan blocks that lie wholly in the body as merges.
    for first_row, first_col, last_row, last_col in extractor.spans[index]:
        if first_row <= header_index <= last_row:
            continue
        shift = 1 if first_row > header_index else 0
        first_row, last_row = first_row - shift, last_row - shift
        if last_row >= table.row_count or last_col >= table.column_count:
            continue
        try:
            table.merge_cells(first_row, first_col, last_row, last_col)
        except ValueError:
            continue
    return table


def from_pandas(table_class, dataframe, include_index: bool = False, **options):
    """
    Build from a pandas DataFrame or Series.

    Values are taken as they are; pandas has already typed them, so no parsing
    happens. NaN, NaT and None become the table's missing sentinel, so they
    render as ``missing_value`` and leave the column's type alone -- a numeric
    column with gaps stays numeric and stays right-aligned. Letting the float
    NaN through instead would print 'nan' in the cell, which is tabulate #316.
    """
    try:
        import pandas
    except ImportError:  # pragma: no cover - depends on the environment
        raise ImportError(
            'reading a DataFrame requires pandas. '
            'Install it with: pip install flexablelib[pandas]'
        )

    if isinstance(dataframe, pandas.Series):
        dataframe = dataframe.to_frame()

    frame = dataframe.reset_index() if include_index else dataframe

    # Column by column, name and data together. Declaring the columns empty
    # and then adding rows loses every header but the first.
    table = table_class(**options)
    for name in frame.columns:
        # None, not '', for absent values: an empty string is a legitimate
        # string value, so it would make the column textual and left-align
        # the numbers. None is what the table treats as missing.
        table.add_column(str(name), [
            table.missing if _is_missing(value, pandas) else value
            for value in frame[name].tolist()
        ])
    return table


def _is_missing(value, pandas) -> bool:
    """True for any of the several things pandas uses to mean 'no value'."""
    try:
        result = pandas.isna(value)
    except (TypeError, ValueError):
        return False
    # isna on a list-like returns an array rather than a bool. A cell holding
    # a list is not itself missing, so anything non-boolean answers False.
    return result if isinstance(result, bool) else False


def from_excel(table_class, path, sheet=None, has_header: bool = True,
               parse_numbers: bool = False, **options):
    """
    Build from a worksheet in an .xlsx file.

    ``sheet`` takes a name or a zero-based index; the active sheet is used by
    default. Cells arrive already typed from the workbook, so parsing is off.
    """
    try:
        from openpyxl import load_workbook
    except ImportError:  # pragma: no cover - depends on the environment
        raise ImportError(
            'reading Excel requires openpyxl. '
            'Install it with: pip install flexablelib[excel]'
        )

    # read_only hides merged cell ranges; we need them to rebuild merges.
    workbook = load_workbook(filename=path, read_only=False, data_only=True)
    try:
        if sheet is None:
            worksheet = workbook.active
        elif isinstance(sheet, int):
            worksheet = workbook[workbook.sheetnames[sheet]]
        else:
            worksheet = workbook[sheet]

        rows = [
            ['' if cell is None else cell for cell in row]
            for row in worksheet.iter_rows(values_only=True)
        ]
        merge_ranges = [
            (merged.min_row, merged.min_col, merged.max_row, merged.max_col)
            for merged in worksheet.merged_cells.ranges
        ]
    finally:
        workbook.close()

    if not rows:
        return table_class(**options)
    if has_header:
        table = _new_table(table_class, rows[0], rows[1:], parse_numbers,
                           **options)
        header_rows = 1
    else:
        width = max(len(row) for row in rows)
        headers = [f'column {i + 1}' for i in range(width)]
        table = _new_table(table_class, headers, rows, parse_numbers, **options)
        header_rows = 0

    # Excel rows/cols are 1-based. Body rows start after the header row when
    # has_header is set. Skip merges that only cover the header.
    for min_row, min_col, max_row, max_col in merge_ranges:
        # Header-only or header-spanning merges are not table body merges.
        if min_row <= header_rows:
            continue
        first_row = min_row - header_rows - 1
        last_row = max_row - header_rows - 1
        first_column = min_col - 1
        last_column = max_col - 1
        if first_row == last_row and first_column == last_column:
            continue
        if last_row < 0 or last_column < 0:
            continue
        if last_row >= table.row_count or last_column >= table.column_count:
            continue
        try:
            table.merge_cells(first_row, first_column, last_row, last_column)
        except ValueError:
            # Overlaps or single cells from odd sheets: skip rather than fail.
            continue
    return table


def _split_pipe_row(body: str) -> List[str]:
    """
    Split a Markdown row on unescaped pipes and unescape ``\\|``.

    ``to_markdown`` writes a literal pipe as ``\\|``; splitting on every
    ``|`` cut such a cell in two and left a stray backslash behind, so the
    table did not round-trip.

    A pipe after a run of backslashes is always escaped, as on GitHub; the
    writer doubles the backslashes before a pipe, so ``2k + 1`` of them stand
    for ``k`` literal ones and the pipe.
    """
    cells, current, i = [], [], 0
    while i < len(body):
        ch = body[i]
        if ch == '\\':
            run = i
            while run < len(body) and body[run] == '\\':
                run += 1
            if run < len(body) and body[run] == '|':
                current.append('\\' * ((run - i - 1) // 2) + '|')
                i = run + 1
                continue
        if ch == '|':
            cells.append(''.join(current))
            current = []
        else:
            current.append(ch)
        i += 1
    cells.append(''.join(current))
    return cells


def from_markdown(table_class, source, parse_numbers: bool = True, **options):
    """
    Parse a GitHub-flavoured Markdown pipe table into a Table.

    Accepts a string, a path, or a readable. The separator row
    (``| --- | :---: | ---: |``) sets ``col_alignment`` when present and is
    not stored as data. Round-trips with ``Table.to_markdown()``.
    """
    import os
    if hasattr(source, 'read'):
        text = source.read()
        if isinstance(text, bytes):
            text = text.decode('utf-8')
    elif isinstance(source, (str, bytes, os.PathLike)) and not (
        isinstance(source, str) and '\n' in source
    ) and os.path.isfile(str(source)):
        with open(source, encoding='utf-8') as fh:
            text = fh.read()
    else:
        text = source.decode('utf-8') if isinstance(source, bytes) else str(source)

    # A byte-order mark is not whitespace to str.strip(), and left in place
    # it hid the header row's leading pipe.
    if text.startswith(_BOM):
        text = text[len(_BOM):]
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    rows_raw = []
    for ln in lines:
        if '|' not in ln:
            continue
        body = ln[1:] if ln.startswith('|') else ln
        if body.endswith('|') and not body.endswith('\\|'):
            body = body[:-1]
        rows_raw.append([c.strip() for c in _split_pipe_row(body)])

    if not rows_raw:
        return _new_table(table_class, [], [], parse_numbers, **options)

    def _is_sep_row(cells):
        if not cells:
            return False
        for token in cells:
            token = token.strip()
            if not token or '-' not in token:
                return False
            if token.replace(':', '').replace('-', '').strip():
                return False
        return True

    headers = rows_raw[0]
    align_from_sep = None
    data_start = 1
    if len(rows_raw) > 1 and _is_sep_row(rows_raw[1]):
        align_from_sep = []
        for cell in rows_raw[1]:
            token = cell.strip()
            left = token.startswith(':')
            right = token.endswith(':')
            if left and right:
                align_from_sep.append('c')
            elif right:
                align_from_sep.append('r')
            else:
                align_from_sep.append('l')
        data_start = 2

    width = len(headers)
    normalized = []
    for row in rows_raw[data_start:]:
        row = list(row)
        if len(row) < width:
            row = row + [''] * (width - len(row))
        elif len(row) > width:
            row = row[:width]
        normalized.append(row)

    table = _new_table(table_class, headers, normalized, parse_numbers, **options)
    if align_from_sep is not None:
        try:
            table.col_alignment = align_from_sep
        except Exception:
            pass
    return table
