# Greenacre domain switch

The launch plan itself (the order of steps, the DNS records and George's email to SCURVE) is kept in George's private project notes, not in this public repository. The current version was last updated 27 December 2026. Follow that plan on launch day, not an older copy.

Target: https://www.greenacre.ac.th/ (the bare greenacre.ac.th redirects to www). Current address: https://greenacreadmin.github.io/greenacre-website-draft/

## The one website command

`python3 scripts/update-search-metadata.py --launch` switches every canonical link, social sharing tag, the sitemap, robots.txt and the 404 page to www.greenacre.ac.th and adds the CNAME file. Then run `python3 scripts/check-site.py`, review the diff and publish on main. Hidden pages (Secondary Parent Information, the start-of-year presentation, old Google Sites addresses) stay out of the sitemap.

## Ongoing maintenance

- After adding or removing public pages, or changing a page title or description, run `python3 scripts/update-search-metadata.py`, then `python3 scripts/check-site.py`.
- Original PDFs are kept byte for byte in `assets/documents/`; `originals.json` records their checksums. See `MAINTENANCE-GUIDE.md` for replacing one.
- Old Google Sites addresses are listed in `scripts/legacy-routes.json`. GitHub Pages cannot redirect per address, so each is a small page that forwards at once, with a link as a fallback.

Reference: https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site
