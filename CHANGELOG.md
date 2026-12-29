# Changelog

All notable changes to this project will be documented in this file. See [standard-version](https://github.com/conventional-changelog/standard-version) for commit guidelines.

## [3.7.30] - 2026-12-29

### Fixed
- **`LogView` and line breaks other than `\n`**: lines appended as read from
  a Windows file kept their `\r`, which sent the terminal cursor back to
  column 0 and erased the text. Every line break now starts a new line.
- **Tabs in `LogView`**: tabs were sent to the terminal as they were, though
  they measured nothing, so tab-separated lines overflowed their width. They
  are now expanded to the next 8-column stop, as in `Text`.
- **Pasted text with lone carriage returns**: many terminals send pasted line
  breaks as `\r`, and `TextInput`, `PasswordInput` and
  `TextArea` dropped them, joining the lines. A lone `\r` is now a line
  break like `\n` and `\r\n`: a space in single-line inputs and a new line
  in `TextArea`.

## [3.7.29] - 2026-12-28

### Fixed
- **Line breaks other than `\n` in `Grid` and `Card` text**: a string
  child (or a `Card` body) was only split at `\n`, so a `\r\n`, a lone
  `\r`, `\v`, `\f` or U+2028/U+2029 stayed inside the line when it fit
  its cell. A `\r` sends the terminal cursor back to column 0, so the rest
  of the line was drawn over the cell's border or the column beside it.
  Every line break `str.splitlines()` honours now starts a new line, as
  `\n` does.
- **`GridCell` titles with U+2028 or U+2029**: these line separators were
  left in the border title (only `\n` and `\r` became spaces), which
  could break the top border line. They now become spaces like the other
  line breaks, in card titles too.

## [3.7.28] - 2026-12-21

### Fixed
- **Emoji skin-tone modifiers counted twice**: a skin-tone modifier
  (U+1F3FB-U+1F3FF) after an emoji modifier base added two columns of its
  own, so `👍🏽` measured 4 instead of 2 and misaligned the row. The modifier
  now belongs to its base and adds nothing; a one-column base such as `☝`
  becomes two columns with it. Wrapping, truncation, `splice_by_width` and
  `slice_columns` no longer separate the modifier from its base, nor the two
  regional indicators of a flag or a keycap (`1️⃣`) from its digit, including
  when an escape sequence sits inside the sequence. The core C extension and
  the C frames follow the same rules.
- **U+FE0F widened non-emoji characters**: the emoji presentation selector
  made any one-column character before it two columns wide, spaces and
  letters included. The padding space a cell puts before a leading stray
  selector therefore grew by one column and the row came out too wide, and
  `slice_columns` returned a slice wider than asked when it replaced a cut
  wide character with spaces and a selector stranded behind an escape
  widened one of them. U+FE0F now only widens characters with the Unicode
  `Emoji` property.

## [3.7.27] - 2026-12-20

### Fixed
- **Horizontal clipping in `overlay()`**: when `top` was placed with a negative
  `x` or extended past `width`, `overlay()` drew off-screen columns at column 0
  and stretched the row past `width`. It now clips `top` horizontally to
  `[0, width)` and leaves rows untouched when no columns intersect the viewport.
- **Width overflow in `BarChart.render()` at narrow widths**: when `width` was
  too small to fit a label, separator space, and a 1-column bar (widths 1–2),
  `BarChart` forced `bar_w = 1` while still prepending the label and space,
  overflowing `width`. It now drops the label and separator so every line stays
  within `width`.

## [3.7.26] - 2026-12-20

### Fixed
- **Stalled keys after an invalid UTF-8 byte in `KeyParser`**: a single invalid
  byte (or a broken multi-byte sequence followed by ASCII) held back up to four
  bytes in the decoder buffer, swallowing the next keypresses until more input
  arrived, and `flush()` left incomplete UTF-8 bytes pending. `KeyParser` now
  uses an incremental UTF-8 decoder that replaces invalid bytes immediately and
  drains trailing incomplete bytes on `flush()`.
- **Extra timeout wait in `Terminal.read_keys` on split sequences**: when an
  escape sequence or bracketed paste arrived across two reads, `read_keys()`
  looped back to wait another full `timeout` after completing the sequence. It
  now drains pending chunks with `ESCAPE_DELAY` and returns as soon as the
  sequence finishes.
- **Out-of-range SGR and urxvt mouse reports**: malformed reports with zero
  coordinates (`0;0`) or negative urxvt button codes produced negative cell
  positions instead of being ignored like X10 reports.

## [3.7.25] - 2026-12-17

### Fixed
- **Wide characters cut out of narrow `Grid` slots**: a bordered cell's
  padding only left one column of content, so a CJK character or emoji
  (two columns, it cannot wrap narrower) in a three-column track was cut
  away (`'👍🏽'` came out as an empty cell). The padding now gives way, one
  column a side at a time, to content that does not fit. A child still
  wider than its track once the padding is gone (`'中'` in a one-column
  track) makes the grid stack in one column, as a card that refuses its
  column does, instead of vanishing from the output.

## [3.7.24] - 2026-12-16

### Fixed
- **Several colours in one half of a spec** (`'black on white black'`,
  `'red #00ff00'`, or what composing two specs gives): the terminal
  draws the last colour of each half, but the contrast check
  (`spec_colors`, `Theme.contrast()`), the HTML/CSS export and the cell
  background read the first one, so black text on a black background
  was reported as 21:1 and exported as black on white. They now read
  the last colour, the one on screen.

## [3.7.23] - 2026-12-16

### Fixed
- **An emoji selector after an escape** (`'⚠\x1b[0m\ufe0f'`): U+FE0F
  still makes the character before it two columns wide, and
  `visible_width` counted it so, but `partition_by_width`,
  `truncate_to_width`, `splice_by_width`, `expand_tabs`, the frame
  slices and the C frame cut gave it no width and worked one column
  short. They now count it the same way, in C and in Python.
- **Backslashes before a pipe in Markdown**: `to_markdown` escaped `|`
  as `\|` but left the backslashes before it alone, and GitHub drops the
  backslash of any `\|`, so a cell holding `x\|y` rendered as `x|y`.
  Backslashes right before a pipe are now doubled, and `from_markdown`
  reads them back.

## [3.7.22] - 2026-12-15

### Fixed
- **Same widths with and without the C extension**: the pure-Python
  fallback asked the interpreter's `unicodedata`, while the extension
  uses tables generated from Unicode 16. On Python 3.8 to 3.13, which
  ship an older Unicode, about 235 characters (the trigrams `☰`, the
  hexagrams `䷀` and others Unicode 16 made wide) measured one column
  without the extension and two with it, so the same table drew a
  different border depending on what was installed. Both backends now
  read the same generated tables.

## [3.7.21] - 2026-12-15

### Fixed
- **16-bit PGM/PPM pictures** (read without Pillow): a maxval above 255
  but below 65535 (10-bit `1023`, 12-bit `4095`, `300`...) kept only the
  high byte of each sample, so the picture came out in 1 to 16 levels
  (with maxval 300 a sample of 255 was black). Each sample is now scaled
  by the whole maxval.
- **A list or tuple as a cell value**: it was taken for an already
  wrapped cell and the table raised `TypeError`. It is now written the
  way `str` writes it, like a dict or a set; the stored value is kept.

## [3.7.20] - 2026-12-14

### Fixed
- **A long title, subtitle or caption no longer turns a table that fits
  into cards**: `render(width)` measured the natural width with the labels
  unbounded, so a title wider than `width` made it give up on the table
  even when every column fit. Labels wrap on their own and no longer
  count toward that width.
- **Border title above cards**: in card mode a title with
  `title_position='border'` (which has no rule to sit in there) was drawn
  above the subtitle; it now falls back to the line right above the
  cards, under the subtitle, as it does above a table.
- **Card, Grid or widget in a cell**: a multiline renderable used as a
  cell value was kept as an object, so its lines were not split and the
  continuation lines started at column 0, breaking the frame. It is now
  drawn like a nested table.

## [3.7.19] - 2026-12-10

### Changed
- **Package metadata**: all four packages now link the documentation wiki,
  Discussions, the changelog and the issue tracker on PyPI, and carry
  keywords and classifiers (Python 3.8 – 3.14, typed, user interfaces) so
  they are easier to find. No code changes.
- **README**: links bar (documentation, Discussions, changelog, comparison,
  contributing), wheel and total-download badges, current test count, and
  the comparison now lists rich's HTML/SVG console capture.

## [3.7.18] - 2026-12-10

### Fixed
- **HTML and Excel exports dropped an int colour**: `color=93` on a merge
  (or a row/column colour) drew colour 93 in the terminal but left the
  exported cell plain; an int now reads like `'93'`.
- **`reverse` was ignored in HTML and Excel**: `'reverse red on white'`
  shows white text on red in the terminal but exported as red on white.
  The exports now swap the halves the same way.
- **Tabs or newlines in a colour spec**: `'red\ton\twhite'` raised
  `unknown colour: 'on'` and the TUI contrast check misread it; any run of
  whitespace now separates words, as spaces do.

## [3.7.17] - 2026-12-09

### Fixed
- **A `(size, 0, max)` track bound stacked the grid**: a minimum of `0`
  told the solver a column could shrink to nothing, but every column is
  drawn at least one character wide, so the grid decided the layout did not
  fit and stacked every child in one column (or, with other columns
  fixed, gave a column zero width). A minimum below 1 now counts as 1, so
  `('1fr', 0, 35)` lays out exactly like `('1fr', 1, 35)`.

## [3.7.16] - 2026-12-08

### Fixed
- **Decomposed Korean measured too wide**: the conjoining Hangul vowels and
  final consonants (U+1160–U+11FF, U+D7B0–U+D7FF) counted one column each,
  although a terminal stacks them onto the leading consonant to draw one
  two-column syllable. Korean in NFD form (as macOS stores file names) came
  out a column wider per jamo and pushed the borders after it. They are now
  zero width, in the Python fallback and the C tables alike.
- **`to_latex()` with a row starting with `[` or `*`**: each row follows
  the previous line's `\\`, which looks past the line break for a `*` or a
  `[length]` argument, so a first cell such as `[1] ref` stopped LaTeX with
  "Missing number" and a leading `*` vanished. That character is now
  wrapped in braces.

## [3.7.15] - 2026-12-08

### Fixed
- **`render(width=1)` with a wide character in the title, subtitle or
  caption raised `RecursionError`**: a label wider than the width is wrapped,
  but a character wider than the whole width (an emoji or a CJK character at
  width 1) cannot wrap any narrower, so it was wrapped again and again. That
  line is now cut to the width like any other truncated text, and a table
  shown as cards goes on to its usual "too narrow" message.

## [3.7.14] - 2026-12-07

### Fixed
- **A focused `Image` drew one line more than its height**: the
  `▶ Enter: abrir` line of a focusable image was added under a picture that
  already filled the rows it got, so the box below lost a line (or a kitty /
  sixel picture overlapped it). The focus line and the caption now take rows
  of their own out of the height.
- **The caption under a link or warning ignored the width**: when an image
  falls back to its link or warning (no room, no picture), the
  `caption=True` line was added uncut and could be wider than the slot. It
  is now cut and aligned like the caption under a picture.

## [3.7.13] - 2026-12-06

### Fixed
- **HTML and Excel exports lost the background when an attribute came
  before it**: `'white on bold blue'` draws a blue background in the
  terminal, but `spec_to_css` / `background_hex` took `bold` for the
  background colour and dropped the fill; `bold` after the background
  (`'black on cyan bold'`) also lost its weight. Attributes are now read on
  either side of the background, as `parse_spec` reads them.
- **The 16 base colours given as palette indexes had no export colour**:
  `'color:1'`, `'9'` or `'on colour:4'` are drawn by the terminal but came
  out with no CSS or Excel colour. They now take the matching named colour.
- **`Theme.contrast()` measured `reverse` against the wrong default**: for a
  spec with only one half (`'reverse red'`) the default colour was filled in
  after swapping, so the text was measured as the theme foreground instead
  of the background it really is. Defaults are now filled in first, and
  `spec_colors` also reads attributes after the background
  (`'black on cyan reverse'`).

## [3.7.12] - 2026-12-05

### Fixed
- **A padded `Grid` raised `ValueError` for a card that fit the width**:
  with `padding=` (on the grid or a `GridCell`) the padding was taken out
  of the slot first, so a single-column grid whose card needed more than
  the columns left raised "too narrow for this card" even though the card
  fit the grid without padding. Once the grid has stacked to one column,
  the padding now gives way, one column a side at a time, until the child
  fits; a child wider than the grid itself still raises.

## [3.7.11] - 2026-12-05

### Fixed
- **`splice_by_width` dropped the escapes of the replaced range**: a colour
  opening on the first replaced column was lost, so the rest of the cell
  came out plain, and a reset closing on the last one was lost, so the
  colour bled into everything printed after. The replacement now keeps the
  colour in force where the range starts, and the escapes found in the
  range are put back after it (those cancelled by a reset are left out).
- **`to_rst` wrote grid tables docutils rejected as malformed** when a cell
  held a tab, a zero-width character (U+200B, soft hyphen) or a ZWJ emoji
  sequence: the borders were placed by terminal width, while docutils
  counts every non-combining character. Columns are now measured the way
  docutils measures them, and tabs are expanded.

## [3.7.10] - 2026-11-25

### Fixed
- **`truncate_to_width` with a marker wider than the width** (and the C
  `truncate`): the marker was cut by characters, so `'省略'` at width 1
  came out two columns wide and a coloured marker was split, leaking a
  bare ESC. It is now cut by columns, escapes kept whole and closed.
- **`wrap_to_width` (and `overflow='wrap'` cells) dropped zero-width
  text**: a lone combining mark or zero-width character (U+200B, U+2060)
  left on its own after a break, or following a wide character on a
  width-1 line, vanished from the output.

## [3.7.9] - 2026-11-25

### Fixed
- **Pure-Python picture primitives refuse what the C ones refuse**
  (`FLEXABLELIB_IMAGES=python` or no `flexablelib-speedups`):
  `sixel_encode` with fewer indices than `width * height` raised
  `IndexError` or quietly drew a short picture, and with a zero size drew
  an empty one; `cells` with a negative width or height returned empty
  rows. Both now raise `ValueError` as in C.

### Tests
- Core-only CI job: widget regression tests skip when
  `flexablelib_components` is not installed.

## [3.7.8] - 2026-11-24

### Fixed
- **A wide character under the `TextInput` cursor** (`中`, `👍`) at the
  right edge of the field is scrolled into view whole; before, only its
  first column was made room for, so the character and the cursor were
  both left out (also `Autocomplete`, `FilterBar`, `ScanInput`).
- **`Tabs([])`**: Left/Right are ignored instead of raising
  `ZeroDivisionError`.
- **`DataTable` / `EditableTable` without columns**: Right no longer moves
  the column offset to -1, which made the next draw raise `IndexError`.

## [3.7.7] - 2026-11-24

### Fixed
- **Grid cell titles with nothing visible** (only zero-width or combining
  marks, e.g. `GridCell(x, title='\u200d')`) made a bordered
  `Grid.render()` loop forever; such a title is now left out.
- **Line breaks and tabs in grid cell titles** became spaces, as in `Card`
  titles; they used to vanish from the border (`'a\nb'` read `ab`).
- **`GridView(title=)`** is one line cut to the width with `…`: a long
  title overflowed the width and a newline added a line `draw()` did not
  count; with `height=1` the title is left out so the view keeps its height.

## [3.7.6] - 2026-11-23

### Fixed
- **Big pictures with kitty placeholders** (Ghostty, kitty 0.28+, tmux):
  a picture taller or wider than 297 cells raised `IndexError` (there are
  297 row/column marks); it is now drawn as big as fits within them,
  proportions kept. Direct kitty, iTerm2 and sixel keep the full size.
- **Half blocks without colour**: a dark pixel next to a transparent one
  was drawn as a lit block (`▀`/`▄`); a transparent half is now unlit like
  a dark one, in Python and C.
- **The name of a URL picture** (link text, caption, warnings, screen
  readers) is the file name: a query (a signed URL's token) or fragment no
  longer shows, and `%20` and the like are decoded
  (`https://x/silla%20roja.png?token=…` is `silla roja.png`).
- **`Image(background=)`** takes colour names and specs (`'white'`,
  `'color:15'`, `'grey50'`, `'on white'`) besides `'#fff'` and `(r, g, b)`;
  a name raised `ValueError` while drawing. An unknown colour is refused
  when the `Image` is created.
- **Upper-case URL schemes**: `HTTPS://…` and `FILE://…` were read as file
  names ("no existe el archivo").
- **Unknown image data with Pillow installed** says `formato de imagen
  desconocido` (as without Pillow) instead of Pillow's `cannot identify
  image file <_io.BytesIO object at 0x…>`; a damaged JPEG/WebP/TIFF that
  Pillow cannot identify says e.g. `JPEG dañado`.

## [3.7.5] - 2026-11-19

### Changed
- **Hex colours follow `FORCE_COLOR`**, as the docs promised:
  `FORCE_COLOR=2` draws `#rrggbb` and `greyNN` with the nearest of the
  256 xterm colours and `FORCE_COLOR=1` with the nearest of the 16 ANSI
  colours (256-colour indexes too); `3` or no `FORCE_COLOR` keeps true
  colour. Tables and components alike (the components' colour cache is
  kept per depth). `flexablelib.colors.color_depth()` tells which applies.
  If you set `FORCE_COLOR=1` only to force colour on and want true colour,
  use `FORCE_COLOR=3`.
- **An empty `NO_COLOR` no longer turns colour off**, following the
  current no-color.org wording ("present and not an empty string"), in
  `supports_color` and the TUI's `color_level`.
- **Default theme contrast**: `info` (`blue`, 2.2:1) is now `#5f87ff`
  (6.4:1) and `error` (`red`, 3.6:1) is `bright_red` (5.3:1) on black, so
  every message kind reaches WCAG AA 4.5:1; notifications use the same
  colours. A `danger` button picks black or white text, whichever reads
  better on the theme's error colour (white on `#ff6060` in the
  high-contrast theme was 2.3:1, black is 7.1:1).

## [3.7.4] - 2026-11-18

### Fixed
- **Bare titles**: a plain string where a `(title, content)` or
  `(label, value)` pair is expected is one title with nothing under it.
  `Tabs(['Datos', 'Extra'])` drew tabs `D` and `E` with `a` and `x` as
  their content; the same in `Accordion`, `Wizard` (also given a mapping,
  whose keys were split the same way), `DetailView` and `AttachmentList`.
  A one-item tuple works too, and an empty value no longer reads (or
  measures) as `None`.
- **Scrolling after a resize**: `TextInput`, `TextArea`, `DataTable`,
  `Tree` and `CatalogGrid` fill the room they get back when the terminal
  grows instead of keeping the offset the smaller layout needed (a field
  that showed `.mx` of `ana@x.mx` while narrow kept showing only that
  when wide again; a table kept its last three rows at the top of an
  empty screen).
- **Numbers from text** (`from_csv`, `from_html`, `from_markdown`,
  `parse_str_numbers`): only ASCII digits make a number -- `'1٣'` and
  `'1１'` became `13` and `11` while `'٣'` alone stayed text -- and a
  float past what a float holds (`'1e400'`) stays text instead of
  becoming `inf`.
- The Python PNG `unfilter` refuses negative sizes and `bpp` 0 like the C
  one; `read_json` reads UTF-8 whatever the locale;
  `box_topology.visible_cells` puts the character after a wide one at the
  right column.

### Tests
- Regression tests for the above and for the `box_topology` checks the
  merge tests rely on.

## [3.7.3] - 2026-11-18

### Fixed
- **Bare labels**: a plain string where a `(label, action)` pair is
  expected is one whole label. `Modal(buttons=['Sí', 'No'])` made buttons
  labelled `S` and `N` whose "actions" were `'í'` and `'o'` (TypeError on
  press); the same in `Toolbar(['Guardar'])` and
  `CommandPalette(['Abrir'])`. A bare string in `Timeline` is the event's
  title (it was split into `when` and `title` letters). In a dialog a bare
  label is a button that just closes it.
- **Mouse capture and dialogs**: closing a dialog releases the mouse from
  any component inside it, so a drag that began on a `SignatureInput`
  (or slider) in the dialog stops reaching it once the dialog is gone.
- **Grid keeps to its width**: children that refuse their column (a
  `Card` narrower than its frame) make the grid stack in one column, as
  when the column minimums don't fit, instead of raising `ValueError`; a
  bordered cell's padding gives way in one- or two-column tracks instead
  of pushing the row past the frame; an int `columns` never asks for more
  columns than fit one character wide with their gaps or borders; and a
  coloured `GridCell(title=...)` on a bordered grid no longer raises
  `IndexError` (its escape sequence was laid out one cell per character).

### Tests
- Regression tests for the above, plus focus cycling with nothing
  focused, key releases and terminal focus reports, screen-reader text
  with notifications and a plain footer, and the too-small screen in
  ASCII mode.

## [3.7.2] - 2026-11-17

### Fixed
- **Damaged or hostile images** read by the built-in decoders (PNG, GIF,
  BMP, PNM -- used without Pillow, or when Pillow gives up on one of
  those formats): a bad pixel token, a cut header, a palette or block that
  points past the data, an unknown bit depth or interlace method now
  raise `ImageError` (they could raise `ValueError`, `IndexError` or
  `struct.error`). A header that asks for more than `MAX_PIXELS` pixels
  (Pillow's limit), or for more pixel data than the file holds, is
  refused before any memory is set aside -- a few bytes could ask for
  gigabytes and end the process. The C `unfilter` raises `ImageError`
  like the Python one, also for a row of zero bytes, and the Python
  `quantize` refuses an empty or short image like the C one.
- **ASCII mode** (`FLEXABLELIB_ASCII=1`): the erase-key, info, plus,
  stopwatch, pause, stop, record, refresh and diagonal-arrow symbols used
  in help lines and status texts get one-column ASCII stand-ins
  (`SignatureInput` showed `⌫`, `Stopwatch` its clock).
- **Table titles, subtitles and captions** longer than the width the
  table has to fit into (`max_width` or the terminal) wrap at spaces
  instead of running past it, never narrower than the table itself; in
  card mode they keep to the width the cards are rendered at.
- **`too_narrow_message`** is also shown when the drawn table is still
  wider than the space (a float column keeps the digits in front of its
  point), with `{needed}` the width it took; the overflowing table was
  returned before.

### Tests
- The suite starts every test with `NO_COLOR` and `FORCE_COLOR` unset, so
  it gives the same result whatever the shell exports and no test leaks
  colour into the next.

## [3.7.1] - 2026-11-16

### Fixed
- **`Form` at narrow widths**: with `columns` (or a tuple row) wider than
  the form, drawing raised `ValueError: width must be >= 1`; fields that
  do not get a cell each now stack below, and `grid_columns(width)` never
  gives more columns than get one cell.
- **`CatalogGrid`** with `card_height` under 3 (0 divided by zero when a
  height was given) or `min_width` under 1 (-1 divided by zero): a card
  keeps its border and a line inside.
- **`SignatureInput`**: erasing (`x` / Delete) with the pen down and then
  moving joined what was left of the drawing to the pen with a line nobody
  drew; erasing now lifts the pen. `value` is a copy, so what a `Form`
  collected (or `on_change` got) no longer changes as the user keeps
  drawing.
- **`Stopwatch`** numbers its laps by lap also when `max_laps` dropped the
  first ones (laps 8-10 were shown as 1-3).
- **`Menu` / `Sidebar`**: a `max_visible` larger than the height they are
  drawn in hid the current item (the window was cut at the bottom); a
  sidebar too short for its title and an item keeps the item.
- **`VStack`**: when the child holding the focus is taller than the view,
  the focused component inside it is scrolled into view, not the child's
  first rows; a `height` larger than the slot keeps to the slot (it was
  cut off, losing the focus); a growing child left without rows keeps one
  instead of vanishing while Tab could still land on it.
- **`DataTable`** with a `page_size` taller than its slot scrolls inside
  the page, so the cursor row stays in view (it could be cut off).
- **`StatusLine`** stays on one line: line breaks and tabs in its parts
  become spaces (a newline drew a second line). A long left text now gives
  way (`…`) so the right one stays in view.
- **Image downloads with headers**: an invalid header value (a token with a
  line break) was quoted in the error text shown on screen; now the error
  says `cabecera no válida`, never the value, and the original exception
  is not chained. Spaces and a trailing newline around header values (a
  token read from a file) are trimmed.

## [3.7.0] - 2026-11-13

### Added
- **`ScrollView` follows the focus** (`follow_focus=True`, the default):
  when a component inside it takes the focus, its rows are scrolled into
  view; scrolling by hand afterwards is left alone. `focus_rows(width)`
  gives the rows of the focused component.
- **`Menu` and `Sidebar` keep to their height**: with more items than fit,
  a window around the current item with `▲ n más` / `▼ n más` lines (click
  them to page); PgUp/PgDn move a page and the wheel scrolls. The sidebar
  title stays on top.
- **Responsive `Form` grid**: `min_column_width` drops to fewer columns when
  they would be narrower; `FormCell(field, span=, min_width=)` and
  `Form.set_layout()` give a field several columns, more when it would be
  narrower than its minimum; `grid_columns(width)`.
- **`DataTable(fill=True)`** takes its whole slot with the status line at
  the bottom; `visible_rows` is how many rows the last frame showed.
- **`GridView`**: a `flexablelib.Grid` as a component with an accessible
  name (`title` / `a11y_label`) and role, and `audit()` for itself and
  every component inside.
- **`StatusLine`**: a one-line status bar with role `status`, a symbol per
  kind besides the colour, and screen-reader announcements on change.

### Changed
- **`VStack` without `weights`** gives weight 1 to children that fill their
  slot (`expand`: `DataTable(fill=True)`, `ScrollView`, `Sidebar`, `Tabs`),
  so they share the rows left over; before, every child kept its own
  height.
- `Menu` with `max_visible` (or a height) now shows the `▲` / `▼` lines.

## [3.6.0] - 2026-11-13

### Added
- **`SignatureInput`**: a signature pad drawn with the mouse (press and
  drag) or the keyboard (arrows move the pen, Space puts it down and lifts
  it, `x` erases, Backspace undoes, `c` clears). `value` is the list of
  strokes; `to_text()`, `to_bitmap(scale)` and `to_png(scale)` export it.
- **`Stopwatch`**: a stopwatch input for forms -- start / stop (Space or
  Enter), laps (`l`), reset (`r`); `value` is the elapsed
  `datetime.timedelta`, `laps` the split times, `on_lap(split)`.
- **`VStack`**: children one below the other sharing the stack's height by
  `weights`, within `min_heights` / `max_heights`; when they do not fit it
  scrolls and follows the focus (the child holding the focused component
  comes into view; Tab reaches the ones out of view). Wheel and PgUp/PgDn
  scroll it, with an optional scroll bar.
- **`CatalogGrid` pictures**: items take an `image` (path, URL, bytes or
  bitmap) and `image_alt`; `image_height`, `image_method` and
  `image_headers` control them. Enter or a click on the current card sets
  `selected` / `value`.
- **Image downloads with headers**: `Image(headers=)`,
  `ImageViewer(headers=)`, `CatalogGrid(image_headers=)` and
  `_images.load(url, headers=)` send e.g. an `Authorization` bearer token.
  `Authorization`, `Proxy-Authorization` and `Cookie` are not sent on to
  redirects, and no header value appears in errors.
- **`ValidationSummary` from a list**: messages, `(field, message)` pairs,
  dicts with `field` / `message` or exceptions, besides the
  `{field: message}` dict. With `fields` (a `Form` or inputs) or
  `on_select` it takes the focus and Enter moves the focus to the field.
  `entries` and `messages` list them.
- **`EditableTable(name=)`** and its `value` (a copy of the rows), so a
  `Form` collects it.

### Changed
- **`Form.values()` and `Form.fields()` reach nested fields**: inputs inside
  containers (`Stack`, `VStack`, `Tabs` -- hidden tabs too --, `Wizard`
  steps, `Accordion` sections, grids, cards) and named `EditableTable`s,
  not only the top-level ones. Validation and "Enter moves to the next
  field" reach them too.
- **`ScanInput` keeps the code it read** (`keep_value=True`, the new
  default): `value` and a `Form` still have it after the read, the next
  read replaces it as soon as it starts typing, and Enter on the shown code
  does not read it twice. `keep_value=False` restores the old behaviour of
  clearing the field after every read. `last_code` is the latest code.
- **Focus without colour**: a focused empty `DataTable`, an `Image` drawn as
  text (alt text, `[alt]`, the warning) and the `ImageViewer` info line now
  show a `▸` marker (`>` without colour or in ASCII mode) and reverse
  video, not only a colour. A focused `CatalogGrid` card always has the
  `▸` marker besides its heavy border.
- Image download errors give the HTTP status or the reason
  (`no se pudo descargar (HTTP 401)`) instead of the exception text.

## [3.5.5] - 2026-11-13

### Fixed
- **Line breaks in Markdown, reStructuredText, AsciiDoc and LaTeX exports**:
  every break `compose()` and the readers honour (`\r\n`, a lone `\r`,
  `\u2028`, `\u2029`, vertical tab, form feed, `\x85`, `\x1c`-`\x1e`) now
  becomes a space, as `\n` already did. A cell with a Windows line ending
  split its Markdown row in two, so `from_markdown()` read back extra rows
  and shifted every column after it; the RST grid came out ragged.
- **Fitting a float column to `max_width`** no longer pads its shorter
  numbers with zeros: `-0.5` printed as `-0.50000000` when another number
  in the column set the decimal budget.
- **A number written with an exponent** (`6.01e+16`) counts whole towards
  how narrow its column can go. Only its integer digits were counted, so
  the reduction was booked against a column that could not give it back
  and the other columns kept their decimals while the table stayed too
  wide.

## [3.5.4] - 2026-11-13

### Fixed
- **Kitty keyboard reports with out-of-range code points** (`CSI 97;1;99999999u`,
  a shifted key above U+10FFFF) no longer raise `ValueError` from
  `KeyParser.feed()`: the invalid text or shifted code is ignored and the
  key is reported as usual.
- **Escape followed by a bracketed paste** in the same read: the paste text
  no longer starts with `\x1b[200~`.
- **Input split across reads** parses like the whole input: `ESC ESC` waits
  for the next byte, so `ESC ESC [A` read in pieces is still `alt+up`
  (a lone double Escape still gives two `escape` keys after the pause).
- **`MoneyInput` clicks** put the cursor under the clicked character (the
  currency symbol was counted as text, so the cursor landed one place to
  the right); clicking an empty field and then pressing `ctrl+left` no
  longer raises `IndexError`.
- **`TextInput`** (and every input built on it) keeps a `cursor_pos` set
  out of range from outside within the text instead of raising on word
  moves.
- **`CoordinatesInput`** renders at widths 1 and 2 (latitude above
  longitude) instead of raising `ValueError`.
- **An empty `Table` with `show_index=True`** renders like without the index
  instead of raising `TypeError`.

### Changed
- `Key` and `MouseEvent` keep all their fields through `copy`, `deepcopy`
  and `pickle` (a `MouseEvent` could not be copied at all).

## [3.5.3] - 2026-11-12

### Fixed
- **Index labels with a `row_filter` (or `sort_by`) and hidden empty rows**
  (`show_empty_rows=False`): the visible rows are numbered 0, 1, 2 as
  without a filter, instead of 0, 2, 4 (the hidden empty rows used to take
  a number). `to_records`, `to_csv`, `paginate` and `stream` agree.
- **`stream()` index column** is as wide as in `compose()` when rows are
  hidden by `row_filter` or `show_empty_rows=False`: it was sized for every
  row, so the streamed table came out one column wider.
- **Contrast checks** (`parse_color`, `contrast_ratio`, `Theme.contrast()`)
  understand every colour the core draws: `colour:N`, hex without `#`
  (`ff8800`), and `greyNN` as the xterm grey really shown. A theme using
  `colour:N` reported no ratio, or 1:1 for `black on colour:226`.
- **Colour tokens with non-ASCII digits** (`'²'`, `'٣'`) raise
  `ColourError` like any unknown colour, instead of a bare `ValueError` or
  being read as a palette index.

### Changed
- Hiding empty rows no longer re-scans every row once per row while
  numbering the index (quadratic in the row count).

## [3.5.2] - 2026-11-12

### Fixed
- **Dialogs shown with `app.push()`** (`Modal`, `ConfirmDialog`,
  `PromptDialog`, `Popover`) now close with Escape, their buttons and
  `close()`, as when shown with `open(app)`. `close()` looks at the app's
  layers instead of a flag only `open()` set.
- **A `Form` inside a modal** closes with Escape from any field, with or
  without `on_cancel`. When the form's `on_cancel` (or any code) calls
  `app.pop()`, the dialog's `is_open` goes back to False and `on_close` runs
  once.
- **`Text` with `\r\n` or `\r` line endings** (for example the output of
  `Table.to_csv()`): every line ending counts as a new line, so no `\r`
  reaches the terminal and frames, grids and cards keep their borders.

## [3.5.1] - 2026-11-12

### Added
- **Linux aarch64 (arm64) wheels** for `flexablelib` and
  `flexablelib-speedups`, glibc (manylinux) and musl (musllinux/Alpine),
  CPython 3.8–3.14, built and tested on native arm64 runners.
- **macOS Intel (x86_64) wheels** for both projects, CPython 3.8–3.14.
- Every wheel is checked on its own architecture by `tools/wheel_check.py`:
  the C extension loads and matches the pure Python code (text measurement,
  frame primitives, picture resize/quantize/sixel/blocks) on random input.

### Changed
- 49 binary wheels per extension project (was 28): manylinux and musllinux
  for x86_64 and aarch64, Windows x64, macOS arm64 and x86_64.

## [3.5.0] - 2026-11-12

### Added
- **Pictures in the terminal** (`flexablelib-components`, see
  `docs/IMAGES.md`): `Image` and `ImageViewer`, and `FilePreview` draws
  image files (and the first page of PDFs and SVGs when `pdftoppm`,
  PyMuPDF, `rsvg-convert` or cairosvg is available). Automatic fallback
  chain: **kitty graphics protocol** (Unicode placeholders on kitty 0.28+,
  Ghostty and through tmux passthrough), **iTerm2 inline images**,
  **sixel**, Unicode blocks (half blocks, quadrants, sextants, braille in
  truecolor / 256 / 16 colours or mono), ASCII, then an **OSC 8 link** that
  opens the picture in the browser (`BROWSER`, `xdg-open`, `gio`, `open`,
  `start`, `wslview`), and with no browser and no display a **warning**
  (`⚠` / `!`) with the file name and the reason -- nothing is opened.
  `fit` (`contain`, `cover`, `fill`, `none`), proportions from the cell
  size in pixels, `alt`, `caption`, `background`, `animate`, `focusable`
  (Enter / `o` / click open it).
- **Graphics detection** (`flexablelib_tui.graphics`, `detect_graphics`,
  `GraphicsInfo`): environment first (kitty, Ghostty, WezTerm, iTerm2, VS
  Code, Konsole, mintty, Warp, rio, foot, mlterm, contour, Windows
  Terminal, Terminal.app, tmux client features and passthrough, GNU
  screen), then one short query of the terminal (kitty APC query,
  `CSI 16 t` / `CSI 14 t` cell and window pixels, `TIOCGWINSZ`,
  XTSMGRAPHICS, XTVERSION, DA1), cached; `App` asks through its terminal
  and replays keys typed meanwhile. `FLEXABLELIB_IMAGE=kitty|iterm|sixel|
  blocks|half|quadrant|sextant|braille|ascii|link|none` forces a method,
  `FLEXABLELIB_NO_BROWSER=1` says there is no browser.
- **Image decoding without dependencies** (`flexablelib._images`): PNG
  (every colour type and depth, transparency, Adam7), GIF (frames,
  disposal, interlace), BMP (1–32 bit, bit fields), PPM/PGM/PBM; Pillow
  (`flexablelib[images]`) adds JPEG, WebP, TIFF and the rest. URLs with a
  timeout and a size cap.
- **C acceleration** in `flexablelib-speedups` for resizing (area
  average), median-cut quantization, the sixel encoder, PNG unfiltering
  and the block/braille conversion, byte-identical to the Python fallback
  (29–87× faster; `tools/bench_images.py`). `FLEXABLELIB_IMAGES=python`
  forces Python.
- Extras `images` (Pillow) -- included in `all` -- and `svg` (cairosvg).

### Changed
- Frames carry pictures as an invisible zero-width mark that becomes the
  picture sequence when the frame is written (`str()`, `print`, `Live`,
  `App`): widths, layouts and the frame diff are unchanged. `Live` redraws a
  picture when a line it covers changes and deletes kitty pictures that
  left the screen.
- `Card` and `Grid` without colour keep the invisible component and picture
  marks (clicks and pictures inside layouts work with `NO_COLOR`).
- `App` reaches components inside a `Card` body (focus, keys, clicks).
- The accessibility audit reports `no alt text` for images.

## [3.4.0] - 2026-11-12

### Added
- **Keyboard input, complete** (`flexablelib-tui`, see `docs/INPUT.md`):
  one key name whatever the terminal sends -- xterm/VT100/VT220 (CSI, SS3,
  8-bit CSI), rxvt/urxvt, the Linux console, Alt as an ESC prefix, F1–F24
  (F35 with kitty) with any modifier, Ctrl/Alt/Shift/Meta/Super/Hyper in a
  fixed order (`ctrl+alt+shift+f12`), the **kitty keyboard protocol**
  (Ctrl+I vs Tab, Ctrl+Enter, keypad, press/repeat/release), xterm
  **modifyOtherKeys**, bracketed paste (even split across reads), terminal
  focus in/out and terminal answers (DA, DECRQM, XTVERSION, kitty flags).
  `Key` carries `char`, `event`, `mouse`, `data` and `raw`;
  `normalize_key`, `key_label`.
- **Windows Console API input** (`wincon`): `ReadConsoleInputW` records
  with virtual-key codes and modifiers (AltGr, F13–F24, surrogate pairs,
  mouse, wheel, resize, focus), virtual-terminal input and the `msvcrt`
  fallback (`Terminal(windows='records' | 'vt' | 'msvcrt')`). CI injects
  records into a real console on `windows-latest`.
- **Capability detection** (`detect_capabilities`, `capabilities.probe`):
  colour level, Unicode, size and terminal from the environment, then a
  probe of the terminal itself; `Terminal(keyboard='auto')` turns on the
  kitty protocol or modifyOtherKeys when available and restores everything
  on exit.
- **Key map** (`KeyMap`): remap keys, name actions (`focus_next`, `quit`,
  `help`, `read_screen` ...), `describe`, `conflicts`, save/load JSON;
  `App(keymap=...)`.
- **Mouse in every component**: `App(mouse=True)` (or `'hover'`) knows
  which component drew each cell and focuses and passes clicks to it --
  buttons, checkboxes, switches, radios, tabs, menus, sidebar, pagination,
  sort controls, calendars and date pickers, selects, autocomplete, file
  entries, trees, accordions, carousels, links, alerts, `DataTable` rows,
  checkbox column and headers, catalog cards. The wheel scrolls what is
  under the pointer; drags move `Split` dividers and scroll bars, with
  capture until release. `Component.on_mouse(event)` in local coordinates;
  `_Themed.hot()` registers clickable spots.
- **Accessibility** (`flexablelib_tui.accessibility`, see
  `docs/ACCESSIBILITY.md`): settings from the environment
  (`FLEXABLELIB_SCREEN_READER`, `_REDUCED_MOTION`, `_ASCII`,
  `_FOCUS_MARKER`, `_THEME`, `_LANG`, `_A11Y`) or `App(...)` arguments;
  **screen-reader mode** (linear text with role, label, value, state and
  description; announcements of focus, changes, dialogs and notifications
  to stdout, stderr, a file or a callback; Ctrl+R reads the screen);
  roles, accessible names, values and states for every component;
  focus visible without colour (text markers); **themes** `high-contrast`,
  `high-contrast-light`, `deuteranopia`, `protanopia`, `tritanopia`,
  `monochrome` with WCAG contrast (`Theme.contrast()`, `contrast_ratio`)
  and colour-blindness simulation (`simulate_cvd`, `delta_e`);
  `App(theme=...)`; static spinners and skeletons with reduced motion;
  status with symbol and word (`status_symbol`), chart markers per series;
  ASCII fallback for frames; `App(min_size=...)`; F1 help screen built from
  the bindings; `tab_index`; `audit()` checks role, label and visible focus.
- **Folios** (see `docs/FOLIOS.md`): `Table.id_columns` (`'auto'`, a list,
  or `None` as before) and `Table.id_names` print identifiers -- folios,
  IDs, codes, SKUs, postal codes, years -- without thousands separators
  while quantities and money keep them; `flexablelib.is_id_column` and
  `ID_COLUMN_NAMES`; `to_excel` follows. `DataTable` column `type`
  `'id'` / `'number'` / `'money'`, `id_columns`, `id_names`.
- C: `ascii_fold` (8× faster) and `extract_marks` (click zones, 2× faster)
  in `flexablelib-speedups`, with Python fallbacks and parity tests.
- `examples/keys.py`: live key and mouse detector. `examples/admin.py`
  takes `--theme`, `--screen-reader`, `--ascii`, `--reduced-motion`,
  `--focus-marker` and `click:X:Y` keys.

### Changed
- `DataTable` no longer puts thousands separators in identifier columns
  by name (`id_columns=False` restores 3.3).
- The default selection style is bold as well as coloured; without colour,
  focus and selection use text markers (`[>Guardar<]`, `>` before the
  current item).
- On `TERM=dumb` the app prints linear text and switches no terminal
  modes (no paste, focus or mouse escape sequences).
- `FORCE_COLOR=0` turns colour off. Colour specs accept attributes after
  the background (`black on cyan underline`).

## [3.3.1] - 2026-11-12

### Fixed
- Tabs no longer push tables and cards past their width. A tab measures
  nothing, so a cell holding one was sized and wrapped as narrower than the
  spaces it became: the table came out wider than ``max_width`` (or
  ``render(width)``), and in card mode the raw tab displaced the frame.
  Cells are expanded before they are measured, headers are trimmed on their
  expanded width with ``overflow='truncate'``, and ``wrap_to_width`` expands
  tabs itself, so cards, grids, widgets and components get it too.
- A newline in a card title, or in a title set into a border
  (``title_position='border'``), split the frame in two; the title now
  goes on one line. Multi-line table titles and captions are aligned line
  by line instead of only the first line.
- ``max_width`` now counts the ``panel`` (two columns) and ``shadow``
  (one): squeezing, ``expand_to_window`` and ``too_narrow_message`` sized
  the columns for the full width and then drew the panel outside it.
- ``from_csv`` and ``from_markdown`` drop a leading UTF-8 byte-order mark
  (Excel's "CSV UTF-8"): it was kept as the first character of the first
  header, and a Markdown table gained an extra empty column.
- A brace format template (``custom_format={'price': '{:,.2f}'}``,
  ``float_format='$ {:,.2f}'``) no longer aborts the whole render on a text
  cell in the column; the cell prints as it is, as it already did with a
  plain spec. A template that needs more than one value raises a
  ``ValueError`` that says so.

### Added
- ``flexablelib.text_width.expand_tabs(text, tabsize=8)``: tab expansion
  that counts terminal columns (wide characters two, escape sequences
  none).

## [3.3.0] - 2026-11-12

### Added
- Optional packages, released together with the core and installed as
  extras (`pip install flexablelib` alone is unchanged and still has no
  dependencies):
  - `flexablelib[tui]` → `flexablelib-tui`: `App` with keyboard input on
    Linux, macOS and Windows (termios / console API, bracketed paste, mouse
    wheel and clicks), focus over what was drawn in the last frame,
    Tab/Shift-Tab, key bindings, modal and floating layers (`push`/`pop`),
    notifications (`notify`), ticks (`interval`), resize handling and a
    headless mode (`run(keys=..., size=...)`) for tests; `ScrollView`; the
    3.2.0 widgets, `Screen` and `Live` moved here (still importable from
    `flexablelib`).
  - `flexablelib[components]` → `flexablelib-components`: 83 terminal
    components -- inputs (text, password, number, arithmetic expression,
    money, masks, text area, JSON, barcode scanner, checkbox, switch, radio,
    checkbox group, select, autocomplete, colour, icon, coordinates, file),
    dates (calendar, date, time, date-time, week, month, year, weekday,
    range with presets, timer), display (badge, tag, status, alert, OSC 8
    link, breadcrumbs, empty and error states, spinner, skeleton, code with
    highlighting, Markdown, HTML, detail view, timeline, stepper, comments,
    attachments, stat, braille line chart), navigation (tabs, menus, context
    menu, pagination, sidebar, top bar, toolbar, wizard, accordion,
    carousel, tree, command palette, split, stack, app shell, sort control),
    data (interactive table with sort/filter/selection/paging, filter bar
    with a query language, editable table, catalog grid, form with
    validation, validation summary, login form, file preview) and dialogs
    (modal, confirm, prompt, loading overlay, popover, help line). See
    docs/COMPONENTS.md.
  - `flexablelib[speed]` → `flexablelib-speedups`: C code for interface
    frames (cut/pad lines, column slices, shared-border junctions, frame
    diffs). Up to 17× faster frames than pure Python; identical output.
    See docs/ACCELERATION.md.
- `flexablelib._frames`: the frame primitives every layout, widget and
  component uses, C or Python (`use()`, `BACKEND`, `FLEXABLELIB_FRAMES`).
- `GridCell(row=, column=)`: explicit placement; pinned cells go first and
  the rest flow around them.
- Bordered grids close empty slots (`Grid(fill_gaps=True)`, the default);
  `fill_gaps=False` keeps the 3.2.0 open gaps.
- `Table.to_cards()` carries merged cells: vertical merges fill every card
  they cover, horizontal merges show once under the joined labels.
- `Live` writes only the lines that changed; a resize repaints.
- `Stack(min_width=...)` wraps horizontal children into balanced rows.
- `examples/admin.py`: a complete interactive back-office application.
- `tools/bench_frames.py`: frame benchmarks (`--demo admin`, `--pure`).
- CI: a job without the optional packages, the C modules tested on Linux,
  Windows and macOS, a coverage floor, and wheels for `flexablelib-speedups`.

### Changed
- README demonstrations are images (code and real output) instead of code
  blocks, which some viewers rendered out of order.

### Compatibility
- No breaking changes. Without `flexablelib[tui]`, `flexablelib.widgets`,
  `flexablelib.screen` and the widget names load a frozen 3.2.0 copy and
  warn once (`DeprecationWarning`).

## [3.2.0] - 2026-11-11

### Added
- `Grid(column_widths=[...])`: fixed, `'auto'`, `'Nfr'`, `'N%'` and
  `(size, min, max)` columns, or a dict of layouts per width (breakpoints).
  Columns that cannot fit stack; `collapse_below` stacks below a width.
- `GridCell(row_span=n)`, with CSS-style sparse auto-placement, plus
  `valign`, `title`, `title_align`, `color`, `stretch`, `padding` and
  `hide_below` (hide a cell on narrow terminals). `Grid.add()` takes them.
- `Grid(border=...)`: one shared frame around and between the cells
  (`single`, `rounded`, `double`, `heavy`, `ascii`) with correct junctions
  for spans and row spans, a title per cell set into its top border,
  `border_color`, `title_color` and cell `padding`.
- `Grid.render(width, height)` / `Grid(height=...)` and `row_heights`
  (fixed, `auto`, fractions, bounds, per-width dicts): exact heights, spare
  lines to fraction rows, overflow trimmed bottom-up with the frame kept
  closed. Children that take a height (grids, `LogView`...) fill their slot.
- Widgets: `ProgressBar` (eighth-cell precision, thresholds, value formats),
  `Sparkline`, `BarChart`, `StatusBar`, `KeyHints`, `LogView` (levels
  coloured, tail to height), `Text` and `Rule`.
- `Screen`: header and footer pinned to the terminal's edges, the body gets
  the lines in between. `Live`: redraw in place on the alternate screen, or
  plain frames on a pipe; `run(step, interval, iterations)`.
- `examples/dashboard.py`: a complete terminal dashboard (three layouts by
  width, themes, borders, `--live`).

### Unchanged
- A grid without the new options renders exactly as in 3.1.0.

## [3.1.0] - 2026-11-11

### Added
- `Card`: one record in a frame, in any of the 54 styles and the 15
  themes. The title goes into the top border (`╭─ Title ───╮`) when the
  style draws one; subtitle, `label  value` fields (or a grid of tiles with
  `field_columns=2`/`'auto'`), any renderable as `body`, footer and
  `[ action ]` chips. Colours fill the card frame to frame; panel and
  shadow work as on tables.
- `Grid` and `GridCell`: lay cards, tables, text and other grids out in
  columns that reflow with the width (`columns='auto'` or n, `min_width`,
  spans, nesting, equal-height rows) -- a grid of cards or a whole terminal
  screen.
- `Table.render(width)` / `responsive=True`: the table when it fits, then
  squeezed, then without low-priority columns (`column_priority`), then as
  cards (`to_cards()`) in a responsive grid. `breakpoints`,
  `card_options`, `render_mode()` and `natural_width()`.
- `Table.subtitle`, `title_position='border'`, `caption_position='border'`,
  `title_align`, `title_color`. A border title never covers a corner or a
  column junction; it falls back to a line above.
- `flexablelib.layout.wrap_panel` / `add_shadow`, shared by tables and
  cards.

### Fixed
- Columns in `hide_columns` no longer count toward the width the fit pass
  has to save, so a table that fits once they are hidden is no longer
  squeezed as if they were still drawn.

## [3.0.3] - 2026-11-11

### Fixed
- A leftover `ESC[0m` kept by `strip_by_width` no longer lands in the
  padded text of a coloured merge and closes the fill mid-cell. The
  background now covers the whole interior rectangle, including internal
  separators and padding (theme `dark` and other themes).
- Column-only styles again draw a top and bottom rule around a
  multi-column merge, clamped to the merge width, with `├`/`┤` tees that
  do not bleed into neighbouring cells. A vertical-only merge still
  gets no cap.
- Junctions on a fully absorbed separator (side-by-side merges, or a
  rule that is almost entirely merge interiors) are repaired even when
  the line no longer looks like a rule, so leftover `┼`/`╟`/`╢` become
  `│`/`║`.
- Dotted-row `:` junctions become `.` when a vertical arm is missing;
  markdown header separators stay `|---|---|` so the format remains
  valid; ascii-rounded outer frames are not rewritten.

### Added
- A glyph-topology verifier (`flexablelib.box_topology`) and tests over
  every style, with and without colour, covering horizontal, vertical
  and 2D merges at corners, edges, and next to the header or footer.
  Colour must not change the glyphs, and every interior column of a
  coloured merge must carry that merge's background.

## [3.0.2] - 2026-11-11

### Fixed
- Merge and zebra backgrounds now fill a single rectangle: the interior of
  the cell or merge, including any separators absorbed between its rows.
  The fill no longer stairsteps at the corners, leaks onto neighbouring
  cells, or paints the outline glyphs (`─`, `═`, tees and crossings).
- Horizontal rules keep `border_color` (or the default foreground) and do
  not inherit a cell or zebra background, so a `_rows` style no longer
  loses its border colour or leaves an uncoloured gap on a junction.
- A leftover `ESC[0m` after a merge that already closed its colour is
  dropped, so `column_colors` / zebra next to a coloured merge no longer
  emit a doubled reset.
- Theme `slate` (psql + zebra) and other themes paint a 2D merge as a
  solid rectangle; `border_color` no longer cuts through the label.
- Column-only styles (verticals but no rule between rows) no longer
  insert a synthetic cap around a multi-column merge. That cap blanked
  neighbour cells on a new line and made them look merged. The span is
  shown by dropping the internal vertical; when the merge has a colour,
  the rectangular fill marks it. Existing header and end rules still
  get their tees repaired.

## [3.0.1] - 2026-11-11

### Fixed
- A merged region drawn over a cell with ANSI colour no longer leaves a
  stray `ESC[0m` in the output. The reset is now added only when a colour is
  actually still open where the merge starts.
- Slicing coloured text (`slice_by_width`, and merges that use it) no longer
  appends a second reset after text that already closed its colour.

### Added
- `text_width.sgr_is_open(text)` reports whether text leaves a colour or
  attribute switched on.
- Tests for merge/slice escape handling and for `from_markdown` / `from_html`
  edge cases (prose around a table, corrupt or malformed embedded payloads,
  rowspans in the body and across the header).

## [3.0.0] - 2026-11-10

### Changed (breaking)
- Every border style has a new name that describes how it looks. A name
  reads as the line family (`single`, `rounded`, `double`, `double_frame`,
  `double_horizontal`, `double_header`, `dashed`, `dotted`, `ascii`,
  `tilde`, `lines`, `underlined`, `borderless`, or a text format:
  `markdown`, `org`, `psql`, `rst`), then optional modifiers:
  `_double_underline` (double rule under the header), `_rows` (a rule
  between every row) and `_open_header` / `_open_body` / `_open` (no
  column separators in the header, the body, or both).
- The default style is now called `ascii_double_underline_open_header`
  (formerly `grid_eheader`); it looks the same.
- `presto` was identical to `psql`, and `blocks` to `blank`, so each pair
  now has one name: `psql` and `borderless`. The catalogue has 54 styles.
- `table.possible_styles` lists only the new names.

### Deprecated
- The old names still work: setting one (on `style_name` or in the
  constructor) uses the new style and emits a `DeprecationWarning`. They
  are listed in `flexablelib.style_compositions.DEPRECATED_STYLE_NAMES` and
  will be removed in a future major release.

### Old → new names

| Old name | New name |
| --- | --- |
| `plain` | `borderless_compact_header_gap` |
| `empty` | `borderless_compact` |
| `blank` | `borderless` |
| `blocks` | `borderless` |
| `sharp` | `single` |
| `modern` | `single_rows` |
| `thin_borderline` | `single_double_underline_rows` |
| `th_bd_eheader` | `single_double_underline_rows_open_header` |
| `th_bd_ebody` | `single_double_underline_open_body` |
| `th_bd_empty` | `single_double_underline_open` |
| `modern_rounded` | `rounded_rows` |
| `round_edges` | `rounded_double_underline` |
| `re_eheader` | `rounded_double_underline_open_header` |
| `re_ebody` | `rounded_double_underline_open` |
| `extended` | `double_rows` |
| `bold_borderline` | `double_frame_rows` |
| `bd_bl_eheader` | `double_frame_rows_open_header` |
| `bd_bl_ebody` | `double_frame_open_body` |
| `bd_bl_empty` | `double_frame_open` |
| `pretty_columns` | `double_horizontal` |
| `pretty_grid` | `double_horizontal_rows` |
| `bheader_columns` | `double_header` |
| `bold_header` | `double_header_rows` |
| `beheader_columns` | `double_header_open_header` |
| `bold_eheader` | `double_header_rows_open_header` |
| `bheader_ebody` | `double_header_open` |
| `dashes` | `dashed` |
| `dots` | `dotted_rows` |
| `ascii` | `ascii_rows` |
| `grid` | `ascii_double_underline_rows` |
| `grid_eheader` | `ascii_double_underline_open_header` |
| `grid_ebody` | `ascii_double_underline_open_body` |
| `grid_empty` | `ascii_double_underline_open` |
| `sticks` | `ascii_align_markers` |
| `tilg_columns` | `tilde` |
| `tilde_grid` | `tilde_rows` |
| `tilg_eheader` | `tilde_rows_open_header` |
| `tilg_empty` | `tilde_open` |
| `simple` | `lines_ascii` |
| `simple_bold` | `lines_ascii_double` |
| `simple_head` | `lines_ascii_header_only` |
| `simple_head_bold` | `lines_ascii_double_header_only` |
| `sim_th_bl` | `lines_single` |
| `sim_bd_bl` | `lines_double` |
| `sim_head_th_bl` | `lines_single_header_only` |
| `sim_head_bd_bl` | `lines_double_header_only` |
| `pwrshll_alike` | `underlined_ascii` |
| `clean` | `underlined_single` |
| `pipes` | `markdown_aligned` |
| `orgtbl` | `org` |
| `presto` | `psql` |
| `re_structured_text` | `rst` |

`rounded`, `markdown`, `psql` and `ascii_rounded` keep their names.

### Documentation
- `style_examples.md` is generated by `tools/style_examples.py` and shows
  all 54 styles grouped by family, with a description of each and the
  old → new table.

## [2.3.1] - 2026-11-10

### Fixed
- ``to_html(paginate=None)`` raised ``TypeError``; ``None`` now means no
  paging, like ``0``.
- ``index_start = None`` / ``index_step = None`` raised ``TypeError``;
  they now fall back to the defaults (``0`` and ``1``), as non-numeric
  strings already did.

### Internal
- Removed unused helpers from ``flexablelib.utils`` (``float_format``,
  ``is_list``/``is_tuple``/``is_dict``/``is_set``/``is_str``/``is_bytes``,
  ``length_of_elements``, ``flatten``, ``delete_repetitions``). None were
  part of the public API or called anywhere in the package.
- Tests for alignment indicators on ``pipes`` and ``sticks``: centred and
  right markers, wide characters, one-character and zero-width columns.
- Behaviour tests for public edge paths: `add_dividers` with one iterable,
  `hrules=True`, invalid `hrules`/`vrules`/`border_text` arguments,
  `clear_border_texts`, non-callable `row_filter`/`color_rule`, and
  out-of-range `hide_columns`.

## [2.3.0] - 2026-11-07

### Changed (visible behaviour)
- Explicit ``None`` now displays ``missing_value`` (blank by default), just
  like a padding gap or ``table.missing``. Previously it printed ``None``.
  Use the string ``"None"`` to retain that literal output. Applies to every
  style, printing/``compose``, pagination, streaming and transposition.
- A numeric column containing ``None`` keeps its numeric type, alignment
  and decimal axis; wrapping no longer splits its numbers as text.
- Derived tables used for pagination/streaming preserve gaps as missing data
  instead of converting the placeholder to text before inferring types.
  ``Table(rows=t.rows)`` preserves the visible cells with matching settings.
  Raw rows and export missing-value semantics are unchanged.

### Tests and documentation
- Regressions across all 56 styles, three missing-value displays and all
  render paths; raw/formatted exports, row round-trips and numeric wrapping.
- The stress matrix now compares None, padding sentinels and row round-trips
  in every style/theme and mode; stream budgets include decimal-axis width
  and a feasible terminal budget (narrow fits are covered outside stream).
- README and ``docs/MISSING_VALUES.md`` explain the visible change.

## [2.2.4] - 2026-11-07

Found by a new stress matrix (``tools/stress_matrix.py``): every style and
theme on a 30x50 table of mixed data (CJK, emoji, multi-line, ``None``),
each feature alone, a pairwise covering set of all feature options, and
"everything at once" combos, checking line widths, border junctions,
visible rows, export order and determinism. A reduced version runs in the
test suite (``tests/test_stress_matrix.py``).

### Fixed
- Fitting a table to the terminal (``max_width``) or capping one column
  (``column_max_width``) left-aligned every other int column and the index,
  even ones that were not shortened. Only a column that really loses
  characters is turned into text now.
- ``add_divider`` / ``divide_every`` in a style without inter-row rules drew
  a run of ASCII ``-`` across the column lines (``│ a │`` / ``-------``). The
  divider now uses the style's glyphs (``├───┼───┤``, ``╞═══╪═══╡``,
  ``+---+``, ``|---|`` for markdown/pipes/orgtbl, edge to edge for
  ``*_ebody`` styles), skipping hidden columns; styles with no column lines
  keep the dashed line.
- Merges in ``tilg_columns``, ``dots``, ``psql``/``presto`` and other
  non-box styles got light box glyphs (``│ ├ ┴``) for their caps. ASCII
  column lines now join with ``+`` and ``dots`` with ``:`` (dividers in
  ``dots`` too).
- ``expand_to_window`` with ``column_max_width`` pulled a column that was
  already wider than its cap (numbers are never cut) back to the cap, so its
  cells overflowed the rules and the frame broke (also on ``paginate`` pages).
- ``stream()``:
  - with ``show_index`` and ``column_min_width`` or ``column_max_width``
    raised ``IndexError``; with ``show_index`` alone nothing was frozen and
    the lines grew as rows arrived. The index width is now reserved for a
    sized input (``len(rows)``), including roman numerals.
  - with ``zebra`` or cell backgrounds lost every row and printed the bottom
    border after the header and after each row.
  - with ``show_headers=False`` on an empty table raised ``ValueError``
    (``column_max_width must be >= 1``), and with ``panel`` / ``shadow`` on a
    borderless style closed the panel after the first row.
- ``title`` and ``caption`` were not centred on a table with no rows.
- ``Table.from_csv`` accepts CSV text, so ``from_csv(table.to_csv())``
  round-trips like ``from_markdown`` and ``from_html`` already did. Paths
  and open handles work as before.

## [2.2.3] - 2026-11-06

### Fixed
- ``Table(headers=..., rows=...)`` with a short first row and a wider later
  row no longer invents a ghost ``column N``. Padding now uses the live
  column count after every row is loaded, so later cells that already fill
  the remaining headers are enough.
- ``add_row`` / ``add_column`` reject bare ``str`` / ``bytes`` data with
  ``TypeError`` instead of expanding them into one cell per character.
  ``Table(rows=...)`` does the same for a string ``rows`` value or string
  row entries. Wrap a single string cell in a list.
- ``show_empty_columns`` coerces with ``bool(...)``, matching
  ``show_empty_rows``.

## [2.2.2] - 2026-11-05

### Fixed
- ``zebra = True`` (and ``row_stripe = True``) raised ``ColourError: unknown
  colour: 'true'`` when ``use_colors`` was on. ``True`` now enables a default
  odd-row ``reverse`` stripe; ``False`` clears it. Other non-spec values raise
  ``TypeError`` at assignment time instead of blowing up later in ``compose()``.
- ``parse_str_numbers = True`` before ``add_column`` / ``add_row`` left digit
  strings unparsed, contrary to the documented "order does not matter". New
  cells are parsed on the way in, matching ``set_cell`` and the re-parse that
  already ran when the flag was turned on after the data was there.

## [2.2.1] - 2026-11-04

### Fixed
- A merge on the first or last drawn row -- often where ``sort_by`` or
  ``row_filter`` puts it -- rewrote the whole border next to it: the top
  border under a ``title`` (with ``show_headers=False``) came out as an inner
  rule (``├───┴───┼───┤``), the bottom border above a ``caption`` lost its
  corners, ``markdown``/``orgtbl`` header separators turned into ``+---+``,
  and ``*_eheader`` header separators kept a junction over the merged span.
  Only the junctions over the merge change now, and each keeps the arms the
  lines around it really have.
- A merge covering a column in ``hide_columns`` (or a hidden empty column)
  that is left with a single drawn column printed ``.``: the column was sized
  without the merge text. It now shrinks to that column and the column fits
  the text, as the exports already did.

### CI
- Wheels: one path to PyPI. Only the ``vX.Y.Z`` tag push builds and
  publishes; publishing the GitHub release no longer starts a second, duplicate
  build that competed for the macOS runner. Publishing waits for all 28 wheels
  (Linux manylinux + musllinux, Windows, macOS arm64; CPython 3.8-3.14) and
  the sdist, checks the count and that the tag matches ``package.json``, and
  is safe to re-run. One run per ref (``concurrency``).
- The real reason the macOS job never started: GitHub's hosted macOS arm64
  runners are short of capacity, and a job no runner picks up is cancelled
  after ~15 minutes. A new ``wheels-retry`` workflow re-runs the failed or
  cancelled jobs of a tag run (up to three more attempts), so publishing
  finishes on its own.
- Actions moved off Node 20: ``checkout@v5``, ``setup-python@v6``,
  ``upload-artifact@v6``, ``download-artifact@v7``.

## [2.2.0] - 2026-11-04

### Changed (breaking)
- Exports now write the table as ``compose()`` shows it. ``to_csv``,
  ``to_markdown``, ``to_html``, ``to_rst``, ``to_asciidoc``, ``to_latex``,
  ``to_excel``, ``to_records`` and ``_repr_html_`` follow ``sort_by``
  (``sort_reverse``, callables) and ``row_filter``, leave out
  ``hide_columns`` (and empty rows/columns when ``show_empty_rows`` /
  ``show_empty_columns`` are off), and number the index by display position.
  Before, they wrote every stored row in insertion order.
- The text exports (CSV, Markdown, HTML, RST, AsciiDoc, LaTeX) hold the
  formatted strings ``compose()`` prints -- ``float_format``,
  ``int_format``, ``leading_zeros``, ``custom_format``, ``strip_cells`` --
  without padding or ANSI codes. Before, they wrote ``str()`` of the raw
  value. Gaps stay empty strings. Reading such an export back gives the
  printed text (``'1,200'`` stays a string).
- ``to_records()`` keeps the stored Python values (numbers stay numbers, gaps
  ``None``) but in display order, filtered, without hidden columns.
- ``to_excel()`` keeps numbers numeric; other cells hold the displayed text.
- Merges keep their display position, as in ``compose()``; a merge split by
  ``show_empty_rows=False`` is dropped and one over hidden columns shrinks.
- ``Table.rows`` is unchanged: the stored data in insertion order.

### Added
- ``to_records(formatted=True)`` returns the displayed strings.
- ``to_excel()`` turns simple ``int_format`` / ``float_format`` /
  ``custom_format`` specs and ``leading_zeros`` into Excel number formats
  (``',d'`` -> ``#,##0``, ``'.2f'`` -> ``0.00``, ``'.1%'`` -> ``0.0%``,
  ``'$ {:,.2f}'`` -> ``"$ "#,##0.00``).
- ``to_html()`` sorts numeric columns on the stored number, so formatted
  values such as ``1,200`` sort correctly in the browser.

## [2.1.1] - 2026-11-04

### Fixed
- ``paginate()`` and ``stream()`` dropped most of the table's settings:
  ``float_format``, ``int_format``, ``custom_format``, ``leading_zeros``,
  ``str_align``/``int_align``/``float_align``/``bool_align``,
  ``column_colors``, ``max_table_width``, ``show_empty_rows`` and border
  texts, among others. They now render like ``compose()``.
- ``paginate()`` and ``stream()`` re-parsed text cells, so ``'1e3'`` printed
  as ``1000.0``. Values are kept as stored.
- ``paginate()`` ignored ``sort_by`` and ``row_filter``, and with
  ``show_empty_rows=False`` a page could lose visible rows. Pages now hold
  the rows in display order, the index keeps counting across pages, and
  ``row_colors``, ``cell_colors``, ``cell_valign``, ``color_rule``,
  ``zebra``, ``footer_rows``, dividers and merges follow their rows (a merge
  split by a page break is dropped).
- ``stream()`` now honours ``row_filter``, ``row_colors``, ``cell_colors``,
  ``color_rule``, dividers and merges. ``sort_by`` is still not applied while
  streaming (documented).
- ``color_rule`` received another row's value after ``sort_by`` or
  ``row_filter`` reordered the body, so it painted the wrong cells.
- Setting ``index_title`` (even to its current value) shifted the column
  alignments and widths by one column.

## [2.1.0] - 2026-11-03

### Changed (breaking)
- ``Table.rows`` returns a copy (new outer list and new row lists) with
  ``None`` in empty or missing cells, the same values ``to_records`` gives;
  editing it no longer changes the table. Code that edited ``t.rows`` in place
  should use ``add_row`` and the new ``set_cell(row, column, value)``.

### Added
- ``Table.set_cell(row, column, value)``: replace one cell by row position and
  column position or header (``table.missing`` empties it). It keeps the row
  and column stores in sync, which editing ``t.rows`` never did.

## [2.0.21] - 2026-11-03

### Fixed
- Text exports (``to_csv``, ``to_markdown``, ``to_rst``, ``to_asciidoc``,
  ``to_latex``, ``to_html``) and ``to_records`` wrote
  ``<flexablelib.utils.ValuePlacer object at ...>`` for gaps -- short rows
  padded by the table, NaN/NULL from the readers, ``table.missing``. Gaps
  now export as empty cells (``None`` in records).
- ``include_index=True`` wrote ``<...IndexCounter object at ...>`` in every
  row, and left the index out when ``show_index`` was off. The index is now
  numbered like the rendered one (``index_start``, ``index_step``,
  ``index_title``, ``roman_index``).
- A float column whose numbers have no decimal point (``1e+20``) rendered
  one character wider than its border.
- ``vrules='none'`` kept the corners of the horizontal rules, which made
  them two columns wider than the rows.
- ``transpose()`` / ``rotate()`` showed gaps blank instead of the missing
  value and exported the sentinel's repr; the missing value is carried over.
- ``merge_cells`` with a non-integer coordinate (a float, or a
  ``(row, column)`` pair) raises a ``TypeError`` naming the argument instead
  of a comparison error.
- ``plain`` style: the blank line under the header was one column shorter
  than the rows (no junction between columns), so ``compose()`` output was
  not rectangular.

### Tests
- Every style renders lines of equal terminal width with CJK / emoji
  headers and ``column_max_width``. Pins that ``*_eheader`` styles draw the
  header row without column separators by design.

## [2.0.20] - 2026-11-02

### Fixed
- ``column_min_width`` and ``column_max_width`` are checked when set. A
  non-integer entry raised a bare ``int()`` error only at print time, and a
  cap of ``0`` or below silently trimmed every cell to ``.``. Both now raise
  ``ValueError`` naming the option; ``None`` still means no bound.
- ``from_html`` with a negative ``index`` past the first table raised a bare
  ``list index out of range``; it now gives the same message as a positive
  index that is out of range.

### Tests
- Reader coverage: CSV without header and ragged rows, dialect plus
  delimiter, numeric-looking text, Markdown from bytes and paths, HTML from
  paths, records with dict rows and generator input.

## [2.0.19] - 2026-11-01

### Fixed
- ``column_max_width`` trims by terminal columns and line by line: CJK text
  is cut to fit, emoji ZWJ sequences are no longer over-trimmed and
  multi-line cells keep their lines instead of collapsing to ``...``.
- A width cap never narrows a column below content that cannot shrink (the
  index column, a float's integer digits, a 2-column glyph in a 1-column
  cap); the frame used to come out narrower than the text.
- ``show_index`` with ``column_max_width`` raised ``IndexError`` or trimmed
  the wrong column.
- Float columns fill wider columns (``column_min_width``, a long header)
  instead of leaving rows short.
- A numeric-looking header (``'0'``, ``'2024'``) over a float column crashed
  with ``valign`` and overflowed without it; it is now right-aligned.
- ``sort_by`` on mixed types or ``None`` raised ``TypeError``. Numbers sort
  before text, other types group by type, and missing values (``None``,
  NaN) always go last, also with ``sort_reverse``.
- ``border_color`` and ``border_text`` emitted ANSI escapes with
  ``use_colors=False``, under ``NO_COLOR`` or into a pipe (regression from
  2.0.11). Coloured themes now leave ``use_colors`` on auto instead of
  forcing it on, so ``apply_theme`` output to a file stays clean; set
  ``use_colors = True`` to force colour.
- Left/right ``border_text`` overwrote cell text on styles without an outer
  border, and started on the title line when a ``title`` was set.
- ``sticks`` alignment indicators overhung columns narrower than 3.
- ``add_divider`` on styles without a body rule (``dashes``,
  ``grid_eheader``) drew a rule too wide after a wrapped row.
- Merged cells follow ``cell_padding`` (0, 2, 3...); ``hrules`` with merges
  on styles whose frame has no horizontal glyph raised ``TypeError``.
- Three or more repeated headers (``['x', 'x', 'x']``) produced a duplicate
  name and ``compose()`` raised ``IndexError``.
- Readers: ``from_markdown`` unescapes ``\|``; ``from_records`` accepts the
  dicts ``to_records`` returns; ``from_html`` reads ``to_html`` pages, lays
  out ``rowspan``/``colspan`` (later cells used to slide left) and restores
  them as merges, and takes the ``<th>`` header from the selected table.
- HTML/XLSX colours: a background-only ``'on red'`` exported as red text,
  and ``greyNN`` / ``color:N`` colours exported nothing.
- ``to_latex`` escapes ``|``, ``<`` and ``>``.

### Tests
- Regression tests for every fix above and behaviour tests for exporters,
  readers and colour helpers (coverage 87% -> 90%).

## [2.0.18] - 2026-10-31

### Fixed
- ``border_text(..., align='right' | 'center')`` now works with the default
  offset; you no longer have to pass ``offset=None``. The ``offset`` default
  is now ``None`` (automatic: a one-cell margin inside the frame corners).
  An explicit ``offset`` is a margin from the aligned edge: the start column
  for ``left`` (unchanged), the gap before the right edge for ``right``, and
  the margin on both sides for ``center``. Default (left) placement is
  unchanged.
- ``border_text`` on ``where='left' | 'right'`` honours ``align`` too
  (``left`` = top, ``center``, ``right`` = bottom) and, by default, no longer
  overwrites the top corner.
- ``border_text`` rejects a negative or non-integer ``offset`` with a clear
  error.

### Packaging
- CPython **3.14** wheels (Linux manylinux/musllinux, Windows, macOS) via
  cibuildwheel 3.4.1.
- Removed the unused npm toolchain (commitlint, husky, standard-version…) and
  ``package-lock.json``. ``package.json`` only carries the version number now,
  which clears all 35 Dependabot alerts; none of them ever reached PyPI users.
- The test suite passes against an installed package with only ``tests/``,
  ``pytest.ini`` and ``style_examples.md`` copied next to it (the conda-forge
  recipe layout, #26): checks that need a source checkout now skip there.

## [2.0.17] - 2026-10-31

### Security
- ``to_html`` (interactive page): cell or header text containing
  ``</script>`` could close the inline script and inject markup. The embedded
  JSON now escapes ``<``, ``>`` and ``&`` as ``\uXXXX``; values are unchanged
  once parsed.

### Fixed
- ``border_text(..., offset=None, align='right' | 'center')`` and overlong
  labels no longer overwrite the frame's closing corner.
- Rich/X11 percentage greys (``grey0`` … ``grey100``, ``gray`` too) are valid
  colour names, e.g. ``table.zebra = 'on grey23'``; they map to the nearest
  xterm-256 grey.

### Performance
- Rendering skips the per-cell vertical-alignment lookup when every cell is
  top-aligned (the default): 10,000 × 6 renders in ~157 ms instead of ~187 ms.
  ``tools/benchmark.py`` now includes rich and a ``--pure`` mode; numbers in
  ``docs/BENCHMARKS.md``.

### Packaging
- ``py.typed`` marker (PEP 561); ``Typing :: Typed`` classifier.
- Development status **5 - Production/Stable**; richer keywords, classifiers
  and ``project_urls`` (Source, Issues, Changelog, Documentation).
- The sdist now ships ``style_examples.md``, ``pytest.ini`` and ``tests/`` so
  the suite runs from it (useful for distro / conda-forge packaging, #26).
- ``setup.cfg``: ``description_file`` (the hyphenated key is deprecated).

### Docs
- README rewritten for adoption: quickstart, feature gallery (PNG renders
  from ``tools/readme_gallery.py``), comparison with tabulate / prettytable /
  rich, production notes, stability policy. Images and links use absolute
  URLs so they render on PyPI.
- ``CONTRIBUTING.md``, ``SECURITY.md``, issue and PR templates,
  ``docs/COMPARISON.md`` (89-library survey), ``docs/BENCHMARKS.md``.

## [2.0.16] - 2026-10-28

### Added
- ``Table.index_title``: rename the ``show_index`` column header (default ``i``).
- ``Table.roman_index``: render index values as Roman numerals.
- ``Table.number_columns``: display data headers as ``1``, ``2``, … (stored names kept).
- ``Table.strip_cells``: strip whitespace from string cells on display.
- ``Table.hrules`` / ``Table.vrules``: PrettyTable-style rule toggles
  (``all`` / ``frame`` / ``header`` / ``none`` for hrules; ``all`` / ``frame`` /
  ``none`` for vrules).
- ``Table.add_dividers(*indexes)`` and ``Table.divide_every(n, start=0)``.
- ``Table.fit_terminal(margin=0)``: pin ``max_width`` to the live terminal.
- Aliases ``max_table_width`` (``max_width``) and ``justify`` (``table_align``).
- ``Table.suppress_empty``: hide empty rows and columns together.
- CSV dialect extras on ``from_csv`` / ``to_csv``: ``dialect``, ``quoting``,
  ``quotechar``, ``escapechar``, ``doublequote``, ``lineterminator``,
  ``skipinitialspace``, ``strict``.
- Themes: ``solarized``, ``neon``, ``mono``, ``autumn``, ``contrast``,
  ``forest``, ``ember``, ``slate``.
- ``paginate(..., freeze_header=True, page_label=False)``: opt-out of repeating
  headers after page 1; optional ``page k/n`` title labels.

### Notes
- ``from_html`` was already present (2.0.x); no API change this release.

## [2.0.15] - 2026-10-28

### Added
- ``Table.stream(rows, append=False)``: beautifultable-style incremental
  print — yields composed lines as rows arrive with widths frozen from
  headers / seed rows / ``column_min_width`` (F13).
- ``Table.hide_columns``: omit columns by name or index at display time
  (go-pretty / prettytable suppress); stored data unchanged.
- ``Table.apply_theme(name)`` + ``Table.THEMES``: named style+colour
  bundles (``plain``, ``dark``, ``midnight``, ``matrix``, ``report``,
  ``markdown``, ``ocean``).
- ``sort_by`` accepts a callable ``key(row)`` in addition to header/index.

### Notes
- Streaming pins column widths; set ``column_min_width`` when later rows
  are wider than the seed content.

## [2.0.14] - 2026-10-28

### Added
- ``Table.valign`` / ``col_valign`` / ``cell_valign``: vertical cell alignment
  ``t`` / ``m`` / ``b`` inside multi-line rows (texttable-style).
- ``Table.panel`` + ``Table.shadow``: outer frame (rounded/sharp/ascii/double/heavy)
  and optional drop-shadow (tabled Panel / Spectre style).
- Export writers: ``to_rst()``, ``to_asciidoc()``, ``to_latex()``.
- ``Table.transpose()`` / ``rotate()``: swap rows and columns for display.
- ``Table.paginate(page_length=...)``: list of composed page strings with
  headers repeated (PrettyTable / go-pretty).
- Nested subtables: a cell whose value is a ``Table`` is composed into a
  multiline cell (minimal useful nesting).

### Notes
- Column percent-width constraints (F10) remain covered by existing
  ``column_min_width`` / ``column_max_width``; no API change.
- Streaming / incremental print (F13) shipped in 2.0.15.

## [2.0.13] - 2026-10-28

### Added
- Research inventory of 89 terminal/pretty-print table libraries across languages
  (see delivery demos / research notes); feature backlog mined into this release.
- ``Table.zebra`` / ``row_stripe``: alternating body-row colours
  (``None``, odd-only spec, or ``(even, odd)``).
- ``Table.caption``: centred text below the table (``title`` stays above).
- ``Table.footer_rows`` + ``Table.footer_color``: style a trailing totals band.
- ``Table.cell_colors``: per-cell ``{(row, col): spec}`` highlights.
- ``Table.cell_padding``: override style cell margin; ``show_margin=False`` now
  forces margin 0 (was stored but unused).
- ``Table.overflow``: ``'wrap'`` / ``'truncate'`` / ``'ellipsis'`` (keeps
  ``auto_wrap`` in sync).
- ``Table.from_markdown``: import GFM pipe tables (alignment row → col_alignment).
- Colour specs may be background-only: ``on #rrggbb`` / ``on white``.

## [2.0.12] - 2026-10-28

### Removed
- ``flush`` style (colour-fill experiments). Use ``blocks`` for borderless
  fills, or any bordered style with ``border_color`` / cell colours.

### Added
- tabled-compatible style names: ``ascii``, ``modern``, ``sharp``, ``rounded``,
  ``modern_rounded``, ``extended``, ``psql``, ``markdown``, ``re_structured_text``,
  ``dots``, ``ascii_rounded``, ``blank``, ``empty`` (glyphs aligned with
  [tabled](https://github.com/zhiburt/tabled) Style presets).
- ``Table.border_text(text, where=..., color=..., offset=..., align=...)`` —
  overlay coloured text on horizontal or vertical borders (tabled LineText).
  ``clear_border_texts()`` resets overlays.
- ``border_color`` documents FG paint of border/rule/junction glyphs on any
  style (including the new tabled names).

## [2.0.11] - 2026-10-28

### Added
- Horizontal rule cell backgrounds: dash runs on H-separators inherit the cell-above fill so coloured cells meet ─/═ without a dark band (generic; recommended with `flush`).
- `paint_rule_cell_backgrounds` helper; ANSI-aware junction glyph detection for painted rules.

## [2.0.10] - 2026-10-28

### Added
- ``flush`` style: full unicode grid whose cell backgrounds meet the border
  glyphs with no interior gap and never paint over them (pad-then-paint
  contract; recommended for coloured cells and coloured merges).
- ``merge_cells(..., color=...)`` paints the whole merge span (ANSI + HTML +
  Excel). When omitted, merges inherit the top-left cell's row/column/cell
  colour so existing colour APIs fill merges instead of leaving dark holes.

## [2.0.9] - 2026-10-28

### Added
- New ``blocks`` style: background-colour cells only — no outer/inner borders
  and no junctions. Column gaps are a single space spacer; cell margin kept so
  ANSI / Excel fills read as solid blocks.

## [2.0.8] - 2026-10-28

### Fixed
- Synthetic caps for multi-column merges clamp their horizontal run to the
  merge's column span (no H bleeding into neighbour columns). Covers
  column-only styles such as `grid_eheader` / `round_edges` / `pretty_columns`.
- Junction repair skips invisible/spacer vertical glyphs, so styles like
  `simple` no longer pick up stray `┴`/`┼` on header and end rules.

## [2.0.7] - 2026-10-28

### Fixed
- Generic merge junction algorithm: rule detection no longer treats a lone
  hyphen inside cell text (e.g. `Beta-1`) as a separator line, so column-only
  styles still get synthetic caps around multi-column merges.
- Pure-horizontal junctions keep the rule's own dash glyph (`┄`/`═`/`─`/`-`)
  instead of substituting a foreign `─`.
- Synthetic caps blank through taller vertical/2D merges that cross the gap
  (no ghost `┼` inside a continuing merge).
- Synthetic caps use the table's outer horizontal style so they match top/bottom.
- Round-edge end corners (`╰`/`╯`) survive last-row horizontal merge repair.

## [2.0.4](https://github.com/Opus-Perpetuus/flexablelib/compare/v2.0.3...v2.0.4) (2026-10-28)

### Bug Fixes

* repair merge junctions on both axes (vertical + horizontal) from surviving arms
* use middle-vertical tees (├/┤) instead of border glyphs (╟/╢) inside the grid
* insert synthetic row rules for column-only styles around multi-column merges

## [2.0.3](https://github.com/Opus-Perpetuus/flexablelib/compare/v2.0.2...v2.0.3) (2026-10-28)

### Features

* ``to_excel`` / ``from_excel`` preserve merged cell ranges (openpyxl)

## [2.0.2](https://github.com/Opus-Perpetuus/flexablelib/compare/v2.0.1...v2.0.2) (2026-10-28)

### Bug Fixes

* redraw vertical-merge vertices as edges/tees instead of leftover corners

## [2.0.1](https://github.com/Opus-Perpetuus/flexablelib/compare/v2.0.0...v2.0.1) (2026-10-28)


### Bug Fixes

* `missing_val` is now an alias of `missing_value` (docs and constructor kwarg name no longer silently no-op)

## [2.0.0](https://github.com/Opus-Perpetuus/flexablelib/compare/v1.4.1...v2.0.0) (2026-10-28)


### ⚠ BREAKING CHANGES

* package renamed from `prettyTables` to `flexablelib` (`from flexablelib import Table`)


### Features

* Flexible Table Library identity: PyPI name `flexablelib`, C extension `flexablelib._speedups`


### Bug Fixes

* colour merge tests pin `use_colors=True` so CI without a TTY still asserts ANSI codes

## [1.4.1](https://github.com/Opus-Perpetuus/flexablelib/compare/v1.4.0...v1.4.1) (2026-08-03)


### Bug Fixes

* `column_max_width` now wraps or trims cell content to the cap (was only
  changing the measured width number, so long cells still overflowed)

## [1.4.0](https://github.com/Opus-Perpetuus/flexablelib/compare/v1.3.0...v1.4.0) (2026-08-03)


### Features

* cell formatters: `float_format`, `int_format`, `custom_format`, and `leading_zeros`
* per-column `column_min_width` / `column_max_width`
* `header_align` independent of body alignment
* `add_divider()` / `clear_dividers()` for horizontal rules between rows
* table `title` drawn above the frame
* `sort_by` / `sort_reverse` and `row_filter` at render time (storage unchanged)
* Jupyter `_repr_html_()` via a bare HTML table
* `shape` property `(rows, columns)`
* `table_align` and `expand_to_window` wired into render


### Bug Fixes

* float columns keep decimal alignment when the table is shrunk ([#23](https://github.com/Opus-Perpetuus/flexablelib/issues/23))
* alignment options are actually applied; `bool_align` no longer wrote the float slot ([#4](https://github.com/Opus-Perpetuus/flexablelib/issues/4))
* empty rows and columns share one emptiness criterion ([#9](https://github.com/Opus-Perpetuus/flexablelib/issues/9))
* column named `"i"` no longer collides with the index column
* exponential numbers align with the float column
* tabs, emoji VS16, empty header-only tables, markdown alignment colons, and other upstream regressions
* wide-character wrap at width 1 no longer invents a blank line
* header-only tables survive a narrow `max_width` without `IndexError`


### Documentation

* `docs/ISSUES.md` maps every tracker issue to its fix and tests
* README Known Issues and ARCHITECTURE Known gaps brought in line with current behaviour

## [1.3.0](https://github.com/Opus-Perpetuus/flexablelib/compare/v1.2.0...v1.3.0) (2026-08-03)


### Features

* merge cells across columns, down rows, or both, via `merge_cells()` ([39f6e56](https://github.com/Opus-Perpetuus/flexablelib/commit/39f6e56))


### Performance Improvements

* skip the redundant second measuring pass when the table already fits, and cut per-cell helper overhead; 2000x4 renders in 16.9ms against 30.6ms, making this the fastest of flexablelib, prettytable, tabulate and pandas .to_string() on the same data ([88b01f0](https://github.com/Opus-Perpetuus/flexablelib/commit/88b01f0))


### Bug Fixes

* the index column no longer continues counting across renders; it is reset explicitly rather than by a side effect of deep-copying the table ([88b01f0](https://github.com/Opus-Perpetuus/flexablelib/commit/88b01f0))
* `is_some_instance` returned None instead of False when nothing matched ([88b01f0](https://github.com/Opus-Perpetuus/flexablelib/commit/88b01f0))

## [1.2.0](https://github.com/Opus-Perpetuus/flexablelib/compare/v1.1.5...v1.2.0) (2026-08-03)


### Features

* ANSI colour for headers, borders, columns, rows and individual cells, with NO_COLOR and TTY detection ([f7ea1c9](https://github.com/Opus-Perpetuus/flexablelib/commit/f7ea1c9))
* read from CSV, HTML, dicts, pandas and Excel; write CSV, Markdown, self-contained paginated HTML and Excel ([c54fa06](https://github.com/Opus-Perpetuus/flexablelib/commit/c54fa06))
* parse numeric strings via `parse_str_numbers`, absorbing celulartable's type parsing ([ce5362b](https://github.com/Opus-Perpetuus/flexablelib/commit/ce5362b))
* `max_width` and `too_narrow_message` for tables that cannot fit ([f8309b8](https://github.com/Opus-Perpetuus/flexablelib/commit/f8309b8))
* `Table.missing` sentinel for building tables with gaps ([c54fa06](https://github.com/Opus-Perpetuus/flexablelib/commit/c54fa06))


### Bug Fixes

* measure and pad cells by visible width, fixing alignment for CJK, Hangul and emoji ([7a350d2](https://github.com/Opus-Perpetuus/flexablelib/commit/7a350d2))
* exclude hidden rows from column width measurement ([#22](https://github.com/Opus-Perpetuus/flexablelib/issues/22)) ([e480f4e](https://github.com/Opus-Perpetuus/flexablelib/commit/e480f4e))
* shrink the widest column first instead of every column in proportion ([#16](https://github.com/Opus-Perpetuus/flexablelib/issues/16)) ([842f64e](https://github.com/Opus-Perpetuus/flexablelib/commit/842f64e))
* never hand a column a width budget of zero, which raised from textwrap ([#14](https://github.com/Opus-Perpetuus/flexablelib/issues/14)) ([842f64e](https://github.com/Opus-Perpetuus/flexablelib/commit/842f64e))
* with auto_wrap off, the trimmed table now fits the terminal (Known Issue #2) ([842f64e](https://github.com/Opus-Perpetuus/flexablelib/commit/842f64e))


### Performance Improvements

* C extension for text measurement, 17-34x on the hot path, with a pure-Python fallback ([23981d4](https://github.com/Opus-Perpetuus/flexablelib/commit/23981d4))

### [1.1.5](https://github.com/Opus-Perpetuus/flexablelib/compare/v1.1.4...v1.1.5) (2022-07-11)


### Bug Fixes

* Wasn't possible to add empty rows. ([7a94a3f](https://github.com/Opus-Perpetuus/flexablelib/commit/7a94a3f94438ebdab16d21dd80d4c1bc66be872e))

### [1.1.4](https://github.com/Opus-Perpetuus/flexablelib/compare/v1.1.3...v1.1.4) (2022-07-11)


### Bug Fixes

* Accidental import. ([47e798a](https://github.com/Opus-Perpetuus/flexablelib/commit/47e798a9019b918b47ace50d5fe5683864e5e886))
* Auto trimming fixed. ([92e3a66](https://github.com/Opus-Perpetuus/flexablelib/commit/92e3a668fb931da0225b375d03c72f2ce9e357d0))
* Auto-wrapping fixed. ([4b8d631](https://github.com/Opus-Perpetuus/flexablelib/commit/4b8d631dc9f7dbe65053e25b854dc61c7d6fbb64))
* Autwrapping with index shown fixed. ([cbcb70c](https://github.com/Opus-Perpetuus/flexablelib/commit/cbcb70c8a08c5572553a3b46cad822cc316d5025))
* Columns not showing wen passing less headers in class args. ([1559fe4](https://github.com/Opus-Perpetuus/flexablelib/commit/1559fe41f347130e44f07c67cdd464ca23f0cf68))
* Passing extra headers causes an IndexError. ([e5a3e42](https://github.com/Opus-Perpetuus/flexablelib/commit/e5a3e427cf226d6eb4e58fb658d5068be1700edd))
* Using rows and headers arguments gives error. ([0479cd5](https://github.com/Opus-Perpetuus/flexablelib/commit/0479cd569396db5a08c9b51be7816b53e0e0f8f9))

### [1.1.3](https://github.com/Opus-Perpetuus/flexablelib/compare/v1.1.2...v1.1.3) (2022-05-07)


### Bug Fixes

* more accidental imports ([25e4c88](https://github.com/Opus-Perpetuus/flexablelib/commit/25e4c88e0feab8f154547ae159d0d7d8fff0750b))

### [1.1.2](https://github.com/Opus-Perpetuus/flexablelib/compare/v1.1.1...v1.1.2) (2022-05-07)


### Bug Fixes

* accidental import. ([736ab4d](https://github.com/Opus-Perpetuus/flexablelib/commit/736ab4dc281cb766f9726512e3505a5bb17fc0cc))

### [1.1.1](https://github.com/Opus-Perpetuus/flexablelib/compare/v1.1.0...v1.1.1) (2022-05-07)


### Bug Fixes

* adding column of different size causing misplaced missing values. ([66abc50](https://github.com/Opus-Perpetuus/flexablelib/commit/66abc5082488c734ffd9329be09f9dc6ea86683b))
* unintended info printing on console. ([560af0a](https://github.com/Opus-Perpetuus/flexablelib/commit/560af0aa8016ab71ad11f9f7ce29375543c192a9))

## [1.1.0](https://github.com/Opus-Perpetuus/flexablelib/compare/v1.0.0...v1.1.0) (2022-05-07)


### Features

* added auto-wrapping for string columns. ([0cacdef](https://github.com/Opus-Perpetuus/flexablelib/commit/0cacdef34c738d0d611440ab393f474f37858ae3))
* added float parsing and alignment ([1a65acd](https://github.com/Opus-Perpetuus/flexablelib/commit/1a65acd7a3fc7deb7331de4bed20a9d276d1a87d))
* added show_index option ([8b8d328](https://github.com/Opus-Perpetuus/flexablelib/commit/8b8d328af591a7d0edd288d80af029837f300f81))
* auto-wrap depends on the auto_wrap option. ([a1e09e5](https://github.com/Opus-Perpetuus/flexablelib/commit/a1e09e50ec913343b5b48b679cf08128ba74a383))
* column data trimming added. ([f53503b](https://github.com/Opus-Perpetuus/flexablelib/commit/f53503bc0b1bf3bd342286ba5cb16354ab8ee4ab))
* show_empty_columns, show_empty_rows options ([a7e4288](https://github.com/Opus-Perpetuus/flexablelib/commit/a7e428845254d68368e9bce6a7fbb4a59fe4046f))


### Bug Fixes

* add_column omitting columns_with_i ([4cc900d](https://github.com/Opus-Perpetuus/flexablelib/commit/4cc900d25c494fbc2dcf4b58a7c7794c42d22b81))
* auto-wrapping doesn't wrap columns "equally". ([9ba68ab](https://github.com/Opus-Perpetuus/flexablelib/commit/9ba68aba7c8c7494c33682368921802bc5167436))
* empty column and row hiding working bad ([76979e9](https://github.com/Opus-Perpetuus/flexablelib/commit/76979e9b803491e6335cdcca8f7417f99abf8542))
* float columns weren't considering header size ([f8ffce3](https://github.com/Opus-Perpetuus/flexablelib/commit/f8ffce38a2b97d409ca7ba37677280d8ff329c68))
* header wrapping wasn't working ([09b5136](https://github.com/Opus-Perpetuus/flexablelib/commit/09b513653f89dc61331301c2be5b1506366d0fdc))
* hiding empty r/c when showing i behaving bad ([823776a](https://github.com/Opus-Perpetuus/flexablelib/commit/823776ae5b1ca9b9210a8cd8337847a79fd5625f))
* index displays incorrectly when hiding empty rows ([6054dda](https://github.com/Opus-Perpetuus/flexablelib/commit/6054ddae743df58907802c1467f8993d937c7df7))
* large missing val. in float col. causes bad alignment ([565d58c](https://github.com/Opus-Perpetuus/flexablelib/commit/565d58c9db550d63d634c1f49c972a7c8beb7b8f))
* missing value was a normal value and was affecting alignment ([a01d4fa](https://github.com/Opus-Perpetuus/flexablelib/commit/a01d4fa1b7dcc03f3ba78f31b9984ba7a7f4d334))
* read_json not closing json ([6702f53](https://github.com/Opus-Perpetuus/flexablelib/commit/6702f5330f11d1f2a70b811e68f9a26447a065f6))
* table with index wasn't auto-wrapping ([23457a5](https://github.com/Opus-Perpetuus/flexablelib/commit/23457a542733a40931f875db76f2a62939ffa93e))
* when displaying index and adding rows table data messes up. ([3c0a724](https://github.com/Opus-Perpetuus/flexablelib/commit/3c0a7245dd09597ac46028bf31a03d37014c0ccc))
* when showing i table data displays incomplete. ([b33ed42](https://github.com/Opus-Perpetuus/flexablelib/commit/b33ed42d064b1875e70357dedc1b2005ba396379))
* wrapping wasn't working ([cf63647](https://github.com/Opus-Perpetuus/flexablelib/commit/cf63647a741dec0867cb702d75d16c3b0301d3e1))
