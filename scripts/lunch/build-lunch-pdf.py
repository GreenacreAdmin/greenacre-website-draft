#!/usr/bin/env python3
"""Build the lunch menu PDF from the lunch menu page, so the download always matches the website.

Usage: python3 scripts/lunch/build-lunch-pdf.py

Reads documents/lunch-menu/index.html (the menu as families see it), lays every week out
on one A4 page in the school document style (style guide header, Lexend, Greenacre greens)
with the website's day cards (Thai day colours and icons), and prints it to
assets/documents/lunch-menu.pdf with Google Chrome (set CHROME=/path/to/chrome if it is not found).
The nightly GreenSIMS update runs this whenever the lunch page changes.
"""
from pathlib import Path
import html, os, re, shutil, subprocess, sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PAGE = ROOT / 'documents/lunch-menu/index.html'
OUTPUT = ROOT / 'assets/documents/lunch-menu.pdf'


def text(fragment):
    """Visible text of an HTML fragment (entities kept escaped for re-use in HTML)."""
    return html.escape(html.unescape(re.sub(r'<[^>]+>', '', fragment)).strip(), quote=False)


def read_page():
    src = PAGE.read_text()
    title = text(re.search(r'<section class="page-hero">.*?<h1>(.*?)</h1>', src, re.S).group(1))
    lead = text(re.search(r'<section class="page-hero">.*?</h1><p>(.*?)</p>', src, re.S).group(1))
    symbols = re.search(r'<svg class="lunch-symbols".*?</svg>', src, re.S).group(0)
    enquiries = re.search(r'<section class="resource-section lunch-original">.*?<p>(.*?)</p>', src, re.S)
    weeks = []
    for wn, body in re.findall(r'<section class="lunch-week" id="week-(\d+)".*?<div class="lunch-days">(.*?)</div></div></section>', src, re.S):
        cards = []
        for card in re.findall(r'<(?:article|aside) class="lunch-(?:day|notes).*?</(?:article|aside)>', body, re.S):
            # Keep the card as the website draws it; drop ids so both weeks can share one page.
            cards.append(re.sub(r'\s(?:id|aria-labelledby)="[^"]*"', '', card))
        if not cards:
            sys.exit(f'Week {wn} on the lunch page has no day cards; PDF not built.')
        weeks.append((wn, cards))
    if not weeks:
        sys.exit('No weeks found on the lunch page; PDF not built.')
    return title, lead, symbols, weeks, enquiries.group(1).strip() if enquiries else ''


def build():
    title, lead, symbols, weeks, enquiries = read_page()
    body = ''.join(f'<section class="week"><h2><span class="badge">{wn}</span>Week {wn}</h2>'
                   f'<div class="lunch-days">{"".join(cards)}</div></section>' for wn, cards in weeks)
    page = HERE / 'lunch-menu.html'
    page.write_text(TEMPLATE.replace('{{TITLE}}', title).replace('{{LEAD}}', lead).replace('{{SYMBOLS}}', symbols)
                    .replace('{{WEEKS}}', body).replace('{{ENQUIRIES}}', enquiries))
    chrome = os.environ.get('CHROME') or next((c for c in [
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        shutil.which('google-chrome'), shutil.which('chromium'), shutil.which('chrome')] if c and Path(c).exists()), None)
    if not chrome:
        sys.exit(f'Wrote {page}. Chrome not found: set CHROME=/path/to/chrome and run again.')
    root_only = ['--no-sandbox'] if hasattr(os, 'geteuid') and os.geteuid() == 0 else []
    subprocess.run([chrome, '--headless', '--disable-gpu', '--no-pdf-header-footer', '--virtual-time-budget=10000', *root_only,
                    f'--print-to-pdf={OUTPUT}', page.as_uri()], check=True, capture_output=True)
    print(f'Built {OUTPUT.relative_to(ROOT)}.')


