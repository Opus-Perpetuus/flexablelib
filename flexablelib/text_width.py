"""
VISIBLE TEXT WIDTH

Every layout decision in this package depends on one question: how many terminal
columns does this string occupy? `len()` is the wrong answer twice over.

1. ANSI escape sequences take zero columns. `len('\\x1b[31mab\\x1b[0m')` is 11,
   but the terminal shows two characters. Measuring with `len()` makes every
   coloured table drift out of alignment.
2. Not every character is one column wide. CJK ideographs, Hangul, and most
   emoji occupy two. Combining marks, zero-width joiners, and variation
   selectors occupy none.

This module is the single source of truth for that measurement, and for the
padding, truncation, and wrapping built on top of it. Nothing else in the
package should call `len()` on user data.

A C implementation of the hot paths lives in `_speedups`; it is loaded by
`fast.py` when available. The functions here are the reference behaviour and
the fallback, and the two must agree exactly.
"""

import re
from bisect import bisect_right
from typing import Iterator, List, Tuple

from ._width_data import (
    EMOJI_ENDS,
    EMOJI_STARTS,
    MODIFIER_BASE_ENDS,
    MODIFIER_BASE_STARTS,
    WIDE_ENDS,
    WIDE_STARTS,
    ZERO_WIDTH_ENDS,
    ZERO_WIDTH_STARTS,
)

# Matches the escape sequences a terminal consumes without advancing the cursor.
#
# Three families, and the order of alternation matters:
#   CSI  \x1b[ ... final byte in @-~     colours, cursor movement
#   OSC  \x1b] ... terminated by BEL or ST    hyperlinks (OSC 8), window titles
#   Fe   \x1b followed by one byte in @-_     two-byte escapes
#
# OSC must be tried before the two-byte form, because ']' (0x5D) falls inside
# the 0x5C-0x5F range and would otherwise match as a bare two-byte escape,
# leaving the hyperlink payload to be counted as visible text.
_ANSI_RE = re.compile(
    r'\x1b'
    r'(?:'
    r'\][^\x07\x1b]*(?:\x07|\x1b\\)'
    r'|\[[0-?]*[ -/]*[@-~]'
    r'|[@-Z\\-_]'
    r')'
)

_RESET = '\x1b[0m'

# Select Graphic Rendition: the CSI escapes (final byte 'm') that set colour
# and attributes. Only these leave state open that a reset has to close.
_SGR_RE = re.compile(r'\x1b\[([0-9;:]*)m')


def sgr_is_open(text: str) -> bool:
    """
    Whether `text` leaves a colour or attribute switched on at its end.

    True when the last SGR escape in the text is anything other than a full
    reset (``ESC[0m`` or ``ESC[m``). Partial resets such as ``ESC[39m`` count
    as open: closing them again is harmless, leaving them open is not.
    """
    last = None
    for last in _SGR_RE.finditer(text):
        pass
    return last is not None and last.group(1) not in ('', '0')

# U+FE0F asks for the emoji presentation of the character before it. It has no
# width of its own; what it does is make that character two columns wide.
VARIATION_SELECTOR_16 = '\ufe0f'

# Emoji sequences that draw a single glyph: skin-tone modifiers, the pairs
# of regional indicators that make a flag, and the enclosing keycap.
SKIN_TONE_FIRST = 0x1F3FB
SKIN_TONE_LAST = 0x1F3FF
REGIONAL_INDICATOR_FIRST = 0x1F1E6
REGIONAL_INDICATOR_LAST = 0x1F1FF

# ASCII control characters, which are zero-width. Used to guard the fast path
# in visible_width().
_CONTROL_RE = re.compile(r'[\x00-\x1f\x7f]')

# Character widths are looked up far more often than they are distinct, so the
# results are memoised. In the C implementation this becomes a lookup table.
_width_cache = {}


