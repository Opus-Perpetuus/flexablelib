/*
 * C hot paths for drawing terminal frames with flexablelib.
 *
 * A frame of a terminal interface is a few dozen to a few hundred lines, each
 * built from cells that are measured, cut and padded to an exact width, framed
 * by box-drawing borders, and finally compared with the previous frame so only
 * the lines that changed are written. In pure Python every one of those steps
 * walks strings a character at a time; here they run over CPython's string
 * buffers directly.
 *
 * The reference behaviour, and the fallback when this extension is not
 * installed, is flexablelib/_frames.py (which in turn delegates to
 * flexablelib/text_width.py). The two must agree exactly; the test suite
 * checks them against each other on random input.
 */

#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <string.h>

#include "_width_tables.h"
#include "_ascii_table.h"

#define ESC 0x1B
#define BEL 0x07
#define VS16 0xFE0F

#if PY_VERSION_HEX < 0x030A0000
static inline PyObject *
Py_NewRef(PyObject *object)
{
    Py_INCREF(object);
    return object;
}
#endif

static int
in_ranges(const struct width_range *table, size_t count, Py_UCS4 cp)
{
    size_t low = 0, high = count;
    while (low < high) {
        size_t mid = low + (high - low) / 2;
        if (cp < table[mid].start) high = mid;
        else if (cp > table[mid].end) low = mid + 1;
        else return 1;
    }
    return 0;
}

static int
cp_width(Py_UCS4 cp)
{
    if (cp >= 0x20 && cp < 0x7F) return 1;
    if (in_ranges(zero_width_ranges, ZERO_WIDTH_RANGES_COUNT, cp)) return 0;
    if (in_ranges(wide_ranges, WIDE_RANGES_COUNT, cp)) return 2;
    return 1;
}

/*
 * Emoji sequences that draw one glyph.
 *
 * Besides U+FE0F after an emoji, a cluster keeps together a skin-tone
 * modifier (U+1F3FB-U+1F3FF) after an emoji modifier base, the two regional
 * indicators of a flag, and a keycap (U+20E3) after a digit, '#' or '*'.
 * A skin-tone modifier adds no width, and asks for the emoji presentation
 * of a one-column base, so the sequence is two columns.
 *
 * U+FE0F only widens a character with the Unicode Emoji property: after a
 * space or a letter it changes nothing on screen.
 *
 * `emoji_state` describes the last printable cluster, so a sequence cut by
 * an escape sequence can be finished on the other side of it. The rules
 * here must match measured_clusters() and measured_tokens() in
 * flexablelib/text_width.py.
 */
#define KEYCAP 0x20E3

typedef struct {
    int width;       /* width of the last cluster */
    Py_UCS4 base;    /* its first codepoint */
    int selectors;   /* it ends with U+FE0F */
    int modifiers;   /* it ends with a skin-tone modifier */
    int indicators;  /* regional indicators in it */
    int keycap;      /* it ends with U+20E3 */
    int seen;        /* a printable cluster has been seen */
} emoji_state;

static void
emoji_state_init(emoji_state *st)
{
    st->width = 0;
    st->base = 0;
    st->selectors = 0;
    st->modifiers = 0;
    st->indicators = 0;
    st->keycap = 0;
    st->seen = 0;
}

static int
is_skin_tone(Py_UCS4 cp)
{
    return cp >= 0x1F3FB && cp <= 0x1F3FF;
}

static int
is_regional_indicator(Py_UCS4 cp)
{
    return cp >= 0x1F1E6 && cp <= 0x1F1FF;
}

static int
is_keycap_base(Py_UCS4 cp)
{
    return cp == 0x23 || cp == 0x2A || (cp >= 0x30 && cp <= 0x39);
}

static int
is_emoji(Py_UCS4 cp)
{
    return in_ranges(emoji_ranges, EMOJI_RANGES_COUNT, cp);
}

static int
is_modifier_base(Py_UCS4 cp)
{
    return in_ranges(modifier_base_ranges, MODIFIER_BASE_RANGES_COUNT, cp);
}

/*
 * If `cp` continues the last cluster described by `st`, update `st` and
 * return the columns `cp` adds (0, or 1 when it promotes a one-column
 * character). Otherwise return -1 and leave `st` unchanged.
 */
static int
emoji_continue(emoji_state *st, Py_UCS4 cp)
{
    if (!st->seen) {
        return -1;
    }
    if (cp == VS16) {
        int add = 0;
        /* not after a keycap: '1\u20e3\ufe0f' stays as wide as '1\u20e3' */
        if (st->width == 1 && !st->modifiers && !st->keycap && is_emoji(st->base)) {
            add = 1;
            st->width = 2;
        }
        st->selectors = 1;
        return add;
    }
    if (is_skin_tone(cp) && is_modifier_base(st->base)) {
        int add = st->width < 2 ? 2 - st->width : 0;
        st->width = 2;
        st->selectors = 0;
        st->modifiers = 1;
        st->indicators = 0;
        return add;
    }
    if (cp == KEYCAP && is_keycap_base(st->base) && !st->modifiers) {
        st->selectors = 0;
        st->keycap = 1;
        return 0;
    }
    if (is_regional_indicator(cp) && st->indicators == 1 && !st->selectors) {
        st->indicators = 2;
        st->width += 1;
        return 1;
    }
    return -1;
}

