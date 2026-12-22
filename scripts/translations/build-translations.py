#!/usr/bin/env python3
"""Make the Thai, Russian and Hebrew copies of the website from the English pages.

The English pages are the originals. Translations live in translations/<language>/*.json,
each mapping an English piece of text (a heading, a paragraph, a button) to its translation.
Because each translation is looked up by the exact English it was made from, a translation can
never be shown for English that has since changed:

  * On ordinary pages, any English without a translation stops the build (and check-site.py
    fails), so the translation is updated in the same change as the English.
  * On the clubs and lunch pages, which GreenSIMS rewrites every evening, new or changed wording
    is shown in English until it is translated, and the run lists it.

Usage:
  build-translations.py              rebuild th/, ru/ and he/ (run after build-shared.py)
  build-translations.py --check      read only: fail if a copy is out of date or a translation is missing
  build-translations.py --todo LANG  write the missing English pieces to translations/todo-LANG.txt
  build-translations.py --merge LANG FILE   add translations written against that list (lines "N<TAB>text")
  build-translations.py --prune      drop translations whose English is no longer on any page
"""
from pathlib import Path
import json, os, posixpath, re, shutil, sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import segments
from languages import ROOT, LANGUAGES, TRANSLATED, FROM_GREENSIMS, is_translated_page, switcher, page_url

STORE = ROOT / 'translations'
URL_ATTRS = re.compile(r'''(\s(?:href|src|data-pdf|data-src|poster|action)=")([^"]*)(")''')
SRCSET = re.compile(r'''(\s(?:srcset|imagesrcset)=")([^"]*)(")''')
SWITCH = re.compile(r'<div class="lang-switch" translate="no">.*?</div></div>', re.S)


def english_pages():
    for page in sorted(ROOT.rglob('index.html')):
        if '.git' in page.parts: continue
        rel = page.parent.relative_to(ROOT).as_posix()
        rel = '' if rel == '.' else rel
        if is_translated_page(rel):
            yield rel, page


def store_file(code, rel):
    return STORE / code / ((rel.replace('/', '--') or 'home') + '.json')


def load(code):
    table = {}
    for f in sorted((STORE / code).glob('*.json')):
        table.update(json.loads(f.read_text()))
    return table


def rewrite_url(url, rel, code):
    """English page `rel` links to `url`; the copy sits at code/rel. Link to the same target,
    or to its translated copy when there is one."""
    if not url or url.startswith(('#', '/', 'mailto:', 'tel:', 'data:', 'javascript:')) or re.match(r'^[a-z][a-z0-9+.-]*:', url, re.I):
        return url
    path, rest = re.match(r'([^?#]*)(.*)', url).groups()
    if not path:
        return url
    target = posixpath.normpath(posixpath.join(rel or '.', path))
    target = '' if target == '.' else target
    page = path.endswith('/') or path in ('.', './')
    if page and is_translated_page(target) and (ROOT / target / 'index.html').exists():
        target = posixpath.join(code, target) if target else code
    here = posixpath.join(code, rel) if rel else code
    out = posixpath.relpath(target or '.', here)
    if page and not out.endswith('/'):
        out += '/'
    return out + rest


TERM = re.compile(r'(\d{4}-\d{2}) Term (\d)')


def new_term(key, table):
    """The clubs pages name the term ("2026-27 Term 2 Clubs"); when GreenSIMS moves to a new
    term, reuse the translation of the same words for the old term, with the new year and number."""
    m = TERM.search(key)
    if not m: return None
    shape = TERM.sub('#', key)
    for old, text in table.items():
        o = TERM.search(old)
        if not o or TERM.sub('#', old) != shape: continue
        year = re.compile(o.group(1).replace('-', '-(\u2060?)'))  # Hebrew keeps the year on one line with a word joiner
        if len(year.findall(text)) != 1: continue
        joiner = year.search(text).group(1)
        rest = year.sub('\0', text)
        if len(re.findall(r'(?<!\d)' + o.group(2) + r'(?!\d)', rest)) != 1: continue
        rest = re.sub(r'(?<!\d)' + o.group(2) + r'(?!\d)', m.group(2), rest)
        rest = re.sub(r'\b1e\b', '1er', re.sub(r'\b([2-9])er\b', r'\1e', rest))  # French ordinals
        rest = re.sub(r'\bво ([13-9])-м\b', r'в \1-м', re.sub(r'\bв 2-м\b', 'во 2-м', rest))  # Russian во/в
        return rest.replace('\0', m.group(1).replace('-', '-' + joiner))
    return None


