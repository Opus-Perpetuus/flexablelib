""" CELL WRAPPING AND ADJUSTMENT """

from .fast import pad_to_width, visible_width
from .text_width import expand_tabs
from .utils import is_some_instance
from .options import FLT_FILTER, INT_FILTER

from typing import Any, List, Tuple, Union

# Columns a tab advances to. Eight is what `str.expandtabs` and every
# terminal default to.
TAB_SIZE = 8

LEFT_SIDE_WIDTH_I = 0
POINT_WIDTH_I = 1
RIGHT_SIDE_WIDTH_I = -1
LEFT_SIDE_I = 0
RIGHT_SIDE_I = 1

def _add_cell_spacing(cell: Union[str, Union[List[str], Tuple[str]]], 
                      left: int, 
                      right: int, 
                      placeholder_size: int = 0,
                      fill_char: str = ' '
                     ) -> Union[str, Tuple[str]]:
    """
    Add spacing to a cell (string).
    
    Examples::
    
        _add_cell_spacing('a', 1, 3, 0) -> ' a   '
        _add_cell_spacing('', 1, 3, 1)  -> '     '
        _add_cell_spacing(['a', 'b'], 1, 3, 0) -> (' a   ', ' b   ')
        _add_cell_spacing('', 1, 3, 0)  -> '    '
    """
    left = fill_char * left  # Space for the left
    right = fill_char * right  # Space for the right
    
    # Creates a string of the desired size
    # to be a placeholder when an empty string is received
    # in the cell parameter.
    diff = fill_char * placeholder_size  

    # Check if the cell is a wrapped cell (list or tuple):
    if is_some_instance(cell, tuple, list):
        # If it is, add the spacing to each part of the cell.
        spaced = list(map(str, cell))  # Convert to strings to prevent errors.
        for part_i, cell_part in enumerate(spaced):
            # Add the spacing to the cell part.
            # FIX should consider the cell_part length
            if placeholder_size != 0 and part_i != 0: 
                spaced[part_i] = ''.join([left, diff, right])
            else:
                spaced[part_i] = ''.join([left, cell_part, right])
    else:
        # If it is not, add the spacing to the cell.
        # FIX should consider the cell length
        cell_text = str(cell)
        if placeholder_size != 0:
            spaced = ''.join([left, diff, right])
        else:
            spaced = ''.join([left, cell_text, right])

    return spaced

def _center_cell(cell: Union[str, Union[List[str], Tuple[str]]], 
                 cell_length: int, 
                 fill_char: str = ' '
                ) -> Union[str, Tuple[str]]:
    """
    Center a cell. Pads by visible width, so ANSI escape sequences and
    double-width characters are measured correctly. Can also center
    wrapped cells (lists or tuples).
    
    Examples::
    
        _center_cell('a', 3, '-') -> '-a-'
        _center_cell(['a', 'b'], 3, '-') -> ('-a- ', '-b-')
    """
    # Check if the cell is a wrapped cell (list or tuple):
    if is_some_instance(cell, tuple, list):
        # If it is, center each part of the cell.
        centered = list(map(str, cell))  # Convert to strings to prevent errors.
        for part_i, cell_part in enumerate(centered):
            # Center the cell part.
            centered[part_i] = pad_to_width(cell_part, cell_length, 'c', fill_char)
        centered = tuple(centered)
    else:
        # If it is not, center the cell.
        centered = pad_to_width(str(cell), cell_length, 'c', fill_char)

    return centered


def _ljust_cell(cell: Union[str, Union[List[str], Tuple[str]]],
                cell_length: int, 
                fill_char: str = ' '
               ) -> Union[str, Tuple[str]]:
    """
    Aligns a cell to the left, padding by visible width. Can also 
    align wrapped cells (lists or tuples).
    
    Examples::
    
        _ljust_cell('a', 3, '-') -> 'a--'
        _ljust_cell(['a', 'b'], 3, '-') -> ('a--', 'b--')
    """
    # Check if the cell is a wrapped cell (list or tuple):
    if is_some_instance(cell, list, tuple):
        # If it is, align each part of the cell.
        left_adjusted = list(map(str, cell)) # Convert to strings to prevent errors.
        for part_i, cell_part in enumerate(left_adjusted):
            # Align the cell part to the left.
            left_adjusted[part_i] = pad_to_width(cell_part, cell_length, 'l', fill_char)
        left_adjusted = tuple(left_adjusted)
    else:
        # If it is not, align the cell to the left.
        left_adjusted = pad_to_width(str(cell), cell_length, 'l', fill_char)

    return left_adjusted