/* Record a fresh cluster that starts with `cp` and is `width` columns. */
static void
emoji_start(emoji_state *st, Py_UCS4 cp, int width)
{
    st->width = width;
    st->base = cp;
    st->selectors = 0;
    st->modifiers = is_skin_tone(cp);
    st->indicators = is_regional_indicator(cp) ? 1 : 0;
    st->keycap = cp == KEYCAP;
    st->seen = 1;
}

/*
 * Measure the cluster that starts at `pos` inside one run of text, the way
 * measured_clusters() does: the character, plus the selectors, skin-tone
 * modifiers, keycap or second regional indicator that belong to it. An
 * escape ends the cluster. `*end` is the index after the cluster.
 *
 * The cluster is then reconciled with the state left by what came before
 * (possibly across an escape), as measured_tokens() does, and `st` is
 * updated. Returns the columns the cluster adds.
 */
static int
emoji_cluster(int kind, const void *data, Py_ssize_t length, Py_ssize_t pos,
              emoji_state *st, Py_ssize_t *end)
{
    Py_UCS4 cp = PyUnicode_READ(kind, data, pos);
    Py_UCS4 last = cp;
    Py_ssize_t stop = pos + 1;
    int w = cp_width(cp);
    int selectors = 0, modifiers = 0, keycap = 0;
    int indicators = is_regional_indicator(cp) ? 1 : 0;
    int add;
    int pairs_before = is_regional_indicator(cp) && st->seen
        && st->indicators == 1 && !st->selectors;

    while (stop < length) {
        Py_UCS4 next = PyUnicode_READ(kind, data, stop);
        if (pairs_before && next != VS16) {
            /* the first indicator pairs with the one before an escape;
               the rest of the run is clustered on its own */
            break;
        }
        if (next == VS16) {
            if (w == 1 && !modifiers && !keycap && is_emoji(cp)) {
                w = 2;
            }
            selectors = 1;
        }
        else if (is_skin_tone(next) && is_modifier_base(cp)) {
            if (w < 2) {
                w = 2;
            }
            selectors = 0;
            modifiers = 1;
            indicators = 0;
        }
        else if (next == KEYCAP && is_keycap_base(cp) && !modifiers) {
            selectors = 0;
            keycap = 1;
        }
        else if (is_regional_indicator(next) && indicators == 1 && !selectors) {
            w += 1;
            indicators = 2;
        }
        else {
            break;
        }
        last = next;
        stop++;
    }
    *end = stop;

    add = emoji_continue(st, cp);
    if (add >= 0) {
        if (is_regional_indicator(cp)) {
            /* pairs with the indicator before it: one column, and any
               selector after it adds nothing (the pair is two already) */
            return 1;
        }
        return add;
    }
    emoji_start(st, cp, w);
    st->selectors = last == VS16;
    st->modifiers = is_skin_tone(last);
    st->keycap = keycap;   /* also when selectors follow the keycap */
    st->indicators = indicators;
    return w;
}

/* Length of the escape sequence at `start` (0 when there is none); the same
 * three families, in the same order, as the regex in text_width.py. */
static Py_ssize_t
seq_len(int kind, const void *data, Py_ssize_t length, Py_ssize_t start)
{
    Py_ssize_t pos;
    Py_UCS4 next;
    if (start + 1 >= length) return 0;
    next = PyUnicode_READ(kind, data, start + 1);
    if (next == ']') {
        for (pos = start + 2; pos < length; pos++) {
            Py_UCS4 c = PyUnicode_READ(kind, data, pos);
            if (c == BEL) return pos - start + 1;
            if (c == ESC) {
                if (pos + 1 < length && PyUnicode_READ(kind, data, pos + 1) == '\\')
                    return pos - start + 2;
                break;
            }
        }
        return 2;
    }
    if (next == '[') {
        pos = start + 2;
        while (pos < length) {
            Py_UCS4 c = PyUnicode_READ(kind, data, pos);
            if (c < 0x30 || c > 0x3F) break;
            pos++;
        }
        while (pos < length) {
            Py_UCS4 c = PyUnicode_READ(kind, data, pos);
            if (c < 0x20 || c > 0x2F) break;
            pos++;
        }
        if (pos < length) {
            Py_UCS4 f = PyUnicode_READ(kind, data, pos);
            if (f >= 0x40 && f <= 0x7E) return pos - start + 1;
        }
        return 0;
    }
    if (next >= 0x40 && next <= 0x5F) return 2;
    return 0;
}

static int
unpack(PyObject *o, int *kind, const void **data, Py_ssize_t *length)
{
    if (!PyUnicode_Check(o)) {
        PyErr_Format(PyExc_TypeError, "expected str, got %.100s",
                     Py_TYPE(o)->tp_name);
        return -1;
    }
#if PY_VERSION_HEX < 0x030C0000
    if (PyUnicode_READY(o) < 0) return -1;
#endif
    *kind = PyUnicode_KIND(o);
    *data = PyUnicode_DATA(o);
    *length = PyUnicode_GET_LENGTH(o);
    return 0;
}

static Py_ssize_t
measure(int kind, const void *data, Py_ssize_t length)
{
    Py_ssize_t total = 0, pos = 0;
    emoji_state st;
    emoji_state_init(&st);
    while (pos < length) {
        Py_UCS4 cp = PyUnicode_READ(kind, data, pos);
        int w;
        if (cp == ESC) {
            Py_ssize_t skip = seq_len(kind, data, length, pos);
            if (skip > 0) { pos += skip; continue; }
        }
        w = emoji_continue(&st, cp);
        if (w < 0) {
            w = cp_width(cp);
            emoji_start(&st, cp, w);
        }
        total += w;
        pos++;
    }
    return total;
}

