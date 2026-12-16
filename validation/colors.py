'''
Colors of the check reports in a terminal: problems in red, warnings in yellow, fine in green,
headings in bold. No colors when the output is not a terminal (e.g. written to a file or piped
to less without -R), or when the environment variable NO_COLOR is set.
'''

import os
import sys

USE_COLOR = sys.stdout.isatty() and 'NO_COLOR' not in os.environ

CODES = {'red': '31', 'green': '32', 'yellow': '33', 'blue': '34', 'cyan': '36', 'bold': '1'}


def color(text, name):
    return f'\033[{CODES[name]}m{text}\033[0m' if USE_COLOR else text


def red(text):
    return color(text, 'red')


def green(text):
    return color(text, 'green')


def yellow(text):
    return color(text, 'yellow')


def cyan(text):
    return color(text, 'cyan')


def bold(text):
    return color(text, 'bold')
