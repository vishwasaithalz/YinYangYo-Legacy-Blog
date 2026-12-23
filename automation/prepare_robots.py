#!/usr/bin/env python3
"""Prepare, but never upload, a minimally changed Blogger robots file."""
import argparse
import re
from pathlib import Path

PATTERN = re.compile(r'(?im)^[ \t]*disallow[ \t]*:[ \t]*/\*\?m=1[ \t]*(?:#[^\r\n]*)?(?:\r?\n|$)')


def prepare(text):
    result, count = PATTERN.subn('', text)
    if count != 1:
        raise ValueError(f'Expected exactly one Disallow: /*?m=1 rule; found {count}. Inspect the file manually.')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='Saved current Blogger robots.txt')
    parser.add_argument('output', type=Path, help='New output file; must not already exist')
    args = parser.parse_args()
    with args.input.open('r', encoding='utf-8', newline='') as source:
        result = prepare(source.read())
    with args.output.open('x', encoding='utf-8', newline='') as output:
        output.write(result)
    print('Prepared a local candidate. It has not been uploaded or applied to Blogger.')


if __name__ == '__main__':
    main()
