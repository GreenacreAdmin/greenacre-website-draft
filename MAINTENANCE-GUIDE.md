# Greenacre Website Maintenance Guide

This guide covers routine content and layout maintenance for the Greenacre website. The site is maintained as static HTML, CSS and JavaScript. Routine changes do not require a framework, build process or dependency installation.

**Changing English wording:** every English change also needs Thai, Russian, Hebrew, French and German versions, or the site checks fail (see Other languages below). The easiest way is to ask Claude: name the page and the new words, and Claude updates all six languages and runs the checks.

Use `STYLE-INDEX.md` to choose an existing design pattern. Old one-off audits and notes from October 2026 are in `docs/history/`.

### Site structure (October 2026)

- `assets/site.css` is the shared stylesheet for every page. Its sections are named by purpose (Colours, Header, Navigation, Typography, Components, Footer, Inner-page banner, Content photos, Motion and so on) and keep the original cascade order. Each section notes the old file it replaced.
- `assets/page-base.css` is the shared inner-page layout that used to be copied into every page. It loads before `site.css`.
- `assets/pages/<page>.css` holds styles specific to one page; it loads after `site.css`. Pages no longer contain `<style>` blocks; add page-specific CSS to that page's file.
- Feature stylesheets stay separate: `site-resources.css`, `secondary-parent-resources.css`, `lunch-menu.css`, `term-clubs.css` and `team-accordion.css`.
- `partials/header.html` and `partials/footer.html` are the single source for the header and footer on every page and the 404 template. Edit them, then run `python3 scripts/build-shared.py`. The same script writes the "Learning › Early Years" trail in each page banner from the menu (pages reached from another page are listed in `TRAIL_PARENTS`; the unlisted Secondary pages keep their original label). `scripts/check-site.py` fails if any page is out of step.
- `assets/motion.js` adds gentle scroll reveals and the header shadow. Every page loads it after `desktop-navigation.js`. It hides nothing without JavaScript or when the device asks for reduced motion. Add `data-no-motion` to a section that should not animate.

## 1. Safe working process

Every pull request and every change to `main` runs the site checks automatically (`.github/workflows/site-checks.yml`, George, 29 Dec 2026). Do not merge a pull request with a red cross. If a change on `main` fails, the run opens an issue, which GitHub emails to the repository owner.

1. Work only in the confirmed Greenacre repository.
2. Confirm the current branch, commit and working-tree state before editing:

   ```sh
   git branch --show-current
   git rev-parse --short HEAD
   git status --short
   ```

3. Inspect the existing component and every CSS rule that affects it before making a change. Later page-level or `stage` rules may override earlier rules.
4. Make the smallest change that satisfies the requirement. Do not reformat or rewrite unrelated working markup.
5. Use British English in website copy. Do not use em dashes.
6. Review the change at desktop, tablet and true-mobile widths.
7. Check the diff before committing:

   ```sh
   git diff --check
   git diff
   ```

8. Commit one approved task at a time. Push to `main` only after approval.
9. Inspect the deployed GitHub Pages site before beginning the next task.

The recovery tag `known-good-baseline-2026-09-03` must be preserved.

## 2. Reusing an existing section

When adding a section that should match another section:

1. Find the closest existing section in the rendered site and its source file.
2. Copy only that section's semantic HTML structure.
3. Reuse its existing classes. Do not duplicate the CSS under a new class name unless the new section genuinely needs different behaviour.
4. Replace headings, copy, links, image paths and accessible labels.
5. Keep heading order logical. A normal page should have one `h1`, followed by `h2` section headings and `h3` subsections where needed.
6. Check the sections immediately before and after the new section. Preserve the established green, cream, white and accent colour rhythm.
7. Test text wrapping, grid collapse, image cropping and spacing at all three responsive ranges.

The homepage has bespoke styles in `index.html`. Internal pages should prefer the shared patterns documented in `STYLE-INDEX.md`.

## 3. Removing or moving a section

Before removing a section, check for:

