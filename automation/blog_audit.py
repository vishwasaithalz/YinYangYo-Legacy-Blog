#!/usr/bin/env python3
"""Read-only audit of the public Blogger site. No credentials or write APIs."""
import argparse
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

BASE = 'https://yinyangyohackers.blogspot.com'
UA = 'YinYangYoArchiveAudit/1.0 (public site health check)'
MOBILE = ('Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 '
          '(KHTML, like Gecko) Chrome/130.0.0.0 Mobile Safari/537.36')
SITEMAPS = ['/sitemap.xml', '/sitemap-pages.xml']
PROTECTED_FILE = Path(__file__).with_name('protected-legacy-urls.txt')
SAMPLES = ['/', '/2026/12/ethical-hacking-roadmap-2026-start-with.html',
           '/2013/05/how-to-recover-lost-files-in-hard-disk.html']


class RateLimited(Exception):
    pass


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.description, self.canonical, self.robots = '', '', '', ''
        self.h1s = 0
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        tag = tag.lower()
        if tag == 'title':
            self.in_title = True
        elif tag == 'h1':
            self.h1s += 1
        elif tag == 'meta':
            name = attrs.get('name', '').lower()
            if name == 'description':
                self.description = attrs.get('content', '')
            if name in ('robots', 'googlebot'):
                self.robots += ' ' + attrs.get('content', '')
        elif tag == 'link' and 'canonical' in attrs.get('rel', '').lower().split():
            self.canonical = attrs.get('href', '')

    def handle_endtag(self, tag):
        if tag.lower() == 'title':
            self.in_title = False

    def handle_data(self, text):
        if self.in_title:
            self.title += text


def fetch(url, user_agent=UA):
    request = urllib.request.Request(url, headers={'User-Agent': user_agent})
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            raw = response.read(3_000_001)
            if len(raw) > 3_000_000:
                raise ValueError('Response exceeds 3 MB limit')
            return response.status, response.geturl(), raw.decode('utf-8', 'replace')
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise RateLimited('HTTP 429 from Blogger; remaining site requests stopped') from exc
        raise


def mobile_rule_blocked(robots):
    """Conservative diagnosis: identify explicit query wildcard disallow rules.

    Google-specific wildcard matching is not implemented by urllib.robotparser.
    Report candidates for review rather than asserting actual Google index status.
    """
    findings = []
    group = []
    seen_directive = False
    for line in robots.splitlines():
        line = line.split('#', 1)[0].strip()
        if ':' not in line:
            continue
        key, value = (x.strip() for x in line.split(':', 1))
        key = key.lower()
        if key == 'user-agent':
            if seen_directive:
                group, seen_directive = [], False
            group.append(value.lower())
        else:
            seen_directive = True
            if key == 'disallow' and ('*' in group or 'googlebot' in group) and re.search(r'\?m=1(?:\$|$)', value):
                findings.append(value)
    return findings


def sitemap_urls(text):
    root = ET.fromstring(text)
    return [element.text.strip() for element in root.iter()
            if element.tag.rsplit('}', 1)[-1] == 'loc' and element.text]


def missing_protected_urls(sitemap, manifest=PROTECTED_FILE):
    """Compare exact public legacy permalinks; new articles are allowed."""
    expected = set(manifest.read_text(encoding='utf-8').splitlines())
    if len(expected) != 25 or any(
            not u.startswith(BASE + '/') or not u.endswith('.html')
            for u in expected):
        raise ValueError('Invalid protected legacy URL manifest')
    return sorted(expected - set(sitemap))


def add(lines, state, label, detail):
    detail = re.sub(r'\s+', ' ', str(detail)).replace('|', '\\|')[:280]
    lines.append(f'| {state} | {label} | {detail} |')


def audit():
    lines = ['## Public Blogger health check', '',
             'Read-only checks. Metadata reflects the initial HTML, not Google indexing. '
             'Known issues are warnings; re-test with Search Console and Lighthouse.', '',
             '| Status | Check | Result |', '| --- | --- | --- |']
    failures = 0
    try:
        _, _, robots = fetch(BASE + '/robots.txt')
        rules = mobile_rule_blocked(robots)
        add(lines, 'WARN' if rules else 'OK', 'Mobile robots rules',
            'Possible explicit mobile block: ' + ', '.join(rules) if rules else 'No explicit ?m=1 block found; review other rules separately.')
    except RateLimited as exc:
        add(lines, 'ERROR', 'robots.txt', exc)
        return '\n'.join(lines) + '\n', 1
    except (OSError, ValueError) as exc:
        failures += 1
        add(lines, 'ERROR', 'robots.txt', exc)
    all_urls = set()
    for path in SITEMAPS:
        try:
            _, final, text = fetch(BASE + path)
            urls = sitemap_urls(text)
            own = [u for u in urls if urlparse(u).hostname == urlparse(BASE).hostname]
            all_urls.update(own)
            add(lines, 'OK' if own else 'WARN', path, f'{len(own)} same-host URLs; final: {final}')
            if path == '/sitemap.xml':
                missing = missing_protected_urls(own)
                if missing:
                    failures += 1
                    add(lines, 'ERROR', 'Protected legacy URLs',
                        f'{len(missing)} of 25 absent from the article sitemap')
                    for url in missing:
                        add(lines, 'ERROR', 'Absent permalink', url)
                else:
                    add(lines, 'OK', 'Protected legacy URLs', 'All 25 exact legacy URLs are in the article sitemap')
        except RateLimited as exc:
            add(lines, 'ERROR', path, exc)
            return '\n'.join(lines) + '\n', 1
        except (OSError, ValueError, ET.ParseError) as exc:
            failures += 1
            add(lines, 'ERROR', path, exc)
    for path in SAMPLES:
        try:
            _, final, text = fetch(BASE + path, MOBILE)
            page = Page()
            page.feed(text)
            warnings = []
            if not page.description.strip(): warnings.append('missing description')
            if len(page.title.strip()) > 70: warnings.append(f'long title ({len(page.title.strip())} chars)')
            if not page.canonical: warnings.append('missing canonical')
            if not page.h1s: warnings.append('no H1 in initial HTML; check rendered output')
            if 'noindex' in page.robots.lower(): warnings.append('noindex in initial HTML')
            add(lines, 'WARN' if warnings else 'OK', path,
                f'mobile final: {final}; ' + (', '.join(warnings) or 'basic metadata present'))
        except RateLimited as exc:
            add(lines, 'ERROR', path, exc)
            return '\n'.join(lines) + '\n', 1
        except (OSError, ValueError) as exc:
            failures += 1
            add(lines, 'ERROR', path, exc)
    lines += ['', f'Sitemap URLs observed: {len(all_urls)}. Only three pages were sampled for metadata.',
              'No ranking, field-data, AdSense account or full content compliance claims are made.']
    return '\n'.join(lines) + '\n', failures


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    report, failures = audit()
    print(report)
    if args.output:
        args.output.write_text(report, encoding='utf-8')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
