# YYYH Archive OS v2 | Design review and safe Blogger rollout

This branch contains a candidate Blogger theme, not a live deployment. Preserve all original posts and URLs.

## What changed
- Atmospheric retro-cyber hero, stronger responsive cards, typography and subtle neon effects
- Functional mobile menu, on-page filter for loaded articles, grid and list views
- Article table of contents, reading progress, return-to-top and keyboard skip link
- Reduced-effects switch and prefers-reduced-motion support
- Existing Blogger Blog1 post widget, category links and footer links retained
- No paid fonts, trackers, external JS libraries or third-party stock photos

## Limitations
- Filter searches ONLY articles loaded on the current Blogger page; use native Blogger search for the full site.
- Missing post thumbnails need editorial images later. CSS provides an original graphical fallback.
- The console panel is decorative, not an executable terminal.
- The XML check is structural and does not prove Blogger accepts all widget settings.

## Safe Blogger rollout
1. In Blogger Theme, back up the currently active template and keep its download.
2. Export the live posts/pages. Compare URLs against the protected 25-post inventory in the separate private YinYangYo-Legacy-Ops repo.
3. Download candidate XML from this PR and validate it. GitHub Actions must be enabled to run CI here.
4. Preview on a separate private Blogger test blog before touching production.
5. Check home, labels, articles, search, mobile menu, filters, cards, TOC, legal pages, ad placements and keyboard accessibility.
6. Only after approval, restore the candidate XML in production and verify every protected permalink.
7. Restore the backup immediately if anything breaks. Never delete or republish original posts.

## Local check
python3 tests/validate_blogger_theme.py

Live site: https://yinyangyohackers.blogspot.com/
Public repo: https://github.com/vishwasaithalz/YinYangYo-Legacy-Blog
