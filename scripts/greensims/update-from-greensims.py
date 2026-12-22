#!/usr/bin/env python3
"""Update the website from the GreenSIMS website feed (clubs and lunch menu).
The Our Team and calendar parts are switched off for now (see main()).

Usage:
  python3 scripts/greensims/update-from-greensims.py              # fetch the live feed and update pages
  python3 scripts/greensims/update-from-greensims.py --feed F.json # use a saved feed instead (testing)

Runs every evening from .github/workflows/greensims-feed.yml. GreenSIMS is the
only source for these two pages: change the clubs or menu in GreenSIMS,
not here. Our Team, fees, vacancies and the calendar stay manual and are not touched.

Safety rules (agreed with GreenSIMS, December 2026):
- A page is only rewritten from a part of the feed that is present and valid.
  A missing, empty or broken part leaves that page exactly as it was.
- feed_version must be 1; anything else changes nothing and fails the run.
- Clubs or staff shrinking to under half of what the page shows is treated as
  a mistake: the page is kept and the run fails so someone looks.
- If the feed cannot be read two evenings running, the run fails (GitHub emails).
Needs only Python 3, plus Pillow for new staff photos and Chrome for the calendar PDF.
"""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import argparse, calendar as cal, hashlib, html, io, json, os, re, subprocess, sys, time, urllib.request

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
FEED_URL = 'https://gsfgjudvrhouzmlhweuz.supabase.co/rest/v1/rpc/v02_website_feed'
# GreenSIMS's public browser key: read only and safe to publish (it is in every GreenSIMS page).
FEED_KEY = 'sb_publishable_zZN6e_QSn0BPpbYQFjuE-w_bys-ssVK'
STATE = HERE / 'state.json'
BANGKOK = timezone(timedelta(hours=7))

notes, problems = [], []  # notes: what changed; problems: why the run should fail


def esc(text):
    return html.escape(str(text), quote=True)


def write_if_changed(path, text):
    path = ROOT / path
    if path.read_text() == text:
        return False
    path.write_text(text)
    return True


def replace_between(source, start, end, new, path):
    """Replace from the first start marker up to the end marker (which must appear once)."""
    i, j = source.find(start), source.find(end)
    if i < 0 or j < 0 or source.count(end) != 1 or j < i:
        raise ValueError(f'{path}: page layout not recognised ({start[:40]!r}); left unchanged')
    return source[:i] + new + source[j:]


# --------------------------------------------------------------------------- feed

def fetch():
    req = urllib.request.Request(FEED_URL, data=b'{}', method='POST', headers={
        'apikey': FEED_KEY, 'Content-Type': 'application/json', 'User-Agent': 'greenacre-website-update'})
    last = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode())
        except Exception as e:  # network, HTTP or JSON error
            last = e
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(f'Could not read the GreenSIMS feed: {last}')


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {'failed_runs': 0}


def save_state(state):
    old = STATE.read_text() if STATE.exists() else ''
    new = json.dumps(state, indent=2) + '\n'
    if new != old:
        STATE.write_text(new)


# --------------------------------------------------------------------------- clubs

DAYS = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday']
ACTIVITY_LABEL = {'care': 'Early Years care', 'thai': 'Thai culture', 'sport': 'Sport & movement', 'music': 'Music',
                  'nature': 'Nature', 'arts': 'Arts & crafts', 'thinking': 'Thinking & learning'}
CATEGORY_ACTIVITY = {'Sporty': 'sport', 'Creative': 'arts', 'STEM': 'thinking', 'Calm & games': 'thinking',
                     'Language & culture': 'thai', 'Academic': 'thinking'}
KEYWORDS = [('care', r'childcare|\bcare\b'), ('thai', r'\bthai\b'), ('music', r'music|choir|band|guitar|ukulele'),
            ('nature', r'garden|nature|plant|eco'),
            ('sport', r'sport|swim|football|yoga|dance|fitness|rugby|basketball|tennis|netball|badminton|athletic|movement|martial|gymnast'),
            ('arts', r'\bart\b|arts|draw|sketch|craft|mosaic|manga|cartoon|colour|paint|flower|bead|clay|origami|design')]


