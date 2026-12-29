import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from automation.blog_audit import (Page, RateLimited, audit, mobile_rule_blocked,
                                  sitemap_urls, missing_protected_urls, PROTECTED_FILE)
from automation.prepare_robots import prepare
from automation.lighthouse_summary import render
from automation.prepare_theme import MARKER, TITLE, prepare as prepare_theme


class AutomationTests(unittest.TestCase):
    def test_robots_patch_changes_only_expected_line(self):
        original = 'User-agent: *\r\nDisallow: /search\r\nDisallow: /*?m=1\r\nDisallow: /*?m=0\r\nSitemap: https://example.com/sitemap.xml\r\n'
        self.assertEqual(prepare(original), original.replace('Disallow: /*?m=1\r\n', ''))
        self.assertEqual(mobile_rule_blocked(original), ['/*?m=1'])

    def test_robots_refuses_missing_and_duplicate_rules(self):
        for text in ('User-agent: *\nAllow: /\n', 'Disallow: /*?m=1\nDisallow: /*?m=1\n'):
            with self.assertRaises(ValueError): prepare(text)

    def test_robot_group_not_global(self):
        self.assertEqual(mobile_rule_blocked('User-agent: examplebot\nDisallow: /*?m=1\nUser-agent: *\nAllow: /\n'), [])

    def test_rate_limit_stops_remaining_requests(self):
        with patch('automation.blog_audit.fetch', side_effect=RateLimited('HTTP 429')) as get:
            report, errors = audit()
        self.assertEqual(get.call_count, 1)
        self.assertEqual(errors, 1)
        self.assertIn('HTTP 429', report)

    def test_protected_sitemap_allows_new_articles(self):
        urls = PROTECTED_FILE.read_text(encoding='utf-8').splitlines()
        self.assertEqual(len(urls), 25)
        self.assertEqual(missing_protected_urls(urls + ['https://yinyangyohackers.blogspot.com/new.html']), [])
        self.assertEqual(missing_protected_urls(urls[1:]), [urls[0]])

    def test_protected_sitemap_is_checked_before_rate_limit(self):
        urls = PROTECTED_FILE.read_text(encoding='utf-8').splitlines()
        sitemap = '<urlset>' + ''.join('<url><loc>' + u + '</loc></url>' for u in urls) + '</urlset>'
        with patch('automation.blog_audit.fetch', side_effect=[
            (200, '', 'User-agent: *\nAllow: /'), (200, '', sitemap),
            (200, '', '<urlset/>'), RateLimited('HTTP 429')]) as get:
            report, errors = audit()
        self.assertEqual(get.call_count, 4)
        self.assertEqual(errors, 1)
        self.assertIn('All 25 exact legacy URLs', report)
        self.assertIn('HTTP 429', report)

    def test_page_detects_initial_metadata(self):
        page = Page()
        page.feed('<html><head><title>Test &amp; title</title><meta name="description" content="Hello"><link rel="canonical" href="https://example.com/"></head><body><h1>Hey</h1></body></html>')
        self.assertEqual((page.title, page.description, page.canonical, page.h1s), ('Test & title', 'Hello', 'https://example.com/', 1))

    def test_namespaced_sitemap(self):
        self.assertEqual(sitemap_urls('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://example.com/</loc></url></urlset>'), ['https://example.com/'])

    def test_lighthouse_missing_metric_is_not_a_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / 'report.json'
            report.write_text(json.dumps({'requestedUrl': 'https://example.com/', 'categories': {'performance': {'score': 0.43}}}), encoding='utf-8')
            summary = render([report])
            self.assertIn('43', summary)
            self.assertIn('unavailable', summary)

    def test_theme_candidate_preserves_existing_content(self):
        source = ('<html xmlns:b="http://www.google.com/2005/gml/b" xmlns:data="http://www.google.com/2005/gml/data">'
                  '<head>' + TITLE + '<b:skin><![CDATA[body{color:green}]]></b:skin></head>'
                  '<body><a href="/2013/original.html">Original</a></body></html>')
        result = prepare_theme(source)
        self.assertIn('body{color:green}', result)
        self.assertIn('/2013/original.html', result)
        self.assertIn(MARKER, result)
        self.assertIn('data:view.isSingleItem', result)
        with self.assertRaises(ValueError): prepare_theme(result)
        with self.assertRaises(ValueError): prepare_theme(source.replace(TITLE, '<title>Unknown</title>'))


if __name__ == '__main__':
    unittest.main()
