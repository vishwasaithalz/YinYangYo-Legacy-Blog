# Blogger health checks and offline repair candidates

This directory does not deploy or edit Blogger. The candidate theme in the repository is not a verified copy of the live theme. Use a fresh export from Blogger for any future theme candidate; keep the export and its backups private and out of this public repo.

## What runs

`.github/workflows/blog-health.yml` runs on relevant pushes to main and pull requests, manual dispatch, and weekly at Saturday 02:00 IST after the workflow is on the default branch. Offline tests run on all those events. The independent live job runs only on manual dispatch or the existing weekly schedule after offline tests pass; it reads the public robots file and two sitemaps, verifies all 25 protected legacy permalinks are present in the article sitemap (new URLs are allowed), checks initial metadata for three sample pages with a mobile user agent, and runs one mobile Lighthouse lab test for each. A skipped live job on push is not evidence of live health. Results are in the workflow run's job summary. The audit warns about known problems instead of failing on them; network failures fail the job. On HTTP 429 it stops further site requests, including Lighthouse. No credentials, uploads, messages, auto-edits or paid service are used. An enabled GitHub Actions runner and available quota are still required; scheduled runs can be delayed or disabled by GitHub.

Run offline tests: `python3 -m unittest discover -s tests -v`.

Run public checks locally with internet access: `python3 automation/blog_audit.py --output health.md`. Avoid publishing the output if it later contains private information. The audit is a small sample, not a full site crawl. The robots check identifies an explicit rule rather than implementing Google's complete robots matching. A missing H1 in initial HTML is a warning, not proof that a rendered page has no H1. Sitemap status is not proof of indexing. Lighthouse is lab data, not real-user data.

## Prepare a robots change offline

Save the current robots text locally. Run `python3 automation/prepare_robots.py current-robots.txt robots-candidate.txt`. The script removes exactly one `Disallow: /*?m=1` line and leaves all other bytes intact. It fails if the exact rule is absent or duplicated, and will not overwrite the output. It does not read or change Blogger settings. Check the rules for other user-agent groups and test in Search Console before applying any future change.

## Prepare a theme candidate offline

Download the actual current Blogger theme using Blogger's Theme backup control. Run `python3 automation/prepare_theme.py current-theme.xml theme-candidate.xml`. The tool validates XML, refuses unexpected theme structures, preserves the input, prints hashes, and prepares a title-order and small readability/focus CSS change. It only supports the exact title and CDATA skin pattern in the script; if your export differs, it stops instead of guessing. It does not solve the JavaScript-only article rendering, diagnose layout shifts, add missing post descriptions, establish AdSense eligibility, or guarantee a Lighthouse score. Inspect the diff and test the candidate on a non-production Blogger preview before considering deployment. No XML export or personal data should be committed to this public repo.

## Remaining work before any live deployment

- Verify the exported current theme and adapt the template so post content and headings appear in the initial HTML. Identify the real layout-shift culprits before changing image or ad dimensions.
- Add accurate per-post descriptions and review suggested title changes against existing Blogger settings. Keep all legacy article URLs and avoid merging posts on the basis of an unrendered crawl.
- Connect the HTTPS Search Console property and inspect the rendered homepage and representative posts. Submit post and page sitemaps.
- Check AdSense approval, Google consent configuration where applicable, content rights, and ads.txt in the actual accounts. These checks cannot be inferred from public HTML.
- Candidate keywords, not measured volumes: recover deleted files from USB; ethical hacking roadmap for beginners; Windows crash troubleshooting; fix YouTube buffering; Android security settings; cybersecurity home lab for beginners. Use real Search Console data to prioritize.