- navigation or in-page links pointing to its `id`
- JavaScript selectors that reference its classes or elements
- content that does not exist on another appropriate page
- a background transition that will change when two formerly separated sections become adjacent

Remove only the section and references that become invalid. Do not remove shared CSS merely because one instance has gone. Confirm that the selector is unused across the whole repository first.

When moving a section, preserve its complete component markup and any accessibility attributes. Recheck cascade order because page-level selectors can depend on document position.

## 4. Adding a staff member

The staff roster is in `our-school/our-team/index.html`. Original staff photographs are in `assets/images/team/`; the page now serves smaller WebP copies from `assets/images/optimized/`.

Add the new person to the appropriate `.team-grid-v2` using the existing card structure:

```html
<article class="team-person-v2">
  <div class="team-avatar-v2">
    <img
      src="../../assets/images/optimized/team-example-name.webp"
      alt="Ms. Example Name"
      loading="lazy"
      decoding="async"
    />
  </div>
  <div class="team-copy-v2">
    <h4>Ms. Example Name</h4>
    <p>Role title</p>
  </div>
</article>
```

Use the person's agreed display name and role. Keep titles and capitalisation consistent with neighbouring cards. If no role is shown for others in that group, follow the existing group pattern.

## 5. Removing or updating a staff member

To remove a staff member:

1. Remove only that person's `.team-person-v2` article.
2. Confirm that the remaining grid closes correctly and no empty category remains.
3. Remove the photograph only after confirming that no other page references it:

   ```sh
   rg "image-file-name" .
   ```

To change a name or role, update the visible text and the image `alt` text where appropriate. Do not rename the image unless there is a clear maintenance benefit, since renaming also requires updating every reference.

## 6. Staff photograph standard

Original staff photographs use square PNG files, normally `570 × 570` pixels, with transparent backgrounds. Match that established format when preparing a replacement, then export a WebP copy for the website at `384 × 384` pixels (three times the largest displayed portrait, so it stays sharp on high-density screens), preserving transparency.

- Use a square crop with the face positioned consistently with neighbouring portraits.
- Keep the transparent background and existing visual treatment.
- Use a concise, lowercase filename. Use hyphens where needed, for example `eh-nyaw.png`.
- Do not stretch a portrait or change its aspect ratio in HTML.
- Optimise the file without visibly reducing quality.
- Keep the `<img>` attributes `loading="lazy"` and `decoding="async"`, except in the Leadership group, which is open when the page loads: its photos have no `loading="lazy"` so they show straight away.
- Set useful alternative text to the staff member's displayed name.

**Uploaded photos must match the rest of the website (George, 29 October 2026).** Any new or replacement photo is served in the same size, format and quality as the photos already in that place, so no single photo is slower to appear than its neighbours. For staff portraits that means a `384 × 384` WebP with transparency at quality 90, roughly 20-40 KB. Compare the new file's size with its neighbours in `assets/images/optimized/` before publishing; a file several times larger (for example a 140 KB portrait) has been saved lossless or oversized and needs re-saving. The same applies to every other photo: match the dimensions and file size of the photos it sits beside.

For a straightforward replacement, update both the original and its corresponding served WebP copy. Updating only the original PNG will not change the visible portrait. Retaining the served filename avoids changing the HTML, but use a cache-busting version when checking a replacement. After replacement, check the portrait on a normal desktop display and a real or accurately emulated mobile display.

The homepage hero uses the WebP `assets/images/optimized/home-hero-seedlings-v3-colour-v1.webp` (from the JPEG of the same name, which stays as the social-sharing image), preloaded in the homepage `<head>`; update both references if it changes. Existing efficient WebP photos in `current-site/` and `homepage-embedded/` remain in use. Original files are retained for future editing.

Photos and logos below the first screen load only as the visitor scrolls near them: `<img>` tags use `loading="lazy"`, and the homepage's lower background photos carry `data-photo-wait` (lifted by `assets/motion.js`). Leave the top photo of each page loading straight away. The site loads only the Comfortaa Google font; headings and body text use system fonts.