def club_title(raw):
    return re.sub(r'^\s*Sport\s*-\s*', '', raw).strip()


def leader_name(raw):
    return re.sub(r'\b(Mr|Ms|Mrs|Miss|Dr)\.\s*', r'\1 ', (raw or '').strip())


def club_activity(title, category, known):
    if title in known:
        return known[title]
    if category in CATEGORY_ACTIVITY:
        return CATEGORY_ACTIVITY[category]
    for activity, pattern in KEYWORDS:
        if re.search(pattern, title, re.I):
            return activity
    return 'thinking'


def year_codes(years):
    return ['fs1' if y == -1 else 'fs2' if y == 0 else str(y) for y in sorted(set(years))]


def year_label(years):
    ys = sorted(set(years))
    if ys == [-1, 0]:
        return 'FS1 & FS2'
    name = lambda y: 'FS1' if y == -1 else 'FS2' if y == 0 else f'Year {y}'
    if len(ys) == 1:
        return name(ys[0])
    if ys == list(range(ys[0], ys[-1] + 1)):
        if ys[0] >= 1:
            return f'Years {ys[0]}-{ys[-1]}'
        return f'{name(ys[0])} to {name(ys[-1])}'
    return ', '.join(name(y) for y in ys)


def price_label(raw):
    m = re.fullmatch(r'\s*(\d[\d,]*)\s*THB\s*', raw or '')
    return f'THB {m.group(1)}' if m else (raw or '').strip()


def club_html(item, known):
    title = club_title(item['title'])
    activity = club_activity(title, item.get('category'), known)
    meta = f'<span>{esc(year_label(item["years"]))}</span>'
    if price_label(item.get('price')):
        meta += f'<span>{esc(price_label(item.get("price")))}</span>'
    paras = [p.strip() for p in re.split(r'\n\s*\n|\n', item.get('description') or '') if p.strip()]
    desc = ''.join(f'<p>{esc(p)}</p>' for p in paras)
    leader = leader_name(item.get('leader'))
    teacher = f'<p class="club-teacher"><strong>Teacher:</strong> {esc(leader)}</p>' if leader else ''
    return (f'<details class="term-club club--{activity}" data-activity="{activity}" data-years="{",".join(year_codes(item["years"]))}">'
            f'<summary><span class="club-summary"><span class="club-tag">{esc(ACTIVITY_LABEL[activity])}</span>'
            f'<span class="club-name">{esc(title)}</span><span class="club-meta">{meta}</span></span>'
            f'<span class="club-toggle" aria-hidden="true">+</span></summary>'
            f'<div class="club-description">{teacher}{desc}</div></details>\n')