/* A growable UCS4 buffer. */
typedef struct { Py_UCS4 *data; Py_ssize_t len, cap; } buf_t;

static int
buf_init(buf_t *b, Py_ssize_t cap)
{
    b->cap = cap > 16 ? cap : 16;
    b->len = 0;
    b->data = PyMem_New(Py_UCS4, (size_t)b->cap);
    if (!b->data) { PyErr_NoMemory(); return -1; }
    return 0;
}

static int
buf_grow(buf_t *b, Py_ssize_t extra)
{
    if (b->len + extra <= b->cap) return 0;
    while (b->len + extra > b->cap) b->cap *= 2;
    if (!PyMem_Resize(b->data, Py_UCS4, (size_t)b->cap)) {
        PyErr_NoMemory();
        return -1;
    }
    return 0;
}

static int
buf_put(buf_t *b, Py_UCS4 c)
{
    if (buf_grow(b, 1) < 0) return -1;
    b->data[b->len++] = c;
    return 0;
}

static int
buf_put_str(buf_t *b, PyObject *s)
{
    int kind; const void *data; Py_ssize_t n, i;
    if (unpack(s, &kind, &data, &n) < 0) return -1;
    if (buf_grow(b, n) < 0) return -1;
    for (i = 0; i < n; i++) b->data[b->len++] = PyUnicode_READ(kind, data, i);
    return 0;
}

static int
buf_put_ascii(buf_t *b, const char *s)
{
    Py_ssize_t n = (Py_ssize_t)strlen(s), i;
    if (buf_grow(b, n) < 0) return -1;
    for (i = 0; i < n; i++) b->data[b->len++] = (Py_UCS4)(unsigned char)s[i];
    return 0;
}

static int
buf_put_spaces(buf_t *b, Py_ssize_t n)
{
    Py_ssize_t i;
    if (n <= 0) return 0;
    if (buf_grow(b, n) < 0) return -1;
    for (i = 0; i < n; i++) b->data[b->len++] = ' ';
    return 0;
}

static PyObject *
buf_finish(buf_t *b)
{
    PyObject *r = PyUnicode_FromKindAndData(PyUnicode_4BYTE_KIND, b->data, b->len);
    PyMem_Free(b->data);
    b->data = NULL;
    return r;
}

/*
 * Append `text` cut to `budget` columns, then `suffix` (and a reset when an
 * escape was seen), exactly as text_width.truncate_to_width does after its
 * early returns. Clusters are a character plus the emoji selectors after it,
 * counted within one run of text (an escape ends the cluster); a selector
 * after an escape is a one-column cluster when it promotes, as in measure().
 */
static int
cut_into(buf_t *b, int kind, const void *data, Py_ssize_t length,
         Py_ssize_t budget, PyObject *suffix)
{
    Py_ssize_t pos = 0, used = 0;
    int saw = 0;
    emoji_state st;
    emoji_state_init(&st);
    while (pos < length) {
        Py_UCS4 cp = PyUnicode_READ(kind, data, pos);
        Py_ssize_t end;
        int w, k;
        if (cp == ESC) {
            Py_ssize_t skip = seq_len(kind, data, length, pos);
            if (skip > 0) {
                Py_ssize_t i;
                for (i = 0; i < skip; i++)
                    if (buf_put(b, PyUnicode_READ(kind, data, pos + i)) < 0) return -1;
                saw = 1;
                pos += skip;
                continue;
            }
        }
        w = emoji_cluster(kind, data, length, pos, &st, &end);
        if (used + w > budget) {
            if (suffix && buf_put_str(b, suffix) < 0) return -1;
            if (saw && buf_put_ascii(b, "\x1b[0m") < 0) return -1;
            return 0;
        }
        for (k = 0; k < end - pos; k++)
            if (buf_put(b, PyUnicode_READ(kind, data, pos + k)) < 0) return -1;
        used += w;
        pos = end;
    }
    if (suffix && buf_put_str(b, suffix) < 0) return -1;
    if (saw && buf_put_ascii(b, "\x1b[0m") < 0) return -1;
    return 0;
}

static PyObject *
truncate_impl(PyObject *text, Py_ssize_t width, PyObject *suffix)
{
    int kind, skind; const void *data, *sdata; Py_ssize_t length, slen, sw;
    buf_t b;
    if (unpack(text, &kind, &data, &length) < 0) return NULL;
    if (measure(kind, data, length) <= width) return Py_NewRef(text);
    if (unpack(suffix, &skind, &sdata, &slen) < 0) return NULL;
    sw = measure(skind, sdata, slen);
    if (width <= sw) {
        if (width <= 0) return PyUnicode_FromString("");
        if (width == sw) return Py_NewRef(suffix);   /* fits as it is */
        /* as much of the marker as fits, cut by columns (a wide or
           coloured marker must neither overflow nor be split) */
        if (buf_init(&b, slen + 4) < 0) return NULL;
        if (cut_into(&b, skind, sdata, slen, width, NULL) < 0) {
            PyMem_Free(b.data);
            return NULL;
        }
        return buf_finish(&b);
    }
    if (buf_init(&b, length + slen + 4) < 0) return NULL;
    if (cut_into(&b, kind, data, length, width - sw, suffix) < 0) {
        PyMem_Free(b.data);
        return NULL;
    }
    return buf_finish(&b);
}

