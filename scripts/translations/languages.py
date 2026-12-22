"""The website's languages, and the language button shown in every page header.

English pages are the originals. Each other language is a full copy of the site
under its own folder (th/, ru/, he/, fr/, de/), made by scripts/translations/build-translations.py.
"""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]

# Menu order (George, 22 Dec 2026): English, Thai, French, German, Russian, then Hebrew last.
LANGUAGES = {
    'en': {'name': 'English', 'short': 'EN', 'dir': 'ltr', 'locale': 'en_GB', 'choose': 'Choose language'},
    'th': {'name': 'ไทย', 'short': 'TH', 'dir': 'ltr', 'locale': 'th_TH', 'choose': 'เลือกภาษา',
           'note': 'หน้านี้แปลจากภาษาอังกฤษ หากข้อความใดไม่ตรงกัน ให้ยึดฉบับภาษาอังกฤษเป็นหลัก',
           'read_english': 'อ่านฉบับภาษาอังกฤษ'},
    'fr': {'name': 'Français', 'short': 'FR', 'dir': 'ltr', 'locale': 'fr_FR', 'choose': 'Choisir la langue',
           'note': 'Cette page est traduite de l’anglais. En cas de différence, la version anglaise fait foi.',
           'read_english': 'Lire en anglais'},
    'de': {'name': 'Deutsch', 'short': 'DE', 'dir': 'ltr', 'locale': 'de_DE', 'choose': 'Sprache wählen',
           'note': 'Diese Seite wurde aus dem Englischen übersetzt. Bei Abweichungen gilt die englische Fassung.',
           'read_english': 'Auf Englisch lesen'},
    'ru': {'name': 'Русский', 'short': 'RU', 'dir': 'ltr', 'locale': 'ru_RU', 'choose': 'Выбрать язык',
           'font': 'Nunito:wght@400;500;600;700;800',
           'note': 'Эта страница переведена с английского. Если что-то расходится, верной считается английская версия.',
           'read_english': 'Читать на английском'},
    'he': {'name': 'עברית', 'short': 'HE', 'dir': 'rtl', 'locale': 'he_IL', 'choose': 'בחירת שפה',
           'note': 'דף זה תורגם מאנגלית. אם יש אי-התאמה, הנוסח האנגלי הוא הקובע.',
           'read_english': 'לקריאה באנגלית'},
}
TRANSLATED = [code for code in LANGUAGES if code != 'en']

# Pages that stay English only (unlisted Secondary parent resources, with slides inside a script).
ENGLISH_ONLY = {'academics/secondary-information', 'academics/secondary-start-of-year'}
# Whole sections that stay English only, with every page under them (George, 22 Dec 2026: Work With Us and
# every job advert, now and future, because English is not optional for candidates).
ENGLISH_ONLY_SECTIONS = {'work-with-us'}
# Pages rewritten every evening from GreenSIMS: new or changed wording shows in English until translated.
FROM_GREENSIMS = {'eca', 'documents/lunch-menu'}

GLOBE = ('<svg aria-hidden="true" class="lang-switch__icon" fill="none" height="18" stroke="currentColor" '
         'stroke-linecap="round" stroke-width="2" viewBox="0 0 24 24" width="18"><circle cx="12" cy="12" r="9"/>'
         '<path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/></svg>')


def aliases():
    return json.loads((ROOT / 'scripts/legacy-routes.json').read_text())


def is_translated_page(rel):
    """rel is the English page folder ('' for the homepage)."""
    return rel is not None and rel not in ENGLISH_ONLY and rel.split('/')[0] not in ENGLISH_ONLY_SECTIONS and rel not in aliases() and rel.split('/')[0] not in TRANSLATED


def page_url(code, rel, root):
    """Link from a page whose site root is `root` ('../../' etc.) to the `code` version of English page `rel`."""
    path = ('' if code == 'en' else code + '/') + (rel + '/' if rel else '')
    return (root + path) or './'


def switcher(current, rel, root):
    """The language button for one page. root = relative path to the site root from that page."""
    if not is_translated_page(rel):
        return ''
    lang = LANGUAGES[current]
    links = []
    for code, info in LANGUAGES.items():
        here = ' aria-current="true"' if code == current else ''
        links.append(f'<a dir="{info["dir"]}" href="{page_url(code, rel, root)}" hreflang="{code}" lang="{code}"{here}>{info["name"]}</a>')
    return ('<div class="lang-switch" translate="no">'
            f'<button aria-expanded="false" aria-haspopup="true" aria-label="{lang["choose"]}: {lang["name"]}" class="lang-switch__button" type="button">'
            f'{GLOBE}<span class="lang-switch__long">{lang["name"]}</span><span class="lang-switch__short">{lang["short"]}</span></button>'
            f'<div class="lang-switch__menu">{"".join(links)}</div></div>')