def build_clubs(part):
    path = 'eca/index.html'
    items = part.get('items') or []
    term, year = (part.get('term_label') or '').strip(), (part.get('year_label') or '').strip()
    if not items or not term or not year or any(not i.get('title') or i.get('weekday') not in range(1, 6) or not i.get('years') for i in items):
        problems.append('Clubs: the feed has no clubs or is incomplete; the clubs page was left as it was.')
        return
    source = (ROOT / path).read_text()
    known = json.loads((HERE / 'club-activities.json').read_text())
    now = source.count('<details class="term-club')
    if len(items) < now / 2:
        problems.append(f'Clubs: the feed lists {len(items)} clubs but the page shows {now}; page kept. Check GreenSIMS.')
        return
    order = lambda i: (min(i['years']), max(i['years']), club_title(i['title']).lower())
    used_days = sorted({i['weekday'] for i in items} | {1, 2, 3, 4})
    sections = ''
    for d in used_days:
        day = [i for i in items if i['weekday'] == d]
        n = len(day)
        name = DAYS[d - 1]
        sections += (f'<section class="clubs-day" data-day="{name}" aria-labelledby="clubs-{name}"><h2 id="clubs-{name}">'
                     f'{name.title()} <span class="day-count">{n} {"club" if n == 1 else "clubs"}</span></h2><div class="clubs-grid">\n'
                     + ''.join(club_html(i, known) for i in sorted(day, key=order)) + '</div></section>\n')
    new = replace_between(source, '<section class="clubs-day"', '<aside class="clubs-friday">', sections, path)
    label = f'{year} {term}'
    new = re.sub(r'\d{4}-\d{2} Term \w+( Clubs)', lambda m: label + m.group(1), new)
    new = re.sub(r'(Browse Greenacre’s )\d{4}-\d{2} Term \w+', lambda m: m.group(1) + label, new)
    new = re.sub(r'(for this selection in )Term \w+', lambda m: m.group(1) + term, new)
    new = re.sub(r'(<p id="club-results"[^>]*>)\d+ club sessions', lambda m: f'{m.group(1)}{len(items)} club sessions', new)
    if write_if_changed(path, new):
        notes.append(f'Clubs: updated ({label}, {len(items)} clubs).')
    # The Clubs & ECAs page links to the current term's clubs by name.
    intro = 'learning/clubs-ecas/index.html'
    text = (ROOT / intro).read_text()
    write_if_changed(intro, re.sub(r'(View )\d{4}-\d{2} Term \w+( Clubs)', lambda m: m.group(1) + label + m.group(2), text))
    for i in items:
        t = club_title(i['title'])
        if t not in known:
            notes.append(f'Clubs: new club "{t}" shown as {ACTIVITY_LABEL[club_activity(t, i.get("category"), known)]}; '
                         f'add it to scripts/greensims/club-activities.json to choose another colour.')


# --------------------------------------------------------------------------- lunch menu

WEEKDAY = {1: ('mon', 'monday', 'Monday', 'food-bowl-steam'), 2: ('tue', 'tuesday', 'Tuesday', 'food-cooking-pot'),
           3: ('wed', 'wednesday', 'Wednesday', 'food-grains'), 4: ('thu', 'thursday', 'Thursday', 'food-bowl-food'),
           5: ('fri', 'friday', 'Friday', 'food-orange-slice')}
# The menu printed in assets/documents/lunch-menu-2026-27*.pdf. Once GreenSIMS's menu differs from it,
# the "original PDF" buttons are taken off the page so families never get an out-of-date menu.
PDF_MENU_SHA256 = '20a2c4e68cfb9aa1245c3e1924403ba7f797fa6302131b462b31fa3549dd54e4'
ICON = '<svg class="lunch-icon" aria-hidden="true" focusable="false"><use href="#{}"/></svg>'


def number_words(n):
    return ['', 'one', 'two', 'three', 'four'][n] if n < 5 else str(n)