def char_width(char: str) -> int:
    """
    Terminal columns occupied by a single character: 0, 1, or 2.

    Zero-width: combining marks (Mn), enclosing marks (Me), format
    characters (Cf, which covers the zero-width joiner and directional
    marks), and the Hangul jamo vowels and final consonants
    (U+1160-U+11FF, U+D7B0-U+D7FF), which a terminal stacks onto the
    leading consonant before them to draw one two-column syllable.
    Double-width: anything East Asian Wide or Fullwidth, which in current
    Unicode includes the emoji blocks.

    East Asian Ambiguous (category 'A') is treated as one column. It renders as
    two only in legacy CJK terminal fonts; one is correct everywhere else, and
    it is what every other table library assumes.
    """
    cached = _width_cache.get(char)
    if cached is not None:
        return cached

    codepoint = ord(char)
    # The ranges come from tools/generate_width_tables.py, the same tables
    # the C extension is built with. Asking unicodedata here made the answer
    # depend on the interpreter's Unicode revision: on 3.8-3.13 the trigrams
    # (U+2630) and hexagrams (U+4DC0), which Unicode 16 made wide, measured
    # one column in Python and two in C, so a table drew differently
    # depending on whether the extension was installed.
    index = bisect_right(ZERO_WIDTH_STARTS, codepoint) - 1
    if index >= 0 and codepoint <= ZERO_WIDTH_ENDS[index]:
        width = 0
    else:
        index = bisect_right(WIDE_STARTS, codepoint) - 1
        width = 2 if index >= 0 and codepoint <= WIDE_ENDS[index] else 1

    _width_cache[char] = width
    return width


def strip_ansi(text: str) -> str:
    """Remove every escape sequence, leaving only the characters that print."""
    return _ANSI_RE.sub('', text)


def has_ansi(text: str) -> bool:
    """True if the string carries any escape sequence."""
    return _ANSI_RE.search(text) is not None


def _in_table(codepoint: int, starts, ends) -> bool:
    index = bisect_right(starts, codepoint) - 1
    return index >= 0 and codepoint <= ends[index]


def is_emoji(codepoint: int) -> bool:
    """Whether the codepoint has the Unicode `Emoji` property."""
    return _in_table(codepoint, EMOJI_STARTS, EMOJI_ENDS)


def _is_modifier_base(codepoint: int) -> bool:
    return _in_table(codepoint, MODIFIER_BASE_STARTS, MODIFIER_BASE_ENDS)


def _is_skin_tone(codepoint: int) -> bool:
    return SKIN_TONE_FIRST <= codepoint <= SKIN_TONE_LAST


def _is_regional_indicator(codepoint: int) -> bool:
    return REGIONAL_INDICATOR_FIRST <= codepoint <= REGIONAL_INDICATOR_LAST


def _is_keycap_base(codepoint: int) -> bool:
    return codepoint in (0x23, 0x2A) or 0x30 <= codepoint <= 0x39