The header crest and footer accreditation logos are served as small WebP copies from `assets/images/optimized/logos/` (sized for their displayed height at high-density screens). The original PNG logos are retained unchanged. When a logo is replaced, export a new copy at the same height and keep its `width` and `height` attributes in the footer markup in step with the new file.

Ordinary content photography is standardised by the "Content photos" section of `assets/site.css`. These frames use a responsive 3:2 ratio with `object-fit: cover`; source images do not need to share that ratio. The homepage is deliberately separate. The Head of School portrait and the full-width swimming-pool image are intentional composition-led exceptions. When adding a normal content photo, reuse `.current-school-photo` rather than introducing a page-specific height or aspect ratio. If the shared photo stylesheet changes, update its cache-version query consistently on every page that loads it.

Staff groups use native HTML accordions (`details.staff-disclosure`), styled by `assets/team-accordion.css`. Leadership has the `open` attribute by default. Keep each group's stable ID so saved direct links still work. Edit its title inside `summary > h3` and its staff cards inside `.staff-panel .team-grid-v2`. `assets/team-accordion.js` supplies Expand all / Collapse all and opens groups reached by a direct link, and once the page has loaded it fetches the photos in the closed groups in the background so they appear at once when a group is opened. Individual groups still work without JavaScript. There are no staff-count labels to maintain. Staff appear as tiles (photo on top, name and role below). `assets/team-accordion.js` picks how many tiles go in each row of each group so rows come out even (for example 10 = 5 + 5, 7 = 4 + 3) and the CSS centres them, so adding or removing a person needs no layout change.

## 7. Links and GitHub Pages paths

The draft site is deployed under `/greenacre-website-draft/`, not at the GitHub account root. A bare root link such as `href="/"` can therefore be wrong on GitHub Pages.

Existing internal navigation uses `data-path` attributes with `assets/site-routing-mobile-nav.js` to account for the deployment base. When maintaining an existing navigation link, preserve its `data-path` attribute and follow the established pattern.

For ordinary content links:

- inspect how equivalent links work from both the homepage and nested pages
- avoid device-specific or JavaScript-only fixes
- verify the link from the GitHub Pages deployment, not only a local preview
- ensure the approach remains sensible when the site later moves to its live domain

External links should use a complete `https://` URL. Links opening a new tab should retain `rel="noopener noreferrer"`.

## 8. Shared headers, navigation and footers

The header and footer markup lives only in `partials/header.html` and `partials/footer.html`. Edit the partial, run `python3 scripts/build-shared.py`, then `python3 scripts/check-site.py`. Use `{{ROOT}}` for links to site files and `{{HOME}}` for links to the homepage; the script fills in the right relative path for each page.

Header and navigation styling is in the "Header" and "Navigation" sections of `assets/site.css`; `assets/site-routing-mobile-nav.js` controls deployment-aware navigation and mobile state. Do not create another navigation implementation or change header height while making a text-only adjustment.

Footer styling belongs in the "Footer" section of `assets/site.css`. Do not introduce page-specific footer styling. Check accreditation logos, school details and the homepage link after any footer edit.

## 9. Responsive verification

Treat desktop, tablet and true mobile as separate layouts.

At minimum, verify:

- desktop navigation fits without wrapping or collision above the `981px` breakpoint
- dropdowns remain aligned and usable with mouse and keyboard
- the tablet menu opens, closes and identifies the current section correctly
- the true-mobile menu, typography and card grids do not overlap
- images remain correctly cropped and do not distort
- fixed footer content does not obscure page content
- focus states and link targets still work

Narrowing a desktop browser is useful, but it does not replace checking a real phone for routing, viewport and touch behaviour.

## 10. Final checks for routine updates

Before requesting approval, confirm:

- only intended files changed
- no placeholder text or abbreviated source was introduced
- headings and British English copy are correct
- all edited image and link paths resolve
- desktop, tablet and mobile layouts were checked
- unrelated pages did not inherit a shared-style regression
- `git diff --check` reports no whitespace errors
- the complete diff is small enough to review confidently

