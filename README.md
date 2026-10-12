# MangaFuru Website

Static GitHub Pages site for MangaFuru product information, support, privacy policy, and terms of use.

## Scope

This repository owns the public website content:

- `index.html` - product overview and positioning.
- `getting-started.html` - guide hub for local files, Komga, external sources, reading, backup, and troubleshooting.
- `repositories.html` - advanced user guide for compatible repository URLs and external-source lifecycle.
- `source-development.html` - developer guide for building a source package and publishing it through a repository.
- `faq.html` - source, support, privacy, and issue-report boundaries.
- `support.html` - guided GitHub issue form.
- `privacy.html` - privacy policy.
- `terms.html` - terms of use.
- `404.html` - not-found page.
- `assets/styles.css` - manga "FURU!" design system (dark, comic energy; no framework).
- `assets/lang.js` - fragment preservation for fixed-language links.
- `assets/report.js` - support-page issue-draft generator.
- `assets/*.png` - brand visuals copied from the MangaFuru app.

No build step is required. GitHub Pages can serve the repository root directly.

## Language URLs and editing

Canonical Traditional Chinese pages use `/zh-hant/`; matching English pages use
`/en/`. Every unprefixed route serves the exact English document and canonicalizes
to its `/en/` counterpart; keep these default copies synchronized when editing. `site-routes.json` is the paired route and retained-fragment contract.
Language comes from the URL, even without JavaScript. `assets/lang.js` only
preserves fragments on real language links; it never reads browser preferences
or rewrites page language. Edit each pair and English default copy together and review translation meaning.
The Traditional Chinese legal text remains the controlling version.

The `x-default` alternate points to the English canonical. Each canonical page has a localized title, description, Open Graph metadata,
self-canonical, and reciprocal `zh-Hant`, `en`, and `x-default` alternatives.
Use root-absolute shared assets and language-local internal links. The two guides
under `zh-hant/guides/` and `en/guides/` describe Komga and local files. Their SVG artwork
is original workflow illustration, not app screenshots or third-party content.
Both `sitemap.xml` and `sitemap.txt` list exactly the 22 canonical pages; exclude the eleven unprefixed English aliases, 404 and index aliases.
Generate both from `site-routes.json` with `python3 scripts/generate_sitemaps.py`.
The text format contains only one absolute URL per line and is an additional
Google-supported discovery entry point, not an indexing guarantee. Both are
declared in robots.txt. Keep the existing XML endpoint available.

Local-file guides retain the original `step-*` anchors and expose `#cbz`,
`#epub`, `#pdf` and `#import` for format-specific inbound links and language
switching. Update their visible editorial date and TechArticle `dateModified`
only when making substantive content changes. Home titles associate MangaFuru
with the spaced spelling Manga Furu; the FAQ explains the same product identity.

## Local verification

No dependencies are required for the Python checks; JavaScript tests use Node's
built-in runner. Run from this repository:

```sh
python3 scripts/validate_site.py
python3 scripts/generate_sitemaps.py --check
python3 -m unittest discover -s tests
node --test tests/scripts.test.cjs
python3 -m http.server 8765 --bind 127.0.0.1
```

The validator checks language pairs, canonical/alternate metadata, links, assets,
retained anchors, brand data and sitemap coverage. Negative tests intentionally
remove or corrupt a page, canonical, alternate, asset, fragment and sitemap entry.
Script tests cover safe support preview/copy and preference-independent language
navigation. Browser smoke: both home pages, both guides, legal and support pages;
390px and desktop layouts, no-script content, keyboard language links and retained
fragments. Do not submit a GitHub issue during a smoke test.

After authorized publication, verify public HTML matches the reviewed revision.
Local validation does not prove Pages deployment, Google sitemap processing,
HTML indexing or ranking gains. Keep each result separate. App Store keyword
manifests inform editorial topics, not meta-keyword tags or search-volume claims.

## Content Rules

- Do not publish manga content, source recommendations, credentials, cookies, or tokens.
- Do not promise support for a specific third-party source or host.
- Keep all legal/support pages in this repository, not in the `MangaFuru` issue-intake repo.
- Do not add analytics or third-party scripts unless the privacy policy is updated first.
- Use `https://apps.apple.com/us/app/mangafuru/id6786539287` for public download links.
- Legal/privacy contact is `gomanga.support@gmail.com`; keep it consistent across pages.