def measured_clusters(text: str) -> Iterator[Tuple[str, int]]:
    """
    Walk an escape-free string as (cluster, width) pairs.

    A cluster is one character, plus the emoji presentation selector that
    follows it if there is one. U+FE0F has no width of its own, but it turns
    the character before it into an emoji, and an emoji is two columns wide
    even where the bare character is one: `⚠` measures 1, `⚠️` measures 2.
    Summing per character therefore under-measures every status column
    anyone actually writes, and cutting between a character and its selector
    leaves the selector stranded on the next cell.

    Only a character with the Unicode `Emoji` property can be promoted. A
    selector after anything else (a space, a letter, an ideograph) changes
    nothing on screen, but it used to widen a one-column character all the
    same: the padding space a cell puts before a leading stray selector
    became two columns, and the row came out one column too wide.

    The other emoji sequences that draw one glyph are kept together too:

    * a skin-tone modifier (U+1F3FB-U+1F3FF) after an emoji modifier base
      belongs to it and adds nothing: `👍🏽` is two columns, not four;
    * the two regional indicators of a flag are one cluster of two columns;
    * a keycap (U+20E3), with or without U+FE0F, stays with its digit, `#`
      or `*`.

    A skin-tone modifier also asks for the emoji presentation of its base,
    so `☝🏻` is two columns even though `☝` alone is one.

    Emoji joined by ZWJ into a single glyph -- a family, a flag -- are not
    handled. Terminals disagree on how wide those are, so there is no
    measurement that is right everywhere.
    """
    pending = None
    pending_width = 0
    base = -1            # first codepoint of the pending cluster
    selectors = False    # the pending cluster ends with U+FE0F
    modifiers = False    # the pending cluster ends with a skin-tone modifier
    indicators = 0       # regional indicators in the pending cluster
    keycap = False       # the pending cluster ends with U+20E3

    for char in text:
        codepoint = ord(char)
        if pending is not None:
            if codepoint == 0xFE0F:
                # A selector after the keycap itself ('1\u20e3\ufe0f') does
                # not widen: the keycap is zero-width and stays so.
                if (pending_width == 1 and not modifiers and not keycap
                        and is_emoji(base)):
                    pending_width = 2
                pending += char
                selectors = True
                continue
            if (_is_skin_tone(codepoint) and _is_modifier_base(base)
                    and (not selectors or pending.endswith(
                        VARIATION_SELECTOR_16))):
                if pending_width < 2:
                    pending_width = 2
                pending += char
                selectors = False
                modifiers = True
                indicators = 0
                continue
            if (codepoint == 0x20E3 and _is_keycap_base(base)
                    and not modifiers):
                pending += char
                selectors = False
                keycap = True
                continue
            if (_is_regional_indicator(codepoint) and indicators == 1
                    and not selectors):
                pending += char
                pending_width += char_width(char)
                indicators = 2
                continue
            yield pending, pending_width
        pending = char
        pending_width = char_width(char)
        base = codepoint
        selectors = modifiers = keycap = False
        indicators = 1 if _is_regional_indicator(codepoint) else 0

    if pending is not None:
        yield pending, pending_width