OPTION = re.compile(r'<option>([^<]*)</option>')


def localise(text, rel, code, table, missing):
    info = LANGUAGES[code]
    depth = len(rel.split('/')) if rel else 0
    root = '../' * (depth + 1)
    text = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>\s*', '', text, flags=re.S)

    def lookup(key):
        value = table.get(key)
        if value is None: value = new_term(key, table)
        if value is None: missing.append(key)
        return value
    # A drop-down choice without its own value sends its visible words; keep
    # what the school receives in English whatever language the page shows.
    text = OPTION.sub(lambda m: f'<option value="{m.group(1).replace(chr(34), "&quot;")}">{m.group(1)}</option>', text)
    text, _ = segments.apply(text, lookup)
    # Direction marks that keep "2026-27" together on Hebrew pages are for the page itself,
    # not for the browser tab title or search and sharing descriptions.
    unmark = lambda m: re.sub('[\u2060\u2066\u2069]', '', m.group(0))
    text = re.sub(r'<title>.*?</title>|\scontent="[^"]*"', unmark, text, flags=re.S)

    text = URL_ATTRS.sub(lambda m: m.group(1) + rewrite_url(m.group(2), rel, code) + m.group(3), text)
    text = SRCSET.sub(lambda m: m.group(1) + ', '.join(
        ' '.join([rewrite_url(part.split()[0], rel, code)] + part.split()[1:]) for part in m.group(2).split(',') if part.strip()
    ) + m.group(3), text)
    text = SWITCH.sub(lambda m: switcher(code, rel, root), text, count=1)
    text = re.sub(r'<html lang="en"', f'<html dir="{info["dir"]}" lang="{code}"', text, count=1)
    font = info.get('font')
    extra = f'<link href="{root}assets/translations.css" rel="stylesheet"/>\n'
    if font:
        extra = f'<link href="https://fonts.googleapis.com/css2?family={font}&amp;display=swap" rel="stylesheet"/>\n' + extra
    text = text.replace('</head>', extra + '</head>', 1)
    note = (f'<aside class="translation-note" role="note"><p>{info["note"]} '
            f'<a href="{page_url("en", rel, root)}" hreflang="en">{info["read_english"]}</a></p></aside>\n')
    text = re.sub(r'(<footer aria-label="Greenacre International School footer")', lambda m: note + m.group(1), text, count=1)
    return text


META = re.compile(r'<link rel="(?:canonical|alternate)"[^>]*>\s*|<meta (?:property="og:|name="twitter:)[^>]*>\s*')


def bare(text):
    """A page without its search tags, which scripts/update-search-metadata.py writes afterwards."""
    return META.sub('', text)


