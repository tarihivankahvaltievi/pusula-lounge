# Pusula Lounge

Static production site for `https://www.pusulalounge.com`. Published HTML and assets are committed in this repository; changing a content JSON file alone does not update the site.

## Rebuild and verify

Use Python 3 with the dependencies in `scripts/requirements-seo.txt`:

```sh
python3 scripts/build_release.py .
python3 scripts/check_tourism_seo.py .
python3 scripts/check_international_seo.py .
python3 scripts/check_reservations.py .
```

The release builder runs the tourism, reservation, international, font optimization and visitor-quality builders in that order. It refreshes generated pages, menu offers, language links, versioned asset references, SRI/CSP and the sitemap. Run it again after changing content, scripts, CSS or fonts. Commit the generated output with its sources.

For a preview with the release's actual security policy:

```sh
python3 scripts/preview_seo.py . 8875
```

In another terminal, with Playwright and jsdom available:

```sh
PREVIEW_URL=http://127.0.0.1:8875 node scripts/test_international_browser.cjs . /tmp/pusula-browser-qa
PREVIEW_URL=http://127.0.0.1:8875 node scripts/test_visitor_quality.cjs .
node scripts/test_reservations.cjs .
node scripts/test_seo_events.cjs .
```

`PLAYWRIGHT_PATH` and `JSDOM_PATH` can override the test tools' local package paths.

## Content sources

- `scripts/international_copy.json`: Russian/Arabic home, menu and location copy. Prices come from the English menu, checked against the Turkish menu before generation.
- `scripts/arrival_copy.json`: four-language transport and visit-card copy. Recheck official transport links when changing route information.
- `scripts/van_breakfast_article.json`, `scripts/culture_article.json`, `scripts/taksim-evening-article.json` and `scripts/build_tourism_seo.py`: editorial content with real publication dates and sources.
- `scripts/build_reservations.py` and `scripts/reservation_seo_content.json`: six-language WhatsApp table-request pages. The team must confirm a table; the form itself does not book it.
- `assets/fonts/`: original licensed font inputs and optimized derivatives. Do not delete the originals; the font builder checks coverage and advance widths. Adding a published character updates the subset and its cache URL.

Business information must match visible content and the actual business. Do not invent menu prices, ratings, certifications, service availability or travel times. Search Console and business-profile operations are separate account actions.

Research and publication notes are in `seo/`; these documents are excluded from indexing through HTTP response headers.

## Search growth maintenance (29 October 2026)

The release pipeline also runs `build_search_growth.py` and
`finalize_search_metadata.py`. Breakfast landing prices are derived from the
published Turkish menu; edit that menu and rebuild rather than editing landing
prices independently. Final image metadata is derived after the journal design.
The release preserves sitemap dates for asset-only rebuilds. When editing a published HTML file directly, update its sitemap date if the edit changes search-visible content.

Additional verification:

```sh
python3 scripts/check_search_growth.py .
python3 scripts/check_search_metadata.py .
```

Research, query-to-page mapping and the measurement plan:
`seo/SEARCH-GROWTH-2026-10-29.md`.

Late-breakfast and individual-plate answers are generated in the same search-growth
step, using the published menu for prices. Four menu pages are linked to their Menu
entities by the metadata finalizer. Research and validation for this follow-up:
`seo/DISCOVERY-AND-CONVERSION-2026-10-29.md`.

The Turkish menu now presents table-request and directions links before its
products. The TR/EN breakfast pages compare five individual dishes using names
from the local-language menus and prices/tea wording from the Turkish menu.
`build_search_growth.py` produces these sections and `search-decisions.css`;
the metadata finalizer links the visible dishes to their existing menu entities.
Research, query mapping and the customer-acquisition measurement plan are in
`seo/SEARCH-DECISIONS-2026-10-29.md`.

Check the new journey with JavaScript both enabled and disabled:

```sh
PREVIEW_URL=http://127.0.0.1:8875 node scripts/test_search_decisions.cjs /tmp/pusula-search-decisions
```

The four location pages now place the arrival card immediately after their
introduction. The English homepage has early table-request, menu and walking
directions links. `build_visitor_quality.py` maintains the arrival order and the
Turkish homepage's actual walking-route URL; `build_tourism_seo.py` maintains the
English actions and reviews link.

Interaction events distinguish `reviews_click`, `directions_click` and
`map_profile_click`. These anonymous browser events are not connected to a
permanent analytics service. They contain only event name, page path and language.
See `seo/VISIT-ACTIONS-2026-10-29.md` for the measured layout changes and limits.

## Shared breakfast budget comparison

Four menus now explain portion totals and calculated per-person costs in an
accessible native disclosure. `scripts/build_menu_budget.py` derives all prices
from the Turkish menu and runs before font and asset finalization. Calculated
costs are not separately orderable offers. Keep the shared-breakfast tea wording
in sync if the actual menu contents change.

```sh
python3 scripts/check_menu_budget.py .
PREVIEW_URL=http://127.0.0.1:8875 node scripts/test_menu_budget.cjs
```

Research, external listing discrepancy, query mapping and measurement plan:
`seo/MENU-BUDGET-AND-LOCAL-DISCOVERY-2026-10-29.md`.

## Live indexability check

After deployment, run `python3 scripts/check_live_indexability.py` to check every
URL in the live sitemap for successful HTML responses, redirects, canonical URLs,
and restrictive robots directives. The check also verifies the live robots.txt and
sitemap responses, plus same-origin page assets and sitemap images. It compares
the published URLs, lastmod dates and both llms files with the current checkout.
Run from the intended production revision. This tests public
responses, not whether Google has actually indexed a page; use Search Console for
that distinction.

## Comprehensive SEO/GEO audit (17 November 2026)

The current technical findings, current Google Search generative AI control guidance,
community research, live crawl results and account-side follow-up are documented in
[`seo/SEO-GEO-COMPREHENSIVE-AUDIT-2026-11-17.md`](seo/SEO-GEO-COMPREHENSIVE-AUDIT-2026-11-17.md).