def measured_tokens(text: str) -> Iterator[Tuple[str, str, int]]:
    """
    Walk a string as ('ansi', sequence, 0) and ('text', cluster, width).

    The clusters are those of `measured_clusters`, with one difference: an
    emoji presentation selector cut off from its character by an escape
    (``'⚠\x1b[0m\ufe0f'``) still promotes that character, as it does on a
    terminal and in `visible_width`. Walking each run of text on its own
    gave that selector no width, so the cutting functions counted one
    column fewer than `visible_width` and a padded cell came out one too
    wide. The stranded selector is its own cluster, one column wide.

    A skin-tone modifier, a keycap or the second half of a flag cut off by
    an escape is handled the same way: it is its own cluster, and it adds
    whatever it would have added inside the cluster (`👍🏽` split by an
    escape still measures two).
    """
    # State of the last printable cluster, so a sequence cut by an escape
    # can be finished on the other side of it.
    previous = 0         # its width
    base = -1
    selectors = False
    modifiers = False
    indicators = 0
    keycap = False
    seen = False

    for kind, value in tokenize(text):
        if kind == 'ansi':
            yield kind, value, 0
            continue
        clusters = list(measured_clusters(value))
        offsets = []
        offset = 0
        for cluster, _ in clusters:
            offsets.append(offset)
            offset += len(cluster)
        position = 0
        while position < len(clusters):
            cluster, width = clusters[position]
            offset = offsets[position]
            position += 1
            codepoint = ord(cluster[0])
            if seen and codepoint == 0xFE0F:
                width = 0
                if previous == 1 and not modifiers and not keycap and is_emoji(base):
                    width = 1
                    previous = 2
                selectors = True
            elif (seen and _is_skin_tone(codepoint)
                    and _is_modifier_base(base)
                    and (not selectors or cluster[0] != '')):
                width = 2 - previous if previous < 2 else 0
                previous = 2
                selectors = False
                modifiers = True
                indicators = 0
            elif (seen and codepoint == 0x20E3 and _is_keycap_base(base)
                    and not modifiers):
                width = 0
                selectors = False
                keycap = True
            elif (seen and _is_regional_indicator(codepoint)
                    and indicators == 1 and not selectors):
                # This indicator pairs with the one before the escape. The
                # rest of the cluster, paired within its own run, starts a
                # new flag: '🇺\x1b[0m🇸🇹' is 🇺🇸 and then 🇹.
                indicators = 2
                previous = 2
                if len(cluster) > 1:
                    if _is_regional_indicator(ord(cluster[1])):
                        # Pair the rest of the run afresh, as if it began
                        # after this indicator.
                        rest = list(measured_clusters(
                            value[offset + 1:]))
                        clusters[position:] = rest
                        del offsets[position:]
                        following = offset + 1
                        for piece, _ in rest:
                            offsets.append(following)
                            following += len(piece)
                    else:
                        # Selectors after it: the cluster measured on its
                        # own counts them as widening this indicator, but
                        # the pair is two columns already.
                        width -= 1
                    if len(cluster) > 1 and not _is_regional_indicator(
                            ord(cluster[1])):
                        # Keep the selectors attached to this indicator.
                        cluster = cluster[0] + cluster[1:]
                    else:
                        cluster = cluster[0]
                    width = 1
            else:
                # A fresh cluster: describe it for whatever follows.
                previous = width
                base = codepoint
                selectors = cluster.endswith(VARIATION_SELECTOR_16)
                modifiers = _is_skin_tone(ord(cluster[-1]))
                # Still "after the keycap" when selectors follow it.
                keycap = '⃣' in cluster and set(
                    cluster[cluster.index('⃣') + 1:]) <= {
                        VARIATION_SELECTOR_16}
                indicators = 0
                if _is_regional_indicator(base):
                    indicators = sum(
                        1 for c in cluster if _is_regional_indicator(ord(c)))
                seen = True
            yield 'text', cluster, width


def visible_width(text: str) -> int:
    """
    Terminal columns occupied by a string.

    This is the function that replaces `len()` throughout the package.
    """
    if not text:
        return 0
    # The common case is printable ASCII, where the width is simply the length.
    # Checking for that is much cheaper than walking the string.
    #
    # The control-character test is not optional: tabs, backspaces and bells
    # are ASCII but measure zero, so returning len() for a string containing
    # them would contradict char_width and put this function out of step with
    # the C implementation.
    if text.isascii() and not _CONTROL_RE.search(text):
        return len(text)
    return sum(width for _, width in measured_clusters(strip_ansi(text)))


def expand_tabs(text: str, tabsize: int = 8) -> str:
    """
    Replace every tab with the spaces that reach the next tab stop.

    Unlike `str.expandtabs`, the column is counted in terminal columns: escape
    sequences take none and wide characters take two, so `'漢\tx'` puts `x` at
    column 8 just as a terminal would, and a coloured cell expands the same as
    a plain one. Each line restarts at column 0.
    """
    if '\t' not in text:
        return text
    size = max(int(tabsize), 1)
    out = []
    column = 0
    for kind, cluster, width in measured_tokens(text):
        if kind == 'ansi':
            out.append(cluster)
        elif cluster == '\t':
            step = size - column % size
            out.append(' ' * step)
            column += step
        elif cluster in ('\n', '\r'):
            out.append(cluster)
            column = 0
        else:
            out.append(cluster)
            column += width
    return ''.join(out)