# Header as in the Greenacre style guide ('Side by side with motto' logo top left, about 10 cm,
# empty strip under the crest cropped, thin #D5DDD3 line, Lexend title 22 pt Greenacre Green).
# Day cards copy assets/lunch-menu.css (Thai day colours, icons, rows lined up), sized for print.
TEMPLATE = '''<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>{{TITLE}} | Greenacre International School</title>
<style>
@font-face{font-family:Lexend;font-weight:400;src:url(../calendar/fonts/lexend-latin-400-normal.woff2)}
@font-face{font-family:Lexend;font-weight:600;src:url(../calendar/fonts/lexend-latin-600-normal.woff2)}
@font-face{font-family:Lexend;font-weight:700;src:url(../calendar/fonts/lexend-latin-700-normal.woff2)}
@page{size:A4;margin:0}
*{box-sizing:border-box}
html,body{margin:0}
body{width:210mm;height:297mm;padding:36px 34px 26px;font-family:Lexend,sans-serif;color:#000;display:flex;flex-direction:column;overflow:hidden;
  -webkit-print-color-adjust:exact;print-color-adjust:exact}
.logo{width:10cm;height:calc(10cm * 353 / 2044 * .84);overflow:hidden}
.logo img{width:100%;display:block}
.rule{height:1px;background:#D5DDD3;margin-top:6px}
h1{margin:8px 0 0;font-weight:700;font-size:22pt;line-height:1.2;color:#244F35}
.lead{margin:2px 0 0;font-size:10.5pt;color:#355467}
.lunch-symbols{position:absolute;width:0;height:0;overflow:hidden}
main{display:grid;gap:12px;margin-top:12px;transform-origin:top left}
.week h2{display:flex;align-items:center;gap:9px;margin:0 0 8px;font-size:15pt;font-weight:700;color:#356B46}
.badge{display:grid;place-items:center;width:26px;height:26px;border-radius:50%;background:#244f35;color:#fff;font-size:11pt;box-shadow:0 0 0 3px #dde8d8}
.lunch-days{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.lunch-food svg,.lunch-icon{fill:currentColor}
.lunch-day,.lunch-notes{--day:#24613c;--day-tint:#e3f0e7;display:grid;grid-row:span 3;grid-template-rows:subgrid;row-gap:0;overflow:hidden;
  border:1px solid #dde8d8;border-radius:12px;background:#fff;break-inside:avoid}
.lunch-day--mon{--day:#7f6100;--day-tint:#fbf1c7}
.lunch-day--tue{--day:#a3305f;--day-tint:#f9e1ec}
.lunch-day--wed{--day:#24613c;--day-tint:#e3f0e7}
.lunch-day--thu{--day:#9c4610;--day-tint:#fbe6d4}
.lunch-day--fri{--day:#1f5885;--day-tint:#e1ecf7}
.lunch-notes{--day:#66572a;--day-tint:#f2eedf}
.lunch-day__top{display:flex;align-items:center;gap:8px;padding:6px 11px;background:var(--day-tint);color:var(--day)}
.lunch-food{flex-shrink:0;display:grid;place-items:center;width:28px;height:28px;border-radius:50%;background:#fff;color:var(--day)}
.lunch-food svg{width:17px;height:17px}
.lunch-day h3,.lunch-notes h3{margin:0;color:var(--day);font-size:11.5pt;font-weight:700}
.lunch-meal{padding:7px 11px 2px}
.lunch-meal h4{display:flex;align-items:center;gap:5px;margin:0 0 3px;color:var(--day);font-size:7pt;font-weight:600;letter-spacing:.06em;text-transform:uppercase}
.lunch-icon{width:11px;height:11px;flex-shrink:0}
.lunch-meal p,.lunch-notes>p{margin:0;font-size:8.5pt;line-height:1.35}
.lunch-vegetarian{margin:6px 7px 7px;padding:6px 8px 7px;border-radius:8px;background:#f3f6ef}
.lunch-vegetarian h4{color:#244f35}
.lunch-notes>p{grid-row:span 2;padding:7px 11px 9px}
footer{margin-top:auto;padding-top:6px;border-top:1px solid #D5DDD3;font-size:9pt;color:#616B63}
footer a{color:inherit;text-decoration:none}
</style></head><body>
<header><div class="logo"><img src="../../assets/images/brand/logo-side-by-side-motto.png" alt="Greenacre International School. Growing together, Learning together, Working together"></div>
<div class="rule"></div><h1>{{TITLE}}</h1><p class="lead">{{LEAD}}</p></header>
{{SYMBOLS}}
<main>{{WEEKS}}</main>
<footer>{{ENQUIRIES}}</footer>
<script>
// Shrink the menu a little at a time until everything fits on one page (longer menus get slightly smaller text).
document.fonts.ready.then(() => {
  const main = document.querySelector('main'), foot = document.querySelector('footer');
  for (let z = 1; z > 0.6 && main.getBoundingClientRect().bottom > foot.getBoundingClientRect().top - 10; z -= 0.01) main.style.zoom = z;
  document.body.dataset.ready = '1';
});
</script>
</body></html>
'''

if __name__ == '__main__':
    build()