def build_lunch(part):
    path = 'documents/lunch-menu/index.html'
    weeks = sorted(part.get('weeks') or [], key=lambda w: w.get('week', 0))
    name = (part.get('name') or '').strip()
    if not name or not weeks or any(not w.get('days') or any(not d.get('main') or d.get('weekday') not in WEEKDAY for d in w['days']) for w in weeks):
        problems.append('Lunch menu: the feed menu is missing or incomplete; the page was left as it was.')
        return
    source = (ROOT / path).read_text()
    kicker = re.search(r'<p class="kicker">([^<]*)</p><h2 id="week-1-title">', source)
    kicker = kicker.group(1) if kicker else 'Greenacre'
    m = re.search(r'\d{4}/\d{2}', name)
    if m:
        kicker = 'Greenacre / ' + m.group(0)
    n = len(weeks)
    if n == 1:
        lead = 'The same menu is served every week.'
        help_text = '<strong>Weekly menu:</strong> the same menu is served every week. Main dishes and vegetarian options are shown for each day.'
    elif n == 2:
        lead = 'The menu alternates between Week 1 and Week 2, then repeats.'
        help_text = ('<strong>Alternating weeks:</strong> Week 1 is followed by Week 2, then the cycle starts again with Week 1. '
                     'Main dishes and vegetarian options are shown for each day.')
    else:
        lead = f'The menu rotates through Weeks 1 to {n}, then repeats.'
        help_text = (f'<strong>Rotating weeks:</strong> the {number_words(n)} weekly menus run in order, then the cycle starts again with Week 1. '
                     'Main dishes and vegetarian options are shown for each day.')
    note = (part.get('note') or '').strip()
    buttons = ''.join(f'<a class="action" href="#week-{w["week"]}">Week {w["week"]}</a>' for w in weeks) if n > 1 else ''
    hero_tail = re.search(r'<section class="page-hero">.*?<h1>', source, re.S).group(0)
    out = (f'{hero_tail}{esc(name)}</h1><p>{esc(lead)}</p></div></section>\n'
           '<section class="resource-section lunch-intro"><div class="wrap">\n'
           f'<div class="resource-toolbar">{buttons}<a class="action alt" data-path="parent-information/services/" href="../../parent-information/services/">Back to Services</a></div>\n'
           f'<p class="resource-help">{help_text}</p>\n</div></section>')
    for k, w in enumerate(weeks):
        wn = w['week']
        if n == 1:
            jump = ''
        elif k < n - 1:
            jump = f'<a href="#week-{weeks[k + 1]["week"]}">Go to Week {weeks[k + 1]["week"]} &darr;</a>'
        else:
            jump = f'<a href="#week-{weeks[0]["week"]}">Go to Week {weeks[0]["week"]} &uarr;</a>'
        out += (f'<section class="lunch-week" id="week-{wn}" aria-labelledby="week-{wn}-title"><div class="wrap"><div class="lunch-week-heading">'
                f'<span class="lunch-week-badge" aria-hidden="true">{wn}</span><div><p class="kicker">{kicker}</p>'
                f'<h2 id="week-{wn}-title">Week {wn} menu</h2></div>{jump}</div><div class="lunch-days">\n')
        for d in sorted(w['days'], key=lambda d: d['weekday']):
            short, long, label, food = WEEKDAY[d['weekday']]
            veg = (d.get('vegetarian') or '').strip()
            out += (f'<article class="lunch-day lunch-day--{short}" aria-labelledby="week-{wn}-{long}"><div class="lunch-day__top">'
                    f'<span class="lunch-food"><svg aria-hidden="true" focusable="false"><use href="#{food}"/></svg></span>'
                    f'<h3 id="week-{wn}-{long}">{label}</h3></div><div class="lunch-meal"><h4>{ICON.format("food-fork-knife")}Main dish</h4>'
                    f'<p>{esc(d["main"].strip())}</p></div>')
            if veg:
                out += (f'<div class="lunch-meal lunch-vegetarian"><h4>{ICON.format("food-leaf")}Vegetarian</h4><p>{esc(veg)}</p></div>')
            out += '</article>\n'
        if note:
            out += (f'<aside class="lunch-notes" aria-labelledby="week-{wn}-notes"><div class="lunch-day__top"><span class="lunch-food">'
                    f'<svg aria-hidden="true" focusable="false"><use href="#food-carrot"/></svg></span><h3 id="week-{wn}-notes">Notes</h3></div>'
                    f'<p>{esc(note)}</p></aside>')
        out += '</div></div></section>\n'
    new = replace_between(source, '<section class="page-hero">', '<section class="resource-section lunch-original">', out, path)
    menu_hash = hashlib.sha256(json.dumps({'weeks': part['weeks'], 'note': part.get('note')}, sort_keys=True).encode()).hexdigest()
    if menu_hash != PDF_MENU_SHA256:
        new = re.sub(r'(<section class="resource-section lunch-original">.*?)<div class="resource-toolbar">.*?original PDF</a></div>', r'\1', new, count=1, flags=re.S)
        new = new.replace('<p class="kicker">School office</p><h2>Menu documents &amp; enquiries</h2>', '<p class="kicker">School office</p><h2>Lunch enquiries</h2>')
    new = re.sub(r'<title>[^<|]*\|', f'<title>{esc(name)} |', new, count=1)
    new = re.sub(r'(<meta name="description" content=")[^"]*"', lambda m: f'{m.group(1)}{esc(lead)}"', new, count=1)
    if write_if_changed(path, new):
        notes.append('Lunch menu: updated.')


# --------------------------------------------------------------------------- Our Team