def _rjust_cell(cell: Union[str, Union[List[str], Tuple[str]]],
                cell_length: int, 
                fill_char: str = ' '
               )-> Union[str, Tuple[str]]:
    """
    Aligns a cell to the right, padding by visible width. Can also 
    align wrapped cells (lists or tuples).
      
    Examples::

        _rjust_cell('a', 3, '-') -> '--a'
        _rjust_cell(['a', 'b'], 3, '-') -> ('--a', '--b')
    """
    # Check if the cell is a wrapped cell (list or tuple):
    if is_some_instance(cell, list, tuple):
        # If it is, align each part of the cell.
        right_adjusted = list(map(str, cell)) # Convert to strings to prevent errors.
        for part_i, cell_part in enumerate(right_adjusted):
            # Align the cell part to the right.
            right_adjusted[part_i] = pad_to_width(cell_part, cell_length, 'r', fill_char)
        right_adjusted = tuple(right_adjusted)
    else:
        # If it is not, align the cell to the right.
        right_adjusted = pad_to_width(str(cell), cell_length, 'r', fill_char)

    return right_adjusted


def fljust(string: str,
           sides_widths: Union[List[int], Tuple[int, int]], 
           fill_char: str=' ') -> str:
    """
    Align a float number according to the sides widths. The purpose is
    to send various float numbers to align them by the points.
    The number must always have a decimal point.
    
    Examples::

        fljust('1.23', [3, 5], '-')   
        fljust('1.2', [3, 5], '-')    
        fljust('.00321', [3, 5], '-')
        
    Results in::
    
        '--1.23---'
        '--1.2----'
        '---.00321'
    """
    # Split at the point. ``partition`` rather than ``split`` because a
    # number may not have one at all -- 1e+16 is a float and has no point,
    # and indexing the second half of a one-element list raised IndexError.
    left_string, point, right_string = string.partition('.')

    left_width = sides_widths[LEFT_SIDE_WIDTH_I]
    right_width = sides_widths[RIGHT_SIDE_WIDTH_I]

    # Align the left part to the right.
    left = pad_to_width(left_string, left_width, 'r', fill_char)

    # Align the right part to the left.
    right = pad_to_width(right_string, right_width, 'l', fill_char)

    # A number with no point leaves the point's own column blank, so it is
    # still exactly as wide as the ones that have one. When no number in the
    # column has a point (a column of exponentials such as ``1e+20``) that
    # column is zero wide, and padding it anyway made the cell one character
    # wider than the column and pushed the right border out.
    if not point:
        point_width = (sides_widths[POINT_WIDTH_I]
                       if len(sides_widths) > 2 else 1)
        point = fill_char * point_width
    return ''.join([left, point, right])


def __fill_to(aligned: str, cell_length: int, fill_char: str) -> str:
    """
    Right-align a decimal-aligned block within a wider column.

    The block is exactly as wide as the column's widest number. When the
    column is wider than that -- a ``column_min_width``, a long header, or
    a text cell such as ``None`` -- the numbers came out short and the row
    border moved left. Padding every block on the left by the same amount
    keeps the decimal points on one axis.
    """
    if visible_width(aligned) < cell_length:
        return pad_to_width(aligned, cell_length, 'r', fill_char)
    return aligned


def __fljust_part(cell_part: Any, 
                  cell_length: int, 
                  float_column_sizes: Union[List[int], Tuple[int, int, int]], 
                  fill_char: str = ' '
                 ) -> str:
    """
    This will align a cell part.
    If it has a point, it will be aligned as a float with ``fljust()``.
    Int numbers are also aligned with the int part of the floats, but
    using ``_add_cell_spacing()``.
    Any other element (nor float nor int) is right-aligned by visible width
    
    Examples::

        __fljust_part('1.23', 9, [3, 1, 5], '-')   
        __fljust_part('1.2', 9, [3, 1, 5], '-')    
        __fljust_part('.00321', 9, [3, 1, 5], '-') 
        __fljust_part('5', 9, [3, 1, 5], '-')      
        __fljust_part('?', 9, [3, 1, 5], '-')
        
    Results in::
    
        '--1.23---'
        '--1.2----'
        '---.00321'
        '--5------'
        '--------?'      
    
    """
    # Convert to string because anything could come. 
    str_cell = str(cell_part) 
    
    # Check if the cell part is a float or an int.
    is_float_number = FLT_FILTER(
        str_cell
    ) is not None
    is_int_number = INT_FILTER(
        str_cell
    ) is not None
    
    # If it is a float, align it as a float.
    if is_float_number:
        return __fill_to(fljust(
            str_cell, 
            float_column_sizes, 
            fill_char
        ), cell_length, fill_char)
    
    # If it is an int, align it as an int.
    # Will be aligned to the int part of the float.
    if is_int_number:
        cell_len = visible_width(str_cell)
        
        # Get the left and right sides widths, subtracting
        # the length of the int part to the left and adding
        # the len of the point to the right.
        #
        # Explanation:
        # '--1.2----'   Having these floats aligned.
        # '---.00321'   
        # '--5------'   If an int is going to be aligned with the same sizes:
        #  ---              left width of 3
        #     -             dot width of 1
        #      ------       right width of 5
        #               Will do the following:
        #  --               1. Subtract its width of the left.
        #     -------       2. Adding the width of the dot to the right.
        #  --5-------       3. add those two spaces to the left and right.
        
        # Get the left and right sides widths.
        left_width = float_column_sizes[LEFT_SIDE_WIDTH_I]
        right_width = float_column_sizes[RIGHT_SIDE_WIDTH_I]
        
        # Subtract the length of the int part to the left.
        fixed_left_width = left_width - cell_len
        
        # Add the len of the point to the right.
        fixed_right_width = right_width + float_column_sizes[POINT_WIDTH_I]
        
        # Add the spaces to the left and right.
        return __fill_to(_add_cell_spacing(
            str_cell,
            fixed_left_width,
            fixed_right_width,
            0,
            fill_char
        ), cell_length, fill_char)
        
    # If it is not a float nor an int, align it to the right.
    else:
        return pad_to_width(
            str_cell, cell_length, 'r', fill_char
        )