/* fit_line: cut what overflows (no marker), then pad to exactly `width`. */
static PyObject *
fit_impl(PyObject *text, Py_ssize_t width, char align)
{
    int kind; const void *data; Py_ssize_t length, w, deficit, left;
    buf_t b;
    if (unpack(text, &kind, &data, &length) < 0) return NULL;
    w = measure(kind, data, length);
    if (buf_init(&b, length + (width > 0 ? width : 0) + 4) < 0) return NULL;
    if (w > width && width <= 0) {
        /* no room at all: truncate_to_width returns '' and nothing pads */
        PyMem_Free(b.data);
        return PyUnicode_FromString("");
    }
    if (w > width) {
        PyObject *empty = PyUnicode_FromString("");
        if (!empty) { PyMem_Free(b.data); return NULL; }
        if (cut_into(&b, kind, data, length, width, empty) < 0) {
            Py_DECREF(empty);
            PyMem_Free(b.data);
            return NULL;
        }
        Py_DECREF(empty);
        /* measure what was kept (a wide character may leave one short) */
        w = measure(PyUnicode_4BYTE_KIND, b.data, b.len);
        deficit = width - w;
        if (deficit > 0) {
            /* pad around the cut text: rebuild in place */
            buf_t out;
            Py_ssize_t i;
            if (buf_init(&out, b.len + deficit) < 0) { PyMem_Free(b.data); return NULL; }
            left = align == 'r' ? deficit : (align == 'c' ? deficit / 2 : 0);
            buf_put_spaces(&out, left);
            if (buf_grow(&out, b.len) < 0) { PyMem_Free(b.data); PyMem_Free(out.data); return NULL; }
            for (i = 0; i < b.len; i++) out.data[out.len++] = b.data[i];
            buf_put_spaces(&out, deficit - left);
            PyMem_Free(b.data);
            return buf_finish(&out);
        }
        return buf_finish(&b);
    }
    deficit = width - w;
    if (deficit <= 0) { PyMem_Free(b.data); return Py_NewRef(text); }
    left = align == 'r' ? deficit : (align == 'c' ? deficit / 2 : 0);
    {
        Py_ssize_t i;
        if (buf_put_spaces(&b, left) < 0) { PyMem_Free(b.data); return NULL; }
        if (buf_grow(&b, length) < 0) { PyMem_Free(b.data); return NULL; }
        for (i = 0; i < length; i++) b.data[b.len++] = PyUnicode_READ(kind, data, i);
        if (buf_put_spaces(&b, deficit - left) < 0) { PyMem_Free(b.data); return NULL; }
    }
    return buf_finish(&b);
}

/* Columns [start, start+width) of `text`; see _frames._py_slice_columns. */
static PyObject *
slice_impl(PyObject *text, Py_ssize_t start, Py_ssize_t width)
{
    int kind; const void *data; Py_ssize_t length, pos = 0, col = 0, produced = 0, end;
    int saw = 0;
    emoji_state st;
    buf_t b;
    emoji_state_init(&st);
    if (unpack(text, &kind, &data, &length) < 0) return NULL;
    if (width <= 0) return PyUnicode_FromString("");
    end = start + width;
    if (buf_init(&b, width + 16) < 0) return NULL;
    while (pos < length && col < end) {
        Py_UCS4 cp = PyUnicode_READ(kind, data, pos);
        Py_ssize_t stop, k;
        int w;
        if (cp == ESC) {
            Py_ssize_t skip = seq_len(kind, data, length, pos);
            if (skip > 0) {
                for (k = 0; k < skip; k++)
                    if (buf_put(&b, PyUnicode_READ(kind, data, pos + k)) < 0) goto fail;
                saw = 1;
                pos += skip;
                continue;
            }
        }
        w = emoji_cluster(kind, data, length, pos, &st, &stop);
        if (col >= start) {
            if (col + w <= end) {
                for (k = pos; k < stop; k++)
                    if (buf_put(&b, PyUnicode_READ(kind, data, k)) < 0) goto fail;
                produced += w;
            } else {
                if (buf_put_spaces(&b, end - col) < 0) goto fail;
                produced += end - col;
            }
        } else if (col + w > start) {
            Py_ssize_t n = (col + w < end ? col + w : end) - start;
            if (buf_put_spaces(&b, n) < 0) goto fail;
            produced += n;
        }
        col += w;
        pos = stop;
    }
    if (produced < width && buf_put_spaces(&b, width - produced) < 0) goto fail;
    if (saw && buf_put_ascii(&b, "\x1b[0m") < 0) goto fail;
    return buf_finish(&b);
fail:
    PyMem_Free(b.data);
    return NULL;
}

/* ---------------------------------------------------------------- API */

static PyObject *
py_slice_columns(PyObject *m, PyObject *args)
{
    PyObject *text;
    Py_ssize_t start, width;
    (void)m;
    if (!PyArg_ParseTuple(args, "Onn", &text, &start, &width)) return NULL;
    return slice_impl(text, start, width);
}