SECTION_IDS = {'Leadership': 'leadership', 'Early Years & Primary Teachers': 'early-years-primary',
               'Secondary Teachers': 'secondary-teachers', 'Whole-School Teachers': 'whole-school-teachers',
               'Thai Language Teachers': 'thai-language-teachers', 'Teaching Assistants': 'teaching-assistants',
               'Administration & Support': 'administration-support'}
PLACEHOLDER = ('<div class="team-avatar-v2 team-avatar-v2--placeholder"><svg aria-hidden="true" focusable="false" viewBox="0 0 256 256" '
               'fill="currentColor"><path d="M230.92,212c-15.23-26.33-38.7-45.21-66.09-54.16a72,72,0,1,0-73.66,0C63.78,166.78,40.31,185.66,'
               '25.08,212a8,8,0,1,0,13.85,8c18.84-32.56,52.14-52,89.07-52s70.23,19.44,89.07,52a8,8,0,1,0,13.85-8ZM72,96a56,56,0,1,1,56,56A56.06,'
               '56.06,0,0,1,72,96Z"/></svg></div>')


def slug(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower().replace('&', '')).strip('-')


def team_photo(person, photos, fetch_photos):
    """The served photo file for a person (None = the no-photo placeholder).

    GreenSIMS changes photo_url whenever a photo changes, so a photo is only downloaded when its
    address is new. A copy is kept with the site, so Our Team never depends on GreenSIMS being up.
    photo_url null means no photo (new staff, or removed on purpose): show the placeholder, never an old photo."""
    key, url = person['key'], person.get('photo_url')
    entry = photos.get(key)
    if not fetch_photos:
        return entry['file'] if entry and entry.get('url', '') is not None else None
    if not url:
        if entry and entry.get('url', '') is not None:
            notes.append(f'Our Team: {person["name"]} has no photo in GreenSIMS; showing the placeholder.')
        if entry:
            entry['url'] = None
        return None
    if entry and entry.get('url') == url:
        return entry['file']
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'greenacre-website-update'}), timeout=60) as r:
            raw = r.read()
    except Exception as e:
        keep = entry and entry.get('url') is not None
        notes.append(f'Our Team: could not fetch the photo for {person["name"]} ({e}); kept {"the current photo" if keep else "the placeholder"}, will try again tomorrow.')
        return entry['file'] if keep else None
    digest = hashlib.sha256(raw).hexdigest()
    if entry and entry.get('source_sha256') in (None, digest):
        # Same picture at a new address (or the first look at it): keep the website's approved copy.
        entry.update(source_sha256=digest, url=url)
        return entry['file']
    from PIL import Image  # only needed for a new or changed photo
    im = Image.open(io.BytesIO(raw)).convert('RGBA')
    side = min(im.size)  # GreenSIMS photos are already square; this only guards against an odd one
    im = im.crop(((im.width - side) // 2, (im.height - side) // 2, (im.width + side) // 2, (im.height + side) // 2))
    if side > 384:
        im = im.resize((384, 384), Image.LANCZOS)
    name = f'team-{key}-gs-{digest[:8]}.webp'
    im.save(ROOT / 'assets/images/optimized' / name, 'WEBP', quality=80, method=6)
    photos[key] = {'file': name, 'source_sha256': digest, 'url': url}
    notes.append(f'Our Team: {"new" if not entry else "updated"} photo for {person["name"]} from GreenSIMS.')
    return name


def person_html(person, section, photo, eager):
    name = esc(person['name'])
    role = (person.get('job_title') or '').strip()
    if role.lower() == section.rstrip('s').lower():
        role = ''  # the heading already says it (Teaching Assistants, Thai Language Teachers)
    if photo:
        lazy = '' if eager else ' loading="lazy"'
        avatar = f'<div class="team-avatar-v2"><img src="../../assets/images/optimized/{photo}" alt="{name}"{lazy} decoding="async"/></div>'
    else:
        avatar = PLACEHOLDER
    role_html = f'<p>{esc(role)}</p>' if role else ''
    return f'<article class="team-person-v2">{avatar}<div class="team-copy-v2"><h4>{name}</h4>{role_html}</div></article>'


def build_team(part, fetch_photos):
    path = 'our-school/our-team/index.html'
    people, sections = part.get('people') or [], part.get('sections') or []
    if not people or not sections or any(not p.get('key') or not p.get('name') or p.get('section') not in sections for p in people):
        problems.append('Our Team: the feed staff list is missing or incomplete; the page was left as it was.')
        return
    source = (ROOT / path).read_text()
    now = source.count('<article class="team-person-v2">')
    if len(people) < now / 2:
        problems.append(f'Our Team: the feed lists {len(people)} staff but the page shows {now}; page kept. Check GreenSIMS.')
        return
    website_names = json.loads((HERE / 'team-website-names.json').read_text())
    people = [{**p, **website_names.get(p['key'], {})} for p in people]
    photos_file = HERE / 'team-photos.json'
    photos = json.loads(photos_file.read_text())
    out = ''
    first = True
    for section in sections:
        group = sorted((p for p in people if p['section'] == section), key=lambda p: (p.get('order') or 0, p['name']))
        if not group:
            continue
        sid = SECTION_IDS.get(section, slug(section))
        cards = ''.join(person_html(p, section, team_photo(p, photos, fetch_photos), first) for p in group)
        out += (f'<details class="staff-disclosure" id="{sid}"{" open" if first else ""}><summary><h3>{esc(section)}</h3>'
                f'<span class="staff-chevron" aria-hidden="true"></span></summary><div class="staff-panel"><div class="team-grid-v2">{cards}</div></div></details>')
        first = False
    i = source.find('<details class="staff-disclosure"')
    j = source.rfind('</details>') + len('</details>')
    if i < 0 or j < i:
        problems.append('Our Team: page layout not recognised; left unchanged.')
        return
    new = source[:i] + out + source[j:]
    photos_file.write_text(json.dumps(photos, indent=2, sort_keys=True) + '\n')
    if write_if_changed(path, new):
        notes.append(f'Our Team: updated ({len(people)} staff).')


# --------------------------------------------------------------------------- calendar

def weekdays(first, last):
    d = date.fromisoformat(first)
    while d <= date.fromisoformat(last):
        if d.weekday() < 5:
            yield d
        d += timedelta(days=1)


def runs(days):
    """Sorted weekdays -> 'a' or 'a/b' entries, one per Monday-Friday run (the dates file's style)."""
    out, days = [], sorted(days)
    k = 0
    while k < len(days):
        start = end = days[k]
        while k + 1 < len(days) and days[k + 1] == end + timedelta(days=1) and days[k + 1].weekday() > end.weekday():
            k += 1
            end = days[k]
        out.append(start.isoformat() if start == end else f'{start.isoformat()}/{end.isoformat()}')
        k += 1
    return out


def calendar_data(year):
    terms = year.get('terms') or []
    if not terms or not year.get('label') or not year.get('starts_on'):
        raise ValueError('incomplete year')
    public, training, holiday = set(), set(), set()
    for item in year.get('dates') or []:
        target = {'public-holiday': public, 'inset': training, 'holiday': holiday, 'half-term': holiday}.get(item.get('kind'))
        if target is not None:
            target.update(weekdays(item['first_day'], item['last_day']))
    for t in terms:
        if t.get('half_term'):
            holiday.update(weekdays(t['half_term']['first_day'], t['half_term']['last_day']))
    holiday -= public | training
    first_days = sorted(date.fromisoformat(t['first_day']) for t in terms)
    start = date.fromisoformat(year['starts_on'])
    months = []
    for k in range(12):
        y, m = start.year + (start.month - 1 + k) // 12, (start.month - 1 + k) % 12 + 1
        lo, hi = date(y, m, 1), date(y, m, cal.monthrange(y, m)[1])
        inside = [t['label'] for t in terms if date.fromisoformat(t['first_day']) <= hi and date.fromisoformat(t['last_day']) >= lo]
        label = '/'.join([inside[0]] + [x.split()[-1] for x in inside[1:]]) if inside else ''  # e.g. Term 2/3
        months.append({'month': f'{y}-{m:02d}', 'term': label})
    # A month with no school days takes the name of the term before it (or after it, at the start of the year).
    for k, mo in enumerate(months):
        if not mo['term']:
            mo['term'] = next((x['term'] for x in reversed(months[:k]) if x['term']), '') or \
                next((x['term'] for x in months[k + 1:] if x['term']), '')
    label = year['label']  # e.g. 2026-27
    return {'title': f'School Calendar {label.replace("-", "/")}', 'output': f'assets/documents/calendar-{label}.pdf',
            'months': months,
            'days': {'public-holiday': runs(public), 'school-holiday': runs(holiday),
                     'teacher-training': runs(training), 'first-day': [d.isoformat() for d in first_days]}}


def dump_calendar(data):
    """The dates file in the same hand-written layout as before (one line per month, days wrapped)."""
    lines = ['{', f'  "title": {json.dumps(data["title"])},', f'  "output": {json.dumps(data["output"])},', '  "months": [']
    lines += [f'    {{"month": "{m["month"]}", "term": "{m["term"]}"}}' + (',' if k < len(data['months']) - 1 else '')
              for k, m in enumerate(data['months'])]
    lines += ['  ],', '  "days": {']
    kinds = list(data['days'])
    for k, kind in enumerate(kinds):
        vals = [json.dumps(v) for v in data['days'][kind]]
        lines.append(f'    "{kind}": [' + ', '.join(vals) + ']' + (',' if k < len(kinds) - 1 else ''))
    lines += ['  }', '}']
    return '\n'.join(lines) + '\n'


def calendar_pdf(year, build_pdf):
    """Rebuild one school year's dates file and PDF when its dates changed. Returns the dates data."""
    data = calendar_data(year)
    label = year['label']
    dates_file = HERE.parent / 'calendar' / f'calendar-{label}.json'
    old = json.loads(dates_file.read_text()) if dates_file.exists() else None
    if old and {k: old[k] for k in ('title', 'output', 'months')} == {k: data[k] for k in ('title', 'output', 'months')} \
            and {k: sorted(v) for k, v in old['days'].items()} == {k: sorted(v) for k, v in data['days'].items()} \
            and (ROOT / data['output']).exists():
        return data
    if not build_pdf:
        notes.append(f'Calendar: the {label} dates changed; PDF not rebuilt (--no-pdf).')
        return data
    dates_file.write_text(dump_calendar(data))
    subprocess.run([sys.executable, str(HERE.parent / 'calendar' / 'build-calendar.py'), str(dates_file)], check=True)
    pdf = ROOT / data['output']
    originals_file = ROOT / 'assets/documents/originals.json'
    originals = json.loads(originals_file.read_text())
    entry = next((o for o in originals if o['file'] == data['output']), None)
    if not entry:
        entry = {'file': data['output'], 'original_filename': 'Built by scripts/calendar/build-calendar.py'}
        originals.append(entry)
    entry['sha256'] = hashlib.sha256(pdf.read_bytes()).hexdigest()
    entry['bytes'] = pdf.stat().st_size
    originals_file.write_text(json.dumps(originals, indent=2, ensure_ascii=False) + '\n')
    notes.append(f'Calendar: {label} dates {"changed" if old else "added"}; PDF {"rebuilt" if old else "built"}.')
    return data


CARD = ('<div class="resource-card"><div><h3>School Calendar {title}</h3><p>Term dates, school holidays, public holidays and INSET days.</p></div>{action}</div>')


def build_calendar(part, today, build_pdf):
    years = part.get('years') or []
    current = next((y for y in years if y.get('starts_on', '9') <= today.isoformat() < y.get('ends_on', '0')), None)
    if not current or not re.fullmatch(r'\d{4}-\d{2}', current.get('label', '')):
        problems.append('Calendar: the feed has no school year for today; the calendar was left as it was.')
        return
    later = sorted((y for y in years if y.get('starts_on', '') >= current.get('ends_on', '9')), key=lambda y: y['starts_on'])
    built = {}
    for year in [current] + later[:1]:
        try:
            built[year['label']] = calendar_pdf(year, build_pdf)
        except (ValueError, KeyError, TypeError) as e:
            problems.append(f'Calendar: the {year.get("label")} year in the feed is incomplete ({e}); its calendar was left as it was.')
    if current['label'] not in built:
        return
    label = current['label']
    a = int(label[:4])
    next_label = f'{a + 1}-{(a + 2) % 100:02d}'
    slash = lambda l: l.replace('-', '/')
    # The calendar PDF page always shows the current year.
    page = 'documents/calendar/index.html'
    src = (ROOT / page).read_text()
    new = re.sub(r'calendar-\d{4}-\d{2}\.pdf', f'calendar-{label}.pdf', src)
    new = re.sub(r'\b\d{4}/\d{2}\b', slash(label), new)
    if write_if_changed(page, new):
        notes.append(f'Calendar: the calendar page now shows {slash(label)}.')
    # Printable calendars: this year, then next year (its PDF once GreenSIMS has it, else "To be confirmed").
    page = 'parent-information/calendar-term-dates/index.html'
    src = (ROOT / page).read_text()
    cards = CARD.format(title=slash(label), action='<a class="action" data-path="documents/calendar/" href="../../documents/calendar/">View current calendar</a>') + '\n'
    if next_label in built and (ROOT / built[next_label]['output']).exists():
        action = f'<a class="action" href="../../{built[next_label]["output"]}" target="_blank" rel="noopener noreferrer">Open PDF</a>'
    else:
        action = '<span class="action calendar-pending" aria-disabled="true">To be confirmed</span>'
    cards += CARD.format(title=slash(next_label), action=action) + '\n'
    new = replace_between(src, '<div class="resource-card">', '<p class="small-note">', cards, page)
    if write_if_changed(page, new):
        notes.append('Calendar: printable calendar cards updated.')


# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--feed', help='use this saved feed file instead of fetching')
    ap.add_argument('--no-photos', action='store_true', help='do not fetch staff photos')
    ap.add_argument('--no-pdf', action='store_true', help='do not rebuild the calendar PDF')
    ap.add_argument('--today', help='YYYY-MM-DD (testing)')
    args = ap.parse_args()
    state = load_state()
    try:
        feed = json.loads(Path(args.feed).read_text()) if args.feed else fetch()
    except Exception as e:
        if args.feed:
            raise
        state['failed_runs'] = state.get('failed_runs', 0) + 1
        save_state(state)
        print(e)
        if state['failed_runs'] >= 2:
            sys.exit(f'The GreenSIMS feed has failed {state["failed_runs"]} evenings running. The website pages were kept.')
        print('First failed evening: pages kept; will try again tomorrow.')
        return
    if feed.get('feed_version') != 1:
        sys.exit(f'GreenSIMS feed_version is {feed.get("feed_version")!r}, not 1. Nothing was changed; the website script needs updating.')
    today = date.fromisoformat(args.today) if args.today else datetime.now(BANGKOK).date()
    for name, build in (('clubs', lambda p: build_clubs(p)), ('lunch_menu', lambda p: build_lunch(p))):
        # Only clubs and the lunch menu come from GreenSIMS. Switched off and kept by hand:
        # - calendar (George, 20 Dec 2026, until GreenSIMS's calendar is ready):
        #   ('calendar', lambda p: build_calendar(p, today, not args.no_pdf))
        # - Our Team (George, 22 Dec 2026): ('team', lambda p: build_team(p, not args.no_photos))
        # To switch one back on, add its line to this list.
        part = feed.get(name)
        if not isinstance(part, dict) or not part:
            problems.append(f'{name}: missing from the feed; page kept.')
            continue
        try:
            build(part)
        except Exception as e:  # one broken part never stops the others
            problems.append(f'{name}: {e}')
    if not args.feed:
        state = {'failed_runs': 0}  # only failures are recorded, so a normal evening changes nothing
        save_state(state)
    report = '\n'.join(['Changes:'] + [f'- {n}' for n in notes or ['none']] + (['Problems:'] + [f'- {p}' for p in problems] if problems else []))
    print(report)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as f:
            f.write(report + '\n')
    if problems:
        sys.exit(1)


if __name__ == '__main__':
    main()