def _fljust_cell(cell: Union[str, Union[List[str], Tuple[str]]], 
                 cell_length: int, 
                 float_column_sizes: Union[List[int], Tuple[int, int, int]],
                 fill_char: str = ' ', 
                 ) -> Union[str, Union[List[str], Tuple[str]]]:
    """
    Examples::
        
        _fljust_cell('1.23', 9, [3, 1, 5], '-')               
        _fljust_cell('1.2', 9, [3, 1, 5], '-')                
        _fljust_cell('.00321', 9, [3, 1, 5], '-')             
        _fljust_cell('5', 9, [3, 1, 5], '-')                  
        _fljust_cell(['Nothing', 'here'], 9, [3, 1, 5], '-')

    will result in::
        
        '--1.23---'
        '--1.2----'
        '---.00321'
        '--5------'
        ('--Nothing', 
         '-----here') 
  
    """
    # If it is a wrapped cell (list or tuple), align each part.
    if is_some_instance(cell, list, tuple):
        float_adjusted = list(map(str, cell))  # Convert to string.
        for part_i, cell_part in enumerate(float_adjusted):
            float_adjusted[part_i] = __fljust_part(
                cell_part,
                cell_length,
                float_column_sizes,
                fill_char
            )
        float_adjusted = tuple(float_adjusted)
        
    # If it is not a wrapped cell, align it.
    else:
        float_adjusted = __fljust_part(
            cell,
            cell_length,
            float_column_sizes,
            fill_char
        )
            
    return float_adjusted


def _zip_wrapped_rows(wrapped_headers: Union[list, tuple], 
                      wrapped_rows: Union[list, tuple]
                     ) -> Tuple[tuple, tuple]:
    """
    Will zip a wrapped row and convert it to a wrapped column.
    
    A wrapped row looks like this::

    [['Wrapped', 'Looking']['row', 'good']]
    
    In order to put in a column, it needs to be paired with
    it's respective part of the consequent sub-rows, so 0
    goes with 0, 1 goes with 1, 2 goes with 2, etc.

    >>>    0          1          0      1
    >>> [['Wrapped', 'Looking']['row', 'good']]
    
    The zip function does exactly that::

        tuple(zip(*[['Wrapped', 'Looking']['row', 'good']]))
    
    results in::

        (('Wrapped', 'row'), ('Looking', 'good'))
    
    But it's also necessary to consider that the intention is to 
    convert a row in a column, so the process must be done twice:
    one for the wrapped cells, and one for all the rows::
    
        _zip_wrapped_rows([
            [['Data'   , 'In a row']],   # Not wrapped.
            [['Wrapped', 'Looking']      # Wrapped.
            ['row'    , 'good'   ]],
            [['More'   , 'data'   ]],    # Not wrapped.
        ])              
                        
    results in::

        (
            ('Data', ('Wrapped', 'row'), 'More'),
            ('In a row', ('Looking', 'good'), 'data'),
        )
    """
    zipped_wrapped_cells = []
    for column_i, column in enumerate(wrapped_rows):
        # If there's any wrapped cells, here is where they are zipped.
        zipped_wrapped_cells.append(__zip_sub_rows(column))
    # Now, the rows are zipped to be converted to columns.
    zipped_rows = tuple(zip(*zipped_wrapped_cells))
    # The headers are zipped to be converted to columns (in case
    # of a wrapped header).
    zipped_headers = __zip_sub_rows(wrapped_headers)

    if not zipped_rows:
        # A table with columns but no rows at all still has to hand back one
        # (empty) column per header. Transposing nothing yields nothing, and
        # the caller then indexed past the end of it -- a table with headers
        # and no data raised IndexError rather than rendering its headers.
        zipped_rows = tuple(() for _ in zipped_headers)

    return zipped_rows, zipped_headers