static PyObject *
py_visible_width(PyObject *m, PyObject *arg)
{
    int kind; const void *data; Py_ssize_t length;
    (void)m;
    if (unpack(arg, &kind, &data, &length) < 0) return NULL;
    return PyLong_FromSsize_t(measure(kind, data, length));
}

static PyObject *
py_strip_ansi(PyObject *m, PyObject *arg)
{
    int kind; const void *data; Py_ssize_t length, pos;
    buf_t b;
    (void)m;
    if (unpack(arg, &kind, &data, &length) < 0) return NULL;
    for (pos = 0; pos < length; pos++)
        if (PyUnicode_READ(kind, data, pos) == ESC) break;
    if (pos == length) return Py_NewRef(arg);
    if (buf_init(&b, length) < 0) return NULL;
    pos = 0;
    while (pos < length) {
        Py_UCS4 cp = PyUnicode_READ(kind, data, pos);
        if (cp == ESC) {
            Py_ssize_t skip = seq_len(kind, data, length, pos);
            if (skip > 0) { pos += skip; continue; }
        }
        b.data[b.len++] = cp;
        pos++;
    }
    return buf_finish(&b);
}

static PyObject *
py_widths_of(PyObject *m, PyObject *seq)
{
    PyObject *fast, *result;
    Py_ssize_t n, i;
    (void)m;
    fast = PySequence_Fast(seq, "expected an iterable of str");
    if (!fast) return NULL;
    n = PySequence_Fast_GET_SIZE(fast);
    result = PyList_New(n);
    if (!result) { Py_DECREF(fast); return NULL; }
    for (i = 0; i < n; i++) {
        int kind; const void *data; Py_ssize_t length;
        PyObject *v;
        if (unpack(PySequence_Fast_GET_ITEM(fast, i), &kind, &data, &length) < 0) {
            Py_DECREF(result); Py_DECREF(fast); return NULL;
        }
        v = PyLong_FromSsize_t(measure(kind, data, length));
        if (!v) { Py_DECREF(result); Py_DECREF(fast); return NULL; }
        PyList_SET_ITEM(result, i, v);
    }
    Py_DECREF(fast);
    return result;
}

static PyObject *
py_truncate(PyObject *m, PyObject *args)
{
    PyObject *text, *suffix = NULL, *r;
    Py_ssize_t width;
    (void)m;
    if (!PyArg_ParseTuple(args, "On|O", &text, &width, &suffix)) return NULL;
    if (suffix == NULL) {
        suffix = PyUnicode_FromString("...");
        if (!suffix) return NULL;
        r = truncate_impl(text, width, suffix);
        Py_DECREF(suffix);
        return r;
    }
    return truncate_impl(text, width, suffix);
}

static char
align_char(const char *align)
{
    if (align[0] == 'r') return 'r';
    if (align[0] == 'c') return 'c';
    return 'l';
}

static PyObject *
py_fit_line(PyObject *m, PyObject *args)
{
    PyObject *text;
    Py_ssize_t width;
    const char *align = "l";
    (void)m;
    if (!PyArg_ParseTuple(args, "On|s", &text, &width, &align)) return NULL;
    return fit_impl(text, width, align_char(align));
}

static PyObject *
py_fit_lines(PyObject *m, PyObject *args)
{
    PyObject *seq, *fast, *result;
    Py_ssize_t width, n, i;
    const char *align = "l";
    char a;
    (void)m;
    if (!PyArg_ParseTuple(args, "On|s", &seq, &width, &align)) return NULL;
    a = align_char(align);
    fast = PySequence_Fast(seq, "expected an iterable of str");
    if (!fast) return NULL;
    n = PySequence_Fast_GET_SIZE(fast);
    result = PyList_New(n);
    if (!result) { Py_DECREF(fast); return NULL; }
    for (i = 0; i < n; i++) {
        PyObject *v = fit_impl(PySequence_Fast_GET_ITEM(fast, i), width, a);
        if (!v) { Py_DECREF(result); Py_DECREF(fast); return NULL; }
        PyList_SET_ITEM(result, i, v);
    }
    Py_DECREF(fast);
    return result;
}

/*
 * border_grid(width, height, horiz, vert, glyphs) -> list of str
 *
 * `horiz[y*width + x]` is non-zero when a border runs from (x, y) to (x+1, y);
 * `vert[y*width + x]` when one runs from (x, y) to (x, y+1). `glyphs` holds the
 * 11 box glyphs (h, v, tl, tr, bl, br, lt, rt, tt, bt, x). Each point gets the
 * glyph for the arms that meet there; points with none are spaces.
 */
