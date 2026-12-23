#!/usr/bin/env python3
"""Render selected Lighthouse results without misrepresenting field metrics."""
import json
import sys
from pathlib import Path


def render(paths):
    lines = ['## Lighthouse mobile lab results', '',
             '| Page | Performance | Accessibility | Best practices | SEO | LCP | CLS |',
             '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for path in paths:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        categories = data.get('categories', {})
        scores = []
        for name in ('performance', 'accessibility', 'best-practices', 'seo'):
            score = categories.get(name, {}).get('score')
            scores.append(str(round(score * 100)) if isinstance(score, (int, float)) else 'unavailable')
        audits = data.get('audits', {})
        lcp = audits.get('largest-contentful-paint', {}).get('displayValue', 'unavailable')
        cls = audits.get('cumulative-layout-shift', {}).get('displayValue', 'unavailable')
        url = data.get('finalDisplayedUrl') or data.get('finalUrl') or data.get('requestedUrl', 'unknown')
        lines.append('| ' + ' | '.join([url.replace('|', '%7C'), *scores, lcp, cls]) + ' |')
    lines += ['', 'One lab run per page; values vary. This is not real-user Core Web Vitals or an AdSense approval check.']
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit('Usage: lighthouse_summary.py report.json [...]')
    print(render(sys.argv[1:]))
