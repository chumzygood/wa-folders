# WA Folders redesign and SEO handoff

The English and Brazilian Portuguese product sites have a shared static design and stronger links from product questions to the relevant guides. All 219 original HTML files and 211 sitemap URLs remain. Automated checks passed. The eight requested browser screenshots and their visual review are outstanding.

## Product and content

- Both homepages show the real folder-tab interface, a three-step setup, reply and search examples, comparison choices, pricing, privacy, matching visible FAQs and an install CTA. English demo captions and the Portuguese equivalent identify version 2.6.1. Dated recordings retain their actual recording versions.
- The feature directories now start with a task selector. All 28 individual feature pages gained a practical example and a related workflow. The 2.6.1 history instructions explain what Free can load and what to check before relying on an export.
- The Lists overview and the Cooby, Weka and boulify comparisons distinguish local organization, a shared customer record, account requirements and license ownership. Competitor statements retain their original source dates. Pricing pages gained a pre-purchase export check. Toolshed Pro remains US$4.99 once, with no subscription or trial.
- The five “Why WA Folders” audience pages now follow distinct workflows. The three “For” pages replace seven repeated reasons with three task-specific examples each. The two Nov 27 written reviews were preserved verbatim wherever they originally appeared.
- The English blog, guide directory and Portuguese blog are grouped by topic. All 146 articles in those directories received the shared shell, Howard byline, updated date, structured breadcrumbs and related reading. Four evergreen guides under the language directories also received localized article navigation. Four older illustrated guides now serve their original product examples from local, sized WebP files.
- The principal rewrites outside the coordinated pages include profile cover photos, Microsoft codes, Portuguese disappearing messages, finding shared files, starred messages, unread markers, the loading screen and chat recovery. The English archive and returning-archive posts, Portuguese unarchive post and English group-history post retain their original article text for the other worker’s merge.
- The feature hub, comparison hub and individual comparisons now have direct links from home. Relevant articles link to the individual comparisons and product reference. The Spanish search guide has reciprocal English and Portuguese alternates.

## Evidence

[SEO-DATA-USED.md](SEO-DATA-USED.md) records the editorial decisions. [SEO-PAGE-MAP.tsv](SEO-PAGE-MAP.tsv) gives the focus, available volume/KD, GSC page and query impressions, and change for each of 217 non-verification HTML paths. [THIN-PAGES.md](THIN-PAGES.md) covers 38 short baseline pages and 19 pairs with at least 50% five-word overlap. No pages were deleted or newly marked noindex.

The highest-volume measured targets used in the rewrites were “whatsapp loading screen” (US 2,400/KD 2) and “mensagem temporária whatsapp” (BR 2,400/KD 0). Smaller task-specific targets include “whatsapp reminder” (110/KD 12), “whatsapp lists” (140/KD 18) and “find old whatsapp messages” (30/KD 11). The Nov 30 GSC window showed 2,152, 654 and 508 page impressions for the leading English unarchive, Portuguese unarchive and group-history pages. Their bodies were reserved for the coordinating worker. GSC query totals are property-wide. The crawl changes and their effects on ranking can be assessed after publication.

## Design and performance

`assets/css/site.css?v=20261130` is the shared stylesheet. It uses the existing folder icon, teal and forest greens, a warm neutral background, system typography, a 68-character reading measure and responsive grids. The header uses a native mobile disclosure. Tables have named, keyboard-focusable scroll regions. The footer provides product, comparison, guide, privacy, changelog and language routes. There are no external font or framework dependencies.

The stylesheet is 18,861 bytes, 5,527 gzipped. Lightning CSS parsed it with zero warnings. The hero uses an existing 798 × 660 WebP. Supplemental guide and audience images are optimized WebP files with reserved dimensions. Below-the-fold product images use lazy loading. The principal ink, muted text, brand text, CTA, footer and screenshot-caption color pairs tested above 4.5:1. Runtime layout, screen-reader behavior and field Core Web Vitals were not measured.

## Verification

| Check | Result |
|---|---|
| Original HTML paths and sitemap | 219 → 219 HTML files and 211 → 211 sitemap URLs. Per-entry results are in [URL-INVENTORY.tsv](URL-INVENTORY.tsv). |
| Static HTTP behavior | 220 distinct HTML and sitemap-target routes returned HTTP 200 through Python’s static handler exercised in memory. |
| Internal navigation and assets | 12,044 local references checked. Zero broken paths, fragments or image references. Original named anchors retained. All content and utility pages are within three clicks of home. Google verification files remain direct-access files. |
| Metadata and structured data | 509 JSON-LD blocks parsed. Original schema types retained. Both homepage FAQ schemas match visible questions and answers in order. Canonicals, reciprocal language targets, robots policies, changed metadata lengths and sitemap dates checked. |
| Analytics and stores | Original GoatCounter snippet retained byte-for-byte on all 217 applicable pages. Prior tracking event/URL pairs preserved. All 135 distinct store/checkout href spellings match the baseline exactly, including query strings. |
| Payment and reviews | Both Pro pages retain their original checkout cards, button markup and scripts. The two Nov 27 reviews match the baseline across their three appearances. No payment or signup was submitted. |
| Shell and publisher | Reapplying the shell left all 219 HTML files byte-identical. The standalone publisher’s offline dry run retained all 100 existing English articles byte-for-byte and produced 101 directory entries with the test article, the expected RSS and sitemap additions, source list, CTA and Article/FAQ/Breadcrumb schemas. |
| Required viewport QA | **Blocked.** The sandbox denied the local HTTP socket. Google Chrome 156 and Chromium headless shell also terminated at startup with “shutdown: Operation not permitted.” No PNGs were produced. [render.py](render.py) contains the eight captures, overflow and mobile-menu checks. [Capture status](shots/STATUS.md) records the outstanding review. |

Run `python3 .astra/verify.py --write-inventory` from a checkout containing the starting commit. The audit deliberately compares the four coordinated article bodies against their pre-merge baseline.

## Publisher and Git handoff

[The updated publisher](publish_post.py) is self-contained for installation beside the original `sitelib.py` and `posts/` directory. It uses Beautiful Soup and Pillow alongside the original Markdown dependency. The front matter, command arguments, optional CTA, RSS, sitemap, commit, push and IndexNow paths are preserved. A source fingerprint lets an unchanged Markdown post retain reviewed HTML. The directory includes the 22 published English articles without corresponding Markdown files. Only the local dry-run path was exercised.

The supplied checkout’s `.git` mount is read-only. Local commits are on branch `redesign` in `.astra/history.git`, based on `b64bc5bfdb4823132338fb3e6bdc92679b4e7ea8`. The complete incremental history is packaged in `.astra/wa-redesign.bundle`. The working tree contains the edited files. No branch was pushed, no deployment was started, and no external writer or IndexNow endpoint was called. The original untracked brief was left outside the commits.

Keep `.astra/` out of publication as planned. None of its files are linked from a public page or included in the sitemap.

### Modern Web Guidance

- **`optimize-image-priority`** informed the eager, high-priority homepage image and deferred supporting media (“Never use `loading="lazy"` on the LCP image”).
- **`responsive-table`** informed the labeled table scroll regions and keyboard access (“Add a `tabindex="0"` attribute to the container”).