static PyObject *
py_border_grid(PyObject *m, PyObject *args)
{
    Py_ssize_t W, H, x, y;
    Py_buffer hb, vb;
    PyObject *glyph_seq, *gfast, *result;
    Py_UCS4 g[11];
    int i;
    /* index into g by (up, down, left, right) */
    static const signed char table[16] = {
        /* u d l r */
        -1, /* 0000 */ 0, /* 0001 r */ 0, /* 0010 l */ 0, /* 0011 lr */
        1,  /* 0100 d */ 2, /* 0101 dr tl */ 3, /* 0110 dl tr */ 8, /* 0111 dlr tt */
        1,  /* 1000 u */ 4, /* 1001 ur bl */ 5, /* 1010 ul br */ 9, /* 1011 ulr bt */
        1,  /* 1100 ud */ 6, /* 1101 udr lt */ 7, /* 1110 udl rt */ 10 /* 1111 x */
    };
    (void)m;
    if (!PyArg_ParseTuple(args, "nny*y*O", &W, &H, &hb, &vb, &glyph_seq)) return NULL;
    if (W < 0 || H < 0 || hb.len < W * H || vb.len < W * H) {
        PyBuffer_Release(&hb); PyBuffer_Release(&vb);
        PyErr_SetString(PyExc_ValueError, "edge buffers must hold width*height bytes");
        return NULL;
    }
    gfast = PySequence_Fast(glyph_seq, "glyphs must be a sequence of 11 str");
    if (!gfast || PySequence_Fast_GET_SIZE(gfast) != 11) {
        Py_XDECREF(gfast); PyBuffer_Release(&hb); PyBuffer_Release(&vb);
        if (!PyErr_Occurred())
            PyErr_SetString(PyExc_ValueError, "glyphs must hold 11 strings");
        return NULL;
    }
    for (i = 0; i < 11; i++) {
        PyObject *s = PySequence_Fast_GET_ITEM(gfast, i);
        int kind; const void *data; Py_ssize_t n;
        if (unpack(s, &kind, &data, &n) < 0 || n != 1) {
            Py_DECREF(gfast); PyBuffer_Release(&hb); PyBuffer_Release(&vb);
            if (!PyErr_Occurred())
                PyErr_SetString(PyExc_ValueError, "each glyph must be one character");
            return NULL;
        }
        g[i] = PyUnicode_READ(kind, data, 0);
    }
    Py_DECREF(gfast);
    result = PyList_New(H);
    if (!result) { PyBuffer_Release(&hb); PyBuffer_Release(&vb); return NULL; }
    {
        const unsigned char *h = (const unsigned char *)hb.buf;
        const unsigned char *v = (const unsigned char *)vb.buf;
        Py_UCS4 *line = PyMem_New(Py_UCS4, (size_t)(W > 0 ? W : 1));
        if (!line) {
            Py_DECREF(result); PyBuffer_Release(&hb); PyBuffer_Release(&vb);
            return PyErr_NoMemory();
        }
        for (y = 0; y < H; y++) {
            PyObject *s;
            for (x = 0; x < W; x++) {
                int left = x > 0 && h[y * W + x - 1];
                int right = h[y * W + x] != 0;
                int up = y > 0 && v[(y - 1) * W + x];
                int down = v[y * W + x] != 0;
                int key = (up << 3) | (down << 2) | (left << 1) | right;
                line[x] = table[key] < 0 ? ' ' : g[(int)table[key]];
            }
            s = PyUnicode_FromKindAndData(PyUnicode_4BYTE_KIND, line, W);
            if (!s) {
                PyMem_Free(line); Py_DECREF(result);
                PyBuffer_Release(&hb); PyBuffer_Release(&vb);
                return NULL;
            }
            PyList_SET_ITEM(result, y, s);
        }
        PyMem_Free(line);
    }
    PyBuffer_Release(&hb);
    PyBuffer_Release(&vb);
    return result;
}

/* changed_lines(old, new) -> indices of `new` that differ from `old`. */
static PyObject *
py_changed_lines(PyObject *m, PyObject *args)
{
    PyObject *old, *new_, *of, *nf, *result;
    Py_ssize_t no, nn, i;
    (void)m;
    if (!PyArg_ParseTuple(args, "OO", &old, &new_)) return NULL;
    of = PySequence_Fast(old, "old must be a sequence of str");
    if (!of) return NULL;
    nf = PySequence_Fast(new_, "new must be a sequence of str");
    if (!nf) { Py_DECREF(of); return NULL; }
    no = PySequence_Fast_GET_SIZE(of);
    nn = PySequence_Fast_GET_SIZE(nf);
    result = PyList_New(0);
    if (!result) goto fail;
    for (i = 0; i < nn; i++) {
        int same = 0;
        if (i < no) {
            same = PyUnicode_Compare(PySequence_Fast_GET_ITEM(of, i),
                                     PySequence_Fast_GET_ITEM(nf, i)) == 0;
            if (PyErr_Occurred()) goto fail;
        }
        if (!same) {
            PyObject *v = PyLong_FromSsize_t(i);
            if (!v || PyList_Append(result, v) < 0) { Py_XDECREF(v); goto fail; }
            Py_DECREF(v);
        }
    }
    Py_DECREF(of); Py_DECREF(nf);
    return result;
fail:
    Py_XDECREF(result); Py_DECREF(of); Py_DECREF(nf);
    return NULL;
}

/*
 * render_diff(old, new) -> str
 *
 * The bytes to turn a screen showing `old` into `new`: for each changed line
 * a cursor move to its row, the line, and a clear-to-end-of-line; when `new`
 * is shorter, a clear below its last line.
 */
