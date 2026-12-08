'''
Tables of the numbers shown in the figures of the benchmark results, written as markdown,
LaTeX or CSV. The figure scripts build the table (a list of column names and rows of text) from
the same data as the figure; this module only formats and writes it.

Replaces the markdown/LaTeX code repeated in the table functions of visu/ (e.g.
visu/scaling_strong.py, table_strong_scaling).
'''

import csv
import io
import os

# file extension of every table format
TABLE_FORMATS = {'markdown': '.md', 'latex': '.tex', 'csv': '.csv'}
# characters with a meaning in LaTeX, as text
LATEX_ESCAPES = {'\\': r'\textbackslash{}', '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_',
                 '{': r'\{', '}': r'\}', '×': r'$\times$', '–': '--'}


''' Text of a cell for LaTeX, the special characters escaped '''
def latex_text(text):
    return ''.join(LATEX_ESCAPES.get(c, c) for c in str(text))


''' The table (columns: names, rows: lists of cells, as text) in the given format: 'markdown',
    'latex' (a tabular environment, no package needed) or 'csv' '''
def format_table(columns, rows, fmt='markdown'):
    if fmt=='markdown':
        lines = ['| ' + ' | '.join(columns) + ' |', '|' + '---|'*len(columns)]
        lines += ['| ' + ' | '.join(str(c) for c in row) + ' |' for row in rows]
        return '\n'.join(lines) + '\n'
    if fmt=='latex':
        lines = [r'\begin{tabular}{' + 'r'*len(columns) + '}', r'\hline',
                 ' & '.join(latex_text(c) for c in columns) + r' \\', r'\hline']
        lines += [' & '.join(latex_text(c) for c in row) + r' \\' for row in rows]
        lines += [r'\hline', r'\end{tabular}']
        return '\n'.join(lines) + '\n'
    if fmt=='csv':
        out = io.StringIO()
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(columns)
        writer.writerows(rows)
        return out.getvalue()
    raise ValueError(f'table format {fmt}: {", ".join(TABLE_FORMATS)}')


''' Write the table next to the figure fig_name: the same name with the extension of the format.
    Returns the file name. '''
def write_table(columns, rows, fmt, fig_name):
    name = os.path.splitext(fig_name)[0] + TABLE_FORMATS[fmt]
    with open(name, 'w') as out:
        out.write(format_table(columns, rows, fmt))
    print('Table written to', name)
    return name


''' Command line option --table, shared by the figure scripts that can write their table '''
def add_table_argument(parser):
    parser.add_argument('--table', choices=list(TABLE_FORMATS), default=None,
                        help='also write the numbers of the figure as a table next to it: '
                             'markdown (.md), latex (.tex) or csv (.csv)')
    parser.add_argument('--no-table-configs', action='store_true',
                        help='with --table: leave out the MPI×OMP configuration of the best curve, e.g. '
                             '1.35 instead of 1.35 (16×7)')