def tokenize(text: str) -> Iterator[Tuple[str, str]]:
    """
    Split into ('ansi', sequence) and ('text', run) pairs, in order.

    Padding, truncation, and wrapping all need to walk the printable characters
    while carrying the escape sequences along untouched. Reassembling every
    token in order reproduces the input exactly.
    """
    position = 0
    for match in _ANSI_RE.finditer(text):
        if match.start() > position:
            yield ('text', text[position:match.start()])
        yield ('ansi', match.group())
        position = match.end()
    if position < len(text):
        yield ('text', text[position:])


def partition_by_width(text: str, start: int, end: int) -> Tuple[str, str, str]:
    """
    Split a string at two visible-column offsets.

    Returns the part before column `start`, the part covering columns
    `[start, end)`, and the part from column `end` on, so that concatenating
    the three reproduces the input exactly.

    Cutting on visible columns rather than string indexes is what makes a
    coloured table rewritable at all. `\\x1b[1;35m` is seven characters and no
    columns, so a raw slice taken at a column offset lands in the middle of the
    escape: it splits the sequence, leaks the remainder as literal text, and
    puts every offset after it out by seven. That is one bug, not two -- the
    same mistake shows up as a widened row and as a merge that quietly does
    nothing.

    Escape sequences are never split; each is kept with the region whose
    columns it opens. A double-width cluster that straddles a boundary is kept
    whole and assigned to the region its first column falls in. Table cells are
    padded to exact widths and joined with single-column rules, so boundaries
    fall between clusters and that case does not arise here.
    """
    before: List[str] = []
    inside: List[str] = []
    after: List[str] = []
    column = 0

    for _, value, cluster_width in measured_tokens(text):
        bucket = (before if column < start
                  else inside if column < end
                  else after)
        bucket.append(value)
        column += cluster_width

    return ''.join(before), ''.join(inside), ''.join(after)


def strip_by_width(text: str) -> str:
    """
    Drop leading and trailing whitespace, keeping every escape sequence.

    `str.strip()` cannot do this. A cell coloured by `column_colors` reads
    `\\x1b[1;35m Jane \\x1b[0m`: the spaces are the cell margin, but they sit
    between escapes, so the string neither starts nor ends with whitespace and
    `strip()` returns it untouched. Padding that into a wider merged span then
    puts the text off centre by the margin.

    Escapes found outside the trimmed range are kept, at the end they were
    found on. They are what colours the text; dropping them would strip a
    merged cell of the styling the cell it came from had.
    """
    pieces = []
    for kind, value in tokenize(text):
        if kind == 'ansi':
            pieces.append((True, value))
        else:
            for cluster, _ in measured_clusters(value):
                pieces.append((False, cluster))

    # Escapes are skipped over rather than stopping the scan: the whitespace
    # being trimmed usually sits *inside* them, which is the whole reason
    # str.strip() is no use here.
    content = [
        position for position, (is_ansi, value) in enumerate(pieces)
        if not is_ansi and not value.isspace()
    ]
    if not content:
        return ''.join(value for is_ansi, value in pieces if is_ansi)

    first, last = content[0], content[-1] + 1
    leading = ''.join(value for is_ansi, value in pieces[:first] if is_ansi)
    trailing = ''.join(value for is_ansi, value in pieces[last:] if is_ansi)
    body = ''.join(value for _, value in pieces[first:last])
    return leading + body + trailing


def slice_by_width(text: str, start: int, end: int) -> str:
    """
    The part of `text` occupying visible columns `[start, end)`.

    If the slice carries any escape sequence it is closed with a reset, since
    the sequence that would have closed it may well sit outside the cut. This
    is the same convention `truncate_to_width` follows, and for the same
    reason: a slice that leaves colour open bleeds it into whatever is printed
    next.
    """
    _, inside, _ = partition_by_width(text, start, end)
    if inside and sgr_is_open(inside):
        inside += _RESET
    return inside