static PyObject *
py_render_diff(PyObject *m, PyObject *args)
{
    PyObject *old, *new_, *of, *nf;
    Py_ssize_t no, nn, i;
    buf_t b;
    char move[48];
    (void)m;
    if (!PyArg_ParseTuple(args, "OO", &old, &new_)) return NULL;
    of = PySequence_Fast(old, "old must be a sequence of str");
    if (!of) return NULL;
    nf = PySequence_Fast(new_, "new must be a sequence of str");
    if (!nf) { Py_DECREF(of); return NULL; }
    no = PySequence_Fast_GET_SIZE(of);
    nn = PySequence_Fast_GET_SIZE(nf);
    if (buf_init(&b, 256) < 0) { Py_DECREF(of); Py_DECREF(nf); return NULL; }
    for (i = 0; i < nn; i++) {
        PyObject *line = PySequence_Fast_GET_ITEM(nf, i);
        if (i < no) {
            int cmp = PyUnicode_Compare(PySequence_Fast_GET_ITEM(of, i), line);
            if (PyErr_Occurred()) goto fail;
            if (cmp == 0) continue;
        }
        PyOS_snprintf(move, sizeof(move), "\x1b[%zd;1H", i + 1);
        if (buf_put_ascii(&b, move) < 0 || buf_put_str(&b, line) < 0 ||
            buf_put_ascii(&b, "\x1b[K") < 0) goto fail;
    }
    if (nn < no) {
        PyOS_snprintf(move, sizeof(move), "\x1b[%zd;1H\x1b[J", nn + 1);
        if (buf_put_ascii(&b, move) < 0) goto fail;
    }
    Py_DECREF(of); Py_DECREF(nf);
    return buf_finish(&b);
fail:
    PyMem_Free(b.data); Py_DECREF(of); Py_DECREF(nf);
    return NULL;
}

/* ------------------------------------------------------------------------
 * ascii_fold(text) -> str
 *
 * Every symbol of flexablelib._frames.ASCII_FOLD replaced by its one-column
 * ASCII stand-in; braille cells become ' ', '.', ':' or '#' by dot count.
 */
static int
fold_cp(Py_UCS4 cp)
{
    size_t low = 0, high = ASCII_FOLD_COUNT;
    if (cp < 0x80) return 0;
    if (cp >= 0x2800 && cp <= 0x28FF) {
        unsigned bits = (unsigned)(cp - 0x2800);
        int dots = 0;
        while (bits) { dots += (int)(bits & 1u); bits >>= 1; }
        return dots == 0 ? ' ' : dots <= 2 ? '.' : dots <= 5 ? ':' : '#';
    }
    while (low < high) {
        size_t mid = low + (high - low) / 2;
        if (cp < ascii_fold_table[mid].cp) high = mid;
        else if (cp > ascii_fold_table[mid].cp) low = mid + 1;
        else return (unsigned char)ascii_fold_table[mid].ch;
    }
    return 0;
}

static PyObject *
py_ascii_fold(PyObject *m, PyObject *text)
{
    int kind, okind;
    const void *data;
    void *odata;
    Py_ssize_t length, i;
    Py_UCS4 maxchar = 0;
    int changed = 0;
    PyObject *out;
    (void)m;
    if (unpack(text, &kind, &data, &length) < 0) return NULL;
    if (PyUnicode_IS_ASCII(text)) return Py_NewRef(text);
    for (i = 0; i < length; i++) {
        Py_UCS4 cp = PyUnicode_READ(kind, data, i);
        int c = fold_cp(cp);
        if (c) { changed = 1; cp = (Py_UCS4)c; }
        if (cp > maxchar) maxchar = cp;
    }
    if (!changed) return Py_NewRef(text);
    out = PyUnicode_New(length, maxchar);
    if (!out) return NULL;
    okind = PyUnicode_KIND(out);
    odata = PyUnicode_DATA(out);
    for (i = 0; i < length; i++) {
        Py_UCS4 cp = PyUnicode_READ(kind, data, i);
        int c = fold_cp(cp);
        PyUnicode_WRITE(okind, odata, i, c ? (Py_UCS4)c : cp);
    }
    return out;
}

/* ------------------------------------------------------------------------
 * extract_marks(lines) -> (clean_lines, regions)
 *
 * Removes the zero-width hit-region marks (ESC ] 8970 ; id BEL opens,
 * ESC ] 8970 ; BEL closes) and reports (id, row, x0, x1, depth) per span.
 */
static Py_ssize_t
measure_range(int kind, const void *data, Py_ssize_t start, Py_ssize_t end)
{
    Py_ssize_t total = 0, pos = start;
    emoji_state st;
    emoji_state_init(&st);
    while (pos < end) {
        Py_UCS4 cp = PyUnicode_READ(kind, data, pos);
        int w;
        if (cp == ESC) {
            Py_ssize_t skip = seq_len(kind, data, end, pos);
            if (skip > 0) { pos += skip; continue; }
        }
        w = emoji_continue(&st, cp);
        if (w < 0) {
            w = cp_width(cp);
            emoji_start(&st, cp, w);
        }
        total += w;
        pos++;
    }
    return total;
}

static int
is_mark(int kind, const void *data, Py_ssize_t length, Py_ssize_t pos)
{
    static const char tag[] = "\x1b]8970;";
    Py_ssize_t k;
    if (pos + 7 > length) return 0;
    for (k = 0; k < 7; k++)
        if (PyUnicode_READ(kind, data, pos + k) != (Py_UCS4)(unsigned char)tag[k])
            return 0;
    return 1;
}

#define MARK_DEPTH 64

static int
add_region(PyObject *regions, long ident, Py_ssize_t row, Py_ssize_t x0,
           Py_ssize_t x1, Py_ssize_t depth)
{
    PyObject *t = Py_BuildValue("(lnnnn)", ident, row, x0, x1, depth);
    int rc;
    if (!t) return -1;
    rc = PyList_Append(regions, t);
    Py_DECREF(t);
    return rc;
}