def build(check=False):
    problems, gaps, changed = [], {}, []
    wanted = set()
    for code in TRANSLATED:
        table = load(code)
        for rel, page in english_pages():
            missing = []
            new = localise(page.read_text(), rel, code, table, missing)
            out = ROOT / code / rel / 'index.html'
            wanted.add(out)
            if missing:
                missing = list(dict.fromkeys(missing))
                if rel in FROM_GREENSIMS:
                    gaps.setdefault(code, []).extend(f'{rel}: {k}' for k in missing)
                else:
                    problems.append(f'{code}/{rel or "(home)"}: {len(missing)} piece(s) of English have no translation, e.g. "{missing[0][:90]}"')
            if not out.exists() or bare(out.read_text()) != bare(new):
                changed.append(out.relative_to(ROOT).as_posix())
                if not check:
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_text(new)
    # Copies of English pages that no longer exist (a job that was filled, a page removed).
    for code in TRANSLATED:
        for page in sorted((ROOT / code).rglob('index.html')) if (ROOT / code).exists() else []:
            if page not in wanted:
                changed.append('remove ' + page.relative_to(ROOT).as_posix())
                if not check:
                    page.unlink()
                    d = page.parent
                    while d != ROOT / code and not any(d.iterdir()):
                        d.rmdir(); d = d.parent
    return problems, gaps, changed


def todo(code):
    table = load(code)
    seen, lines, index = {}, [], []
    counts = {}
    for rel, page in english_pages():
        for kind, key, _ in segments.page_segments(page.read_text()):
            counts.setdefault(key, set()).add(rel)
    for rel, page in english_pages():
        for kind, key, _ in segments.page_segments(page.read_text()):
            if key in table or key in seen: continue
            seen[key] = rel if len(counts[key]) == 1 else '_shared'
            index.append([key, seen[key]])
            lines.append(f'{len(index)}\t[{seen[key]}]\t{key}')
    (STORE / f'todo-{code}.txt').write_text('\n'.join(lines) + '\n')
    (STORE / f'todo-{code}.json').write_text(json.dumps(index, ensure_ascii=False))
    print(f'{len(index)} pieces to translate: translations/todo-{code}.txt')


def merge(code, source):
    index = json.loads((STORE / f'todo-{code}.json').read_text())
    errors, added = [], 0
    files = {}
    for line in Path(source).read_text().splitlines():
        if not line.strip(): continue
        num, _, text = line.partition('\t')
        key, rel = index[int(num) - 1]
        text = text.strip()
        if segments.placeholders(text) != segments.placeholders(key):
            errors.append(f'{num}: tags differ: {key[:60]} -> {text[:60]}'); continue
        f = STORE / code / ((rel.replace('/', '--') or 'home') + '.json') if rel != '_shared' else STORE / code / '_shared.json'
        data = files.setdefault(f, json.loads(f.read_text()) if f.exists() else {})
        data[key] = text; added += 1
    for f, data in files.items():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + '\n')
    print(f'Added {added} translations.' + ('\n' + '\n'.join(errors) if errors else ''))
    if errors: sys.exit(1)


def prune():
    used = set()
    for rel, page in english_pages():
        used.update(key for _, key, _ in segments.page_segments(page.read_text()))
    for code in TRANSLATED:
        for f in (STORE / code).glob('*.json'):
            data = json.loads(f.read_text())
            keep = {k: v for k, v in data.items() if k in used}
            if keep != data:
                print(f'{f.relative_to(ROOT)}: removed {len(data) - len(keep)} unused')
                f.write_text(json.dumps(keep, ensure_ascii=False, indent=1, sort_keys=True) + '\n')


if __name__ == '__main__':
    args = sys.argv[1:]
    if args[:1] == ['--todo']: todo(args[1]); sys.exit()
    if args[:1] == ['--merge']: merge(args[1], args[2]); sys.exit()
    if args[:1] == ['--prune']: prune(); sys.exit()
    check = '--check' in args
    problems, gaps, changed = build(check)
    for code, items in gaps.items():
        print(f'Shown in English until translated ({LANGUAGES[code]["name"]}, from GreenSIMS): {len(items)}')
        for item in items: print('  ' + item[:140])
    if problems:
        print('\n'.join(problems))
        print('Translate these (scripts/translations/build-translations.py --todo <language>), then build again.')
        sys.exit(1)
    if check and changed:
        print('Translated pages out of date (run scripts/translations/build-translations.py): ' + ', '.join(changed[:10]))
        sys.exit(1)
    print('Translated pages verified.' if check else f'Updated {len(changed)} translated pages.')