After deployment, inspect the actual GitHub Pages URL and the affected nested page before considering the update complete.

## 11. Term clubs catalogue

`eca/index.html` is rebuilt every evening from GreenSIMS (see "Pages updated from GreenSIMS" below): the club list, day counts and the term label ("2026-27 Term 1 Clubs") follow the newest clubs term in GreenSIMS. Change clubs in GreenSIMS, not in this HTML. Each club's group (its coloured tag and the Activity filter) is its category in GreenSIMS, shown under GreenSIMS's own name: Sport, Arts & Crafts, Performing Arts, Academic, Recreation or Childcare (George, 29 Dec 2026). To move a club to another group, change its category in GreenSIMS. Colours are set per category in `assets/term-clubs.css`; a category GreenSIMS adds later still shows, in grey, and the evening run says so until it is added to `CATEGORIES` in `scripts/greensims/update-from-greensims.py` and given a colour. New category names also need translating (the evening run's issue lists them).

`assets/term-clubs.js` only filters the existing HTML by year, day and activity. Native `details` elements make descriptions available without JavaScript. The Friday collection note and the link from `learning/clubs-ecas/index.html` stay as they are.

## 12. Secondary family resources

The Secondary page banner ("Parent Information 2026/27") is the only link to `academics/secondary-information/`. The school also shares that link directly with families. It is hidden on purpose: `noindex, nofollow`, not in the sitemap or menu, and English only (`ENGLISH_ONLY` in `scripts/translations/languages.py`; George, 22 Dec 2026). Since 22 Dec 2026 it uses the standard page design (page banner, Key Information cards and tables) with its own `assets/pages/academics-secondary-information.css`; its banner trail is written by hand because `build-shared.py` skips it. Term dates, holidays and club prices are not repeated there: it links to Calendar & Term Dates and Current Clubs instead.

`academics/secondary-start-of-year/` (the start-of-year presentation) is linked from nowhere. Its content and controls are in the inline script in its HTML page; keep all 35 slides and keyboard controls working. Its styles are scoped to `#secondary-resource` in `assets/secondary-presentation.css`. Keep dates, tutor assignments, contact details and club arrangements current when updating these resources.

## Fees and calendar PDF viewer

The School Fees page (`documents/fees/`) and School Calendar page (`documents/calendar/`) draw the PDF's pages straight onto the page with Mozilla's PDF.js (`assets/pdf-pages.js`, library in `assets/vendor/pdfjs-4.10.38/`, Apache 2.0 licence). To update either, replace the PDF in `assets/documents/` and its checksum in `assets/documents/originals.json`; the page needs no other change. If the PDF cannot be drawn, the page asks visitors to use Open PDF or Download PDF.

## School calendar PDF

The calendar is kept by hand: it is not connected to GreenSIMS (switched off 20 Dec 2026 until GreenSIMS's calendar is ready), and the website has no live Google calendar links for now. `assets/documents/calendar-2026-27.pdf` is built from `scripts/calendar/calendar-2026-27.json` (months, terms and coloured dates). To change a date or make next year's calendar, copy or edit that file, then run `python3 scripts/calendar/build-calendar.py scripts/calendar/<file>.json` with Google Chrome installed, and update the PDF's sha256 and bytes in `assets/documents/originals.json`. The crest comes from `assets/images/greenacre-logo.png`; the Comfortaa font files are in `scripts/calendar/fonts/` (SIL Open Font Licence).

## Job vacancies (George, 18 November 2026)

This is the agreed layout for every future job. Do not redesign it per job.

- `work-with-us/index.html` has a "Current vacancies" section at the top. Each open job is one `<article class="vacancy-card">` (title, one-sentence summary in the posting's own words, chips for start date and full/part time, a "View job details" button). No salary chip on the card; the salary is on the job page.
- Each job has its own page at `work-with-us/<job-name>/index.html`. Copy the newest job page (or, if none is open, the Secondary Science Teacher page from git history, removed 29 Dec 2026) and change the words, the "At a glance" box and the `job-data` JobPosting script in the head (title, description, datePosted, salary). The breadcrumb is added by `scripts/build-shared.py`.
- The PDF is not the posting George sends as is. Rebuild it from a print template: copy `scripts/vacancies/secondary-science-teacher.html` (kept as the template), use the same words as the job page, print it with Chrome to `assets/documents/vacancy-<job-name>.pdf` (A4, no margins, background graphics on), check the page break, and add the file to `assets/documents/originals.json`.
- Applications go to `recruitment@greenacre.ac.th`. There is no closing date: George asks for a job to be removed when it is filled.
- Keep wording close to George's posting; list any wording changes for him. No em or en dashes on the site.

To remove a filled job: delete its card, its `work-with-us/<job-name>/` folder, its PDF and its `originals.json` entry, then run the checks (`update-search-metadata.py` also refreshes `sitemap.xml`). Keep the vacancies section itself. With no cards left it shows "No positions advertised at the moment" and an invitation to send a CV to the recruitment email, by itself. `scripts/check-site.py` fails if a job page is left without a card.

## Pages updated from GreenSIMS (December 2026)

Two pages keep themselves up to date from GreenSIMS, the school's own system: the clubs page (`eca/`) and the lunch menu (`documents/lunch-menu/`). Our Team (`our-school/our-team/`) is switched off (George, 22 Dec 2026) and edited by hand. The calendar is switched off (George, 20 Dec 2026, until GreenSIMS's calendar is ready) and is kept by hand; see School calendar PDF above. Every evening at 19:00 Bangkok the GitHub workflow `.github/workflows/greensims-feed.yml` runs `scripts/greensims/update-from-greensims.py`, which reads GreenSIMS's public website feed (read only; it holds no student or parent details), rewrites those pages in their existing design, runs the site checks and publishes. To change any of these, change GreenSIMS: hand edits to these parts of the pages are replaced the next evening. Our Team, fees, job vacancies and the calendar are not part of this and stay manual.

- Nothing is published from a part of the feed that is missing, empty or looks wrong (for example clubs or staff suddenly under half of what the page shows); that page stays as it was, and the run opens an issue, which GitHub emails to the repository owner. The same happens if GreenSIMS cannot be reached two evenings running, or if the feed's `feed_version` is not 1.
- Our Team (switched off 22 Dec 2026; to switch back on, add the `team` line back to the list of parts in `main()`). Staff photos: GreenSIMS makes them in the site's style (square, see-through corners, usually 570 px). The website keeps its own copy of each (`scripts/greensims/team-photos.json` maps each staff key to its photo file and GreenSIMS address) and downloads a photo only when its GreenSIMS address changes, saving it as a 384 px WebP (`team-<key>-gs-<code>.webp`), so Our Team never depends on GreenSIMS being up. A person with no photo in GreenSIMS (new, or removed on purpose) shows the line-person placeholder, never an old photo.
- Website-only names and titles (Our Team, only used if it is switched back on): `scripts/greensims/team-website-names.json` sets how a few staff appear on Our Team when George wants it different from GreenSIMS (for example Ms Tippawan (Tip)). Everyone else comes straight from GreenSIMS.
- Lunch menu: the menu PDF (`assets/documents/lunch-menu.pdf`) is rebuilt from the page by `scripts/lunch/build-lunch-pdf.py` whenever the menu changes, so the download always matches the website (needs Chrome).
- Calendar (switched off for now): the script still holds the calendar code. To switch it back on, add the `calendar` line back to the list of parts in `main()` (the comment there shows it). It then rebuilds the PDF (with `scripts/calendar/build-calendar.py`, same layout) only when GreenSIMS's term dates, holidays, public holidays or INSET days change, and shows next year's PDF as soon as GreenSIMS has next year's dates. The live Google calendar section was removed from `parent-information/calendar-term-dates/` at the same time; it is in git history (PR #77) if wanted back.
- To run it by hand: Actions > Update website from GreenSIMS > Run workflow. To test changes to the script without touching the live site: `python3 scripts/greensims/update-from-greensims.py --feed scripts/greensims/test/sample-feed.json --no-photos --no-pdf --today 2026-12-10`, then `git diff` and `git checkout -- .`.

## Other languages (December 2026)

The site also comes in Thai (`th/`), Russian (`ru/`), Hebrew (`he/`, right to left), French (`fr/`) and German (`de/`). These folders are **generated**: never edit them by hand.

- Translations live in `translations/<language>/<page>.json`, each one stored against the exact English text it translates. If the English changes, the old translation no longer matches, so a translated page can never show out-of-date wording.
- After changing any English page, run `python3 scripts/translations/build-translations.py`, then `scripts/update-search-metadata.py`. If English text has no translation yet, the build stops and lists it. To fill the gaps, run `build-translations.py --todo <language>`, translate `translations/todo-<language>.txt` (keep the `<1>…</1>` markers), and then run `build-translations.py --merge <language> <file>`.
- Clubs (`eca/`) and the lunch menu come from GreenSIMS every night. On those two pages new or changed text shows in English until it is translated, and the nightly job opens one issue ("Language versions: new clubs or lunch text to translate") to say so. Term names such as "2026-27 Term 2" are translated automatically.
- Pages that are English only: `academics/secondary-information/`, `academics/secondary-start-of-year/`, and Work With Us with every job page under it, now and future (George: English is not optional for candidates). See `scripts/translations/languages.py`.
- Words made by page scripts (menu button, club counts, "Expand all", the enquiry form's messages, the PDF viewer and the testimonial pause button) have a small dictionary per language inside each script.
- Styles use start/end (logical) properties rather than left/right, so Hebrew mirrors automatically. Write new CSS the same way, for example `margin-inline-start` rather than `margin-left`. Hebrew-only fixes go in `assets/translations.css`.
- `scripts/check-site.py` runs `build-translations.py --check`.

## New school year checklist (each summer, before September)

Most of the site is not tied to a year, but these parts are. Work through them once the next year's documents are ready (the clubs term and lunch menu follow GreenSIMS by themselves):

1. **Fees:** replace `assets/documents/fees-2026-27.pdf` with the new year's PDF (rename it for the new year, update every link to it, its `originals.json` entry and its built-in title; see Fees and calendar PDF viewer). Check the fees wording on `admissions/fees/` and `admissions/faqs/`.
2. **Calendar:** make the new year's `scripts/calendar/calendar-<year>.json`, build its PDF with `build-calendar.py`, and point `documents/calendar/` and `parent-information/calendar-term-dates/` at it. Replace the "School Calendar 2027/28" coming-soon card with the year after.
3. **Year numbers in text:** search the English pages for the old year (for example `2026/27` and `2026-27`) and update each one: learning pages, Key information, Calendar and term dates, Clubs and ECAs.
4. **Secondary Parent Information** (`academics/secondary-information/`): refresh the whole page for the new year, and the "Parent Information" button label on the Secondary page.
5. **Footer logos:** check the accreditation logos are still right (for example the ISQM "candidate school" logo once the school is accredited). They are in `partials/footer.html`; run `build-shared.py` after a change.
6. **Jobs:** remove any filled jobs (see Job vacancies).
7. **Translations:** every changed English line needs its five translations (see Other languages), then run all the checks in section 10.

No yearly change needed:

- **Lunch menu:** the page and its PDF (`assets/documents/lunch-menu.pdf`) both come from GreenSIMS's lunch menu, and the PDF is remade every time the menu changes. They are right as long as the menu in GreenSIMS is right.
- The enquiry form's "Hoped-for start" choices are the next three term starts (January, April, August), worked out from today's date by `assets/enquiry-form.js`. If the term start months ever change, edit `TERM_MONTHS` there.