static PyObject *
py_extract_marks(PyObject *m, PyObject *arg)
{
    PyObject *seq, *out = NULL, *regions = NULL, *result = NULL;
    Py_ssize_t n, row;
    long ids[MARK_DEPTH];
    Py_ssize_t starts[MARK_DEPTH];
    (void)m;
    seq = PySequence_Fast(arg, "lines must be a sequence of str");
    if (!seq) return NULL;
    n = PySequence_Fast_GET_SIZE(seq);
    out = PyList_New(n);
    regions = PyList_New(0);
    if (!out || !regions) goto done;
    for (row = 0; row < n; row++) {
        PyObject *line = PySequence_Fast_GET_ITEM(seq, row);
        PyObject *parts = NULL, *joined, *empty;
        int kind;
        const void *data;
        Py_ssize_t length, pos = 0, k, col = 0, depth = 0, overflow = 0;
        int found = 0;
        if (unpack(line, &kind, &data, &length) < 0) goto done;
        for (k = 0; k < length; k++) {
            if (PyUnicode_READ(kind, data, k) == ESC &&
                is_mark(kind, data, length, k)) { found = 1; break; }
        }
        if (!found) {
            PyList_SET_ITEM(out, row, Py_NewRef(line));
            continue;
        }
        parts = PyList_New(0);
        if (!parts) goto done;
        for (;;) {
            Py_ssize_t mk = -1, end = -1, q;
            PyObject *seg;
            for (k = pos; k < length; k++) {
                if (PyUnicode_READ(kind, data, k) == ESC &&
                    is_mark(kind, data, length, k)) { mk = k; break; }
            }
            q = mk < 0 ? length : mk;
            seg = PyUnicode_Substring(line, pos, q);
            if (!seg || PyList_Append(parts, seg) < 0) {
                Py_XDECREF(seg); Py_DECREF(parts); goto done;
            }
            Py_DECREF(seg);
            col += measure_range(kind, data, pos, q);
            if (mk < 0) break;
            for (k = mk; k < length; k++) {
                if (PyUnicode_READ(kind, data, k) == BEL) { end = k; break; }
            }
            if (end < 0) break;
            {
                Py_ssize_t a = mk + 7, len = end - a;
                int digits = len > 0 && len <= 9;
                long ident = 0;
                for (k = a; digits && k < end; k++) {
                    Py_UCS4 c = PyUnicode_READ(kind, data, k);
                    if (c < '0' || c > '9') digits = 0;
                    else ident = ident * 10 + (long)(c - '0');
                }
                if (digits) {
                    if (depth < MARK_DEPTH) {
                        ids[depth] = ident;
                        starts[depth] = col;
                        depth++;
                    } else {
                        overflow++;
                    }
                } else if (len == 0) {
                    if (overflow) {
                        overflow--;
                    } else if (depth > 0) {
                        depth--;
                        if (add_region(regions, ids[depth], row, starts[depth],
                                       col, depth) < 0) {
                            Py_DECREF(parts); goto done;
                        }
                    }
                }
            }
            pos = end + 1;
        }
        while (depth > 0) {
            depth--;
            if (add_region(regions, ids[depth], row, starts[depth], col,
                           depth) < 0) {
                Py_DECREF(parts); goto done;
            }
        }
        empty = PyUnicode_New(0, 0);
        if (!empty) { Py_DECREF(parts); goto done; }
        joined = PyUnicode_Join(empty, parts);
        Py_DECREF(empty);
        Py_DECREF(parts);
        if (!joined) goto done;
        PyList_SET_ITEM(out, row, joined);
    }
    result = PyTuple_Pack(2, out, regions);
done:
    Py_XDECREF(out);
    Py_XDECREF(regions);
    Py_DECREF(seq);
    return result;
}

static PyMethodDef methods[] = {
    {"visible_width", py_visible_width, METH_O, "Visible terminal columns of a string."},
    {"strip_ansi", py_strip_ansi, METH_O, "The string without ANSI escapes."},
    {"widths_of", py_widths_of, METH_O, "Visible width of every string."},
    {"truncate", py_truncate, METH_VARARGS, "truncate(text, width, suffix='...')"},
    {"fit_line", py_fit_line, METH_VARARGS, "fit_line(text, width, align='l')"},
    {"fit_lines", py_fit_lines, METH_VARARGS, "fit_lines(lines, width, align='l')"},
    {"slice_columns", py_slice_columns, METH_VARARGS,
     "slice_columns(text, start, width) -> exactly width columns"},
    {"border_grid", py_border_grid, METH_VARARGS,
     "border_grid(width, height, horiz, vert, glyphs) -> list of str"},
    {"changed_lines", py_changed_lines, METH_VARARGS, "changed_lines(old, new)"},
    {"render_diff", py_render_diff, METH_VARARGS, "render_diff(old, new) -> str"},
    {"ascii_fold", py_ascii_fold, METH_O, "ascii_fold(text) -> str"},
    {"extract_marks", py_extract_marks, METH_O,
     "extract_marks(lines) -> (clean_lines, regions)"},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT, "flexablelib_speedups._frames",
    "C frame primitives for flexablelib (optional; see flexablelib._frames).",
    -1, methods, NULL, NULL, NULL, NULL
};

PyMODINIT_FUNC
PyInit__frames(void)
{
    return PyModule_Create(&module);
}