def splice_by_width(text: str, start: int, end: int, replacement: str) -> str:
    """
    Replace the visible columns `[start, end)` of `text` with `replacement`.

    Whatever the replacement measures is what the result measures there; the
    caller is responsible for handing over a string of the right visible width.

    The replacement is printed in the colour in force where the range starts.
    Escape sequences found inside the range are not dropped: they are put
    back after the replacement, so the text after the range keeps the colour
    it had. Dropping them lost a colour that opened on the first replaced
    column (the rest of the cell came out plain) and a reset that closed on
    the last one (the colour bled into everything printed next). SGR escapes
    cancelled by a full reset inside the range are left out, replaced by that
    reset only when a colour is open before the range.
    """
    before, inside, after = partition_by_width(text, start, end)
    # Escapes at the very start of `after` sit on the boundary column too
    # (a reset closing the last replaced character lands there), so they are
    # weighed together with the ones inside.
    after_tokens = list(tokenize(after))
    lead = 0
    while lead < len(after_tokens) and after_tokens[lead][0] == 'ansi':
        lead += 1
    rest = ''.join(value for _, value in after_tokens[lead:])
    kept = []
    for kind, value in list(tokenize(inside)) + after_tokens[:lead]:
        if kind != 'ansi':
            continue
        match = _SGR_RE.fullmatch(value)
        if match and match.group(1) in ('', '0'):
            kept = [value for value in kept if not _SGR_RE.fullmatch(value)]
            if sgr_is_open(before):
                kept.append(_RESET)
        else:
            kept.append(value)
    return before + replacement + ''.join(kept) + rest


def pad_to_width(text: str, width: int, align: str = 'l', fill: str = ' ') -> str:
    """
    Pad to an exact visible width.

    `align` is 'l', 'r', or 'c'. Padding is appended outside any escape
    sequences, so the fill never inherits the cell's colour — a right-aligned
    red cell gets uncoloured leading spaces, not a red block.

    A string already at or over the width is returned unchanged; truncation is
    a separate decision, made by the caller.
    """
    padding_needed = width - visible_width(text)
    if padding_needed <= 0:
        return text

    if align == 'r':
        return (fill * padding_needed) + text
    if align == 'c':
        left = padding_needed // 2
        right = padding_needed - left
        return (fill * left) + text + (fill * right)
    return text + (fill * padding_needed)


def truncate_to_width(text: str, width: int, suffix: str = '...') -> str:
    """
    Cut to at most `width` visible columns, marking the cut with `suffix`.

    Escape sequences are preserved and never split — cutting through the middle
    of `\\x1b[31m` would leak raw bytes into the terminal. If any sequence was
    active at the cut point, a reset is appended so the colour does not bleed
    into the next cell. This is the failure mode behind tabulate #307.

    Double-width characters are never half-included; the result may come in one
    column under `width` rather than split an ideograph.
    """
    if visible_width(text) <= width:
        return text

    suffix_width = visible_width(suffix)
    if width <= suffix_width:
        # No room for content alongside the marker. Return as much of the
        # marker as fits, rather than something misleading. Cut it by
        # columns, not characters: suffix[:width] overflowed with a wide
        # marker ('省略' at width 1 gave '省', two columns) and split a
        # coloured one, leaking a bare ESC into the terminal.
        if width <= 0:
            return ''
        return truncate_to_width(suffix, width, '')

    budget = width - suffix_width
    used = 0
    pieces = []
    saw_ansi = False

    for kind, cluster, cluster_w in measured_tokens(text):
        if kind == 'ansi':
            pieces.append(cluster)
            saw_ansi = True
            continue
        if used + cluster_w > budget:
            break
        pieces.append(cluster)
        used += cluster_w

    pieces.append(suffix)
    if saw_ansi:
        pieces.append(_RESET)
    return ''.join(pieces)