def __zip_sub_rows(row: Union[list, tuple]) -> tuple:
    """
    Zips a wrapped row::

        __zip_sub_rows([['a', 'b'], ['c', 'd']]) -> (('a', 'c'), ('b', 'd'))
        __zip_sub_rows([['a', 'b']]) -> ('a', 'b')
    """
    if len(row) > 1:
        # If there's more than one sub-row, zip them.
        zipped_sub_rows = tuple(zip(*row))
        return zipped_sub_rows
    else:
        # If there's only one sub-row, return it.
        only_sub_row = row[0]
        return only_sub_row


def _normalize_valign(code) -> str:
    """Map caller codes to ``t`` / ``m`` / ``b`` (default top)."""
    if code is None:
        return 't'
    key = str(code).strip().lower()
    if key in ('t', 'top'):
        return 't'
    if key in ('m', 'middle', 'c', 'center', 'centre'):
        return 'm'
    if key in ('b', 'bottom'):
        return 'b'
    raise ValueError(
        "valign must be one of 't'/'m'/'b' (or top/middle/bottom), got {!r}"
        .format(code)
    )


def _wrap_rows(headers: Union[list, tuple],
               data: Union[List[Union[list, tuple]], Tuple[Union[list, tuple]]],
               header_valigns=None,
               row_valigns=None,
              ) -> Tuple[list, list]:
    """
    Wraps the rows and headers of the table if
    any new line characters are present.

    ``header_valigns`` / ``row_valigns`` optionally shift short cells inside
    the tallest cell of that row (``t`` / ``m`` / ``b``). ``row_valigns`` is
    a sequence parallel to ``data``; each entry is a sequence of codes, one
    per cell (or ``None`` for top).
    """
    wrapped_headers = None

    there_are_headers = headers is not None and is_some_instance(headers, list, tuple)
    if there_are_headers:
        wrapped_headers = __wrap_single_row(headers, header_valigns)

    if row_valigns is None:
        wrapped_data = [__wrap_single_row(row) for row in data]
    else:
        wrapped_data = []
        for row_i, row in enumerate(data):
            valigns = row_valigns[row_i] if row_i < len(row_valigns) else None
            wrapped_data.append(__wrap_single_row(row, valigns))

    return wrapped_headers, wrapped_data


def __wrap_single_row(row: Union[list, tuple], valigns=None) -> list:
    """
    Split cells on newlines and pad short cells vertically.

    Default valign is top (blank lines under the content). Pass ``valigns``
    as a parallel list of ``t`` / ``m`` / ``b`` to middle- or bottom-align.
    """
    splitted_cells = list(map(__wrap_cell, row))
    quantity_of_sub_rows = max([len(x) for x in splitted_cells])
    sub_rows = [['' for x in range(len(row))]
                for _ in range(quantity_of_sub_rows)]

    for cell in range(len(splitted_cells)):
        parts = splitted_cells[cell]
        height = len(parts)
        code = 't'
        if valigns is not None and cell < len(valigns) and valigns[cell] is not None:
            code = _normalize_valign(valigns[cell])
        if code == 'b':
            start = quantity_of_sub_rows - height
        elif code == 'm':
            start = (quantity_of_sub_rows - height) // 2
        else:
            start = 0
        for sub_row in range(height):
            sub_rows[start + sub_row][cell] = parts[sub_row]

    return sub_rows


def __wrap_cell(cell: Any) -> Union[List[str], Any]:
    """
    Split in lines a cell if it has a new line character::

        'a' -> ['a']
        'a\nb' -> ['a', 'b']
        'a\tb' -> ['a       b']
        '' -> ['']
        123 -> [123]
        None -> [None]

    Tabs are expanded here, because a tab has no width of its own -- it
    means "advance to the next stop", and where that stop is depends on a
    console this string may never reach. Left alone it measured as nothing
    and then displaced the border by however far the terminal moved the
    cursor. Expanding against the start of the cell gives a width that is
    the same everywhere the table is read.
    """
    # Only if the cell is a string.
    if isinstance(cell, str):
        if cell != '':
            # If the cell is not empty,
            # apply the str method splitlines
            return expand_tabs(cell, TAB_SIZE).splitlines()
        else:
            # Return a list with empty string in case of empty cell.
            return ['']
    elif isinstance(cell, (list, tuple)):
        # A list or tuple given as a cell value is one value, written the
        # way ``str`` writes it -- like a dict or a set. Kept as it is it
        # looked like an already wrapped cell to the rest of the pipeline
        # and the table raised TypeError.
        return __wrap_cell(str(cell))
    else:
        # If the cell is not a string, return it as it is.
        return [cell]


if __name__ == '__main__':
    print('This shouldn\'t be printing.')
