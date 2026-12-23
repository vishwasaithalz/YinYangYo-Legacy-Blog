#!/usr/bin/env python3
"""Generate an offline candidate from an exported Blogger theme, never upload it."""
import argparse
import hashlib
import re
import xml.etree.ElementTree as ET
from pathlib import Path

MARKER = 'YYH-READABILITY-CANDIDATE-20261223'
SKIN = re.compile(r'(<b:skin\b[^>]*>\s*<!\[CDATA\[)(.*?)(\]\]>\s*</b:skin>)', re.DOTALL)
TITLE = '<title><data:blog.pageTitle/></title>'
TITLE_CANDIDATE = "<title><b:if cond='data:view.isSingleItem'><data:blog.pageName/> | YinYangYoHackers<b:else/><data:blog.pageTitle/></b:if></title>"
CSS = '''
/* YYH-READABILITY-CANDIDATE-20261223: review and test before use. */
#yyh-content{min-width:0}
#yyh-content img{max-width:100%;height:auto}
#yyh-content pre,#yyh-content table{max-width:100%;overflow-x:auto}
#yyh-content p{overflow-wrap:break-word}
a:focus-visible,button:focus-visible,input:focus-visible{outline:3px solid #fff;outline-offset:3px}
@media(max-width:600px){#yyh-content h1{font-size:clamp(2rem,9vw,3.25rem);overflow-wrap:anywhere}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{scroll-behavior:auto!important;animation-duration:.001ms!important;transition-duration:.001ms!important}}
'''


def prepare(text):
    ET.fromstring(text)
    if MARKER in text:
        raise ValueError('Candidate marker already exists; use the original exported backup.')
    if len(SKIN.findall(text)) != 1:
        raise ValueError('Expected exactly one CDATA b:skin element. Theme format differs; inspect manually.')
    if text.count(TITLE) != 1:
        raise ValueError('Expected one known Blogger title element. Theme differs; inspect manually.')
    result = text.replace(TITLE, TITLE_CANDIDATE, 1)
    result = SKIN.sub(lambda m: m.group(1) + m.group(2) + CSS + m.group(3), result, count=1)
    ET.fromstring(result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='Blogger theme XML exported from the site')
    parser.add_argument('output', type=Path, help='New candidate file; never overwrite')
    args = parser.parse_args()
    source = args.input.read_bytes()
    result = prepare(source.decode('utf-8-sig'))
    with args.output.open('x', encoding='utf-8', newline='') as output:
        output.write(result)
    print('Source SHA-256:', hashlib.sha256(source).hexdigest())
    print('Candidate SHA-256:', hashlib.sha256(result.encode('utf-8')).hexdigest())
    print('Offline candidate only. Preview in Blogger before any deployment.')


if __name__ == '__main__':
    main()