def wrap_to_width(text: str, width: int) -> List[str]:
    """
    Break into lines of at most `width` visible columns, preferring word breaks.

    Words longer than the line are broken mid-word rather than allowed to
    overflow. Escape sequences travel with the text and are never split; when a
    line ends with a sequence still active, that line is closed with a reset and
    the sequence is reopened on the next, so colour survives the break intact.

    Existing newlines are honoured as hard breaks, and tabs are expanded to
    the next 8-column stop first (see `expand_tabs`): a tab measures nothing,
    so a line holding one used to pass as fitting and then overflow by however
    far the terminal moved the cursor.

    `width` below 1 is treated as 1. A zero or negative width would otherwise
    loop forever on wide characters, which is tabulate #399.
    """
    if width < 1:
        width = 1
    if not text:
        return ['']

    lines = []
    for hard_line in expand_tabs(text).split('\n'):
        lines.extend(_wrap_single_line(hard_line, width))
    return lines


def _wrap_single_line(text: str, width: int) -> List[str]:
    """Wrap one newline-free string. Helper for `wrap_to_width`."""
    if visible_width(text) <= width:
        return [text]

    lines = []
    current = []
    current_width = 0
    # Escape sequences seen so far on this line, so a break can reopen them.
    active_codes = []
    pending_codes = []

    def flush():
        """Close the current line, resetting colour if any is open."""
        nonlocal current, current_width, active_codes
        if active_codes:
            current.append(_RESET)
        lines.append(''.join(current))
        current = list(active_codes)
        current_width = 0

    # Split into words while keeping the escape sequences attached to whichever
    # word they precede, so colour boundaries land where the author put them.
    for word, leading_codes in _split_words(text):
        word_width = visible_width(word)

        # A trailing escape sequence arrives as an empty word carrying only its
        # codes. It must not get a word separator, or the line ends a column
        # wider than it measures and the whole column drifts.
        if word:
            if current_width and current_width + 1 + word_width > width:
                flush()
            elif current_width:
                current.append(' ')
                current_width += 1

        current.extend(leading_codes)
        active_codes.extend(code for code in leading_codes if code != _RESET)
        if _RESET in leading_codes:
            active_codes = []

        if word_width <= width - current_width:
            current.append(word)
            current_width += word_width
            continue

        # The word does not fit on a line of its own; break it by characters.
        # A cluster wider than the line (CJK at width 1) still has to go
        # somewhere: put it alone on the next line. Flushing first when the
        # line is still empty would invent a blank row and, worse, loop
        # forever if the flush condition did not advance the input --
        # tabulate #399.
        # A zero-width cluster (U+200B, U+2060) never forces a break: it
        # stays with the cluster before it. Breaking for it after a wide
        # character that overfills a width-1 line left it alone on a line
        # of width 0, which the end of the loop then dropped.
        for cluster, cluster_w in measured_clusters(word):
            if (cluster_w and current_width
                    and current_width + cluster_w > width):
                flush()
            current.append(cluster)
            current_width += cluster_w

    # A last line of width 0 still counts when it holds text: a lone
    # combining mark or zero-width character after a break ('a \u0301' at
    # width 1) was dropped from the output.
    if current_width or not lines or strip_ansi(''.join(current)):
        if active_codes:
            current.append(_RESET)
        lines.append(''.join(current))

    return lines


def _split_words(text: str) -> List[Tuple[str, List[str]]]:
    """
    Split on whitespace, returning (word, escape sequences preceding it).

    Keeping the sequences separate lets the wrapper reopen them after a line
    break without re-parsing.
    """
    words = []
    pending_codes = []
    current_word = []

    for kind, value in tokenize(text):
        if kind == 'ansi':
            if current_word:
                words.append((''.join(current_word), pending_codes))
                current_word = []
                pending_codes = []
            pending_codes.append(value)
            continue
        for char in value:
            if char.isspace():
                if current_word:
                    words.append((''.join(current_word), pending_codes))
                    current_word = []
                    pending_codes = []
            else:
                current_word.append(char)

    if current_word or pending_codes:
        words.append((''.join(current_word), pending_codes))

    return words
