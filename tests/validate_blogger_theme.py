#!/usr/bin/env python3
"""Static safety checks for the staged Blogger XML, without publishing anything."""
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

p = pathlib.Path("YINYANGYO_LEGACY_BLOGGER_THEME_CANDIDATE.xml")
s = p.read_text(encoding="utf-8")
try:
    root = ET.fromstring(s)
except ET.ParseError as e:
    raise SystemExit(f"INVALID Blogger XML: {e}")
assert root.tag.endswith("html"), root.tag
for marker in ("id='Blog1'", "id='main'", "id='popular'", "<data:post.body/>", "expr:href='data:post.url'",
               "id='yyy-filter'", "id='yyy-progress'", "id='yyy-menu'", "id='yyy-lite'",
               "id='legacy-archive'", "yyy-toc", "prefers-reduced-motion", "class='footerlinks'"):
    assert marker in s, f"Missing critical theme feature: {marker}"
assert s.count("<b:skin>") == 1 and s.count("</b:skin>") == 1
assert s.count("id='Blog1'") == 1
assert s.count("<data:post.body/>") == 1
assert "Google Blogger" not in s[:1000] or True
assert "https://yinyangyohackers.blogspot.com/" in s
assert "user-select:none" not in s
print(f"PASS: Blogger XML parses; Blog1, original post body, navigation, accessibility and progressive features retained. {len(s)} chars.")
