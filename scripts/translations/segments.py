"""Find the words on a page that need translating, and put translations back.

A page is split into "segments": a heading, a paragraph, a button label, one
link, and so on. Inline tags inside a segment (links, bold) become numbered
placeholders, so a segment looks like `Read our <1>admissions guide</1>.`
and the translation keeps the same placeholders. Attributes people see or
hear (alt, title, aria-label, placeholder, meta description) are segments too.
"""
import html, re

TOKEN = re.compile(r'<!--.*?-->|<!\[CDATA\[.*?\]\]>|<![^>]*>|</?[A-Za-z][^>]*>|[^<]+|<', re.S)
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}
INLINE = {'a', 'abbr', 'b', 'bdi', 'bdo', 'br', 'cite', 'code', 'data', 'em', 'i', 'img', 'input', 'kbd', 'mark',
          'q', 's', 'small', 'span', 'strong', 'sub', 'sup', 'time', 'u', 'var', 'wbr', 'svg', 'math', 'picture', 'source'}
SKIP = {'script', 'style', 'textarea', 'template', 'svg', 'math', 'noscript'}
ATTRS = ('alt', 'title', 'aria-label', 'placeholder')
ATTR_RE = re.compile(r'''(\s)([\w:-]+)(\s*=\s*)("[^"]*"|'[^']*'|[^\s"'>]+)''')
LETTER = re.compile(r'[^\W\d_]', re.U)
NOT_WORDS = re.compile(r'^\s*(?:[\w.+-]+@[\w-]+(?:\.[\w-]+)+|https?://\S+|[+\d][\d\s()+-]{5,}|[\d\s:.,/–-]+)\s*$')


def tag_name(tok):
    m = re.match(r'</?([A-Za-z][\w:-]*)', tok)
    return m.group(1).lower() if m else None


class Node:
    def __init__(self, tag, start):
        self.tag, self.start, self.end, self.children = tag, start, None, []   # token indexes; end = closing tag index


def tokenize(text):
    toks, pos = [], 0
    while pos < len(text):
        m = TOKEN.match(text, pos)
        tok = m.group(0)
        name = tag_name(tok) if tok.startswith('<') and not tok.startswith('</') else None
        if name in ('script', 'style', 'textarea', 'title') and not tok.endswith('/>'):
            close = re.compile(rf'</{name}\s*>', re.I).search(text, m.end())
            toks.append(tok)
            if close.start() > m.end():
                toks.append(text[m.end():close.start()])
            toks.append(close.group(0))
            pos = close.end()
            continue
        toks.append(tok)
        pos = m.end()
    return toks


def tree(toks):
    root = Node('#root', -1)
    stack = [root]
    for i, tok in enumerate(toks):
        if tok.startswith('</'):
            name = tag_name(tok)
            for j in range(len(stack) - 1, 0, -1):
                if stack[j].tag == name:
                    for n in stack[j:]:
                        if n.end is None: n.end = i
                    del stack[j:]
                    break
        elif tok.startswith('<') and tag_name(tok) and not tok.startswith('<!'):
            name = tag_name(tok)
            node = Node(name, i)
            stack[-1].children.append(node)
            if name in VOID or tok.endswith('/>'):
                node.end = i
            else:
                stack.append(node)
        elif not tok.startswith('<!'):
            stack[-1].children.append(i)          # text (or a stray "<")
        else:
            stack[-1].children.append(('c', i))   # comment / doctype
    root.end = len(toks)
    for n in stack[1:]:
        n.end = len(toks)
    return root


def is_inline(n):
    if isinstance(n, int): return True
    if isinstance(n, tuple): return False
    if n.tag not in INLINE: return False
    if n.tag in ('svg', 'math'): return True
    return all(is_inline(c) for c in n.children)


def has_text(items, toks):
    for c in items:
        if isinstance(c, int):
            if LETTER.search(html.unescape(toks[c])): return True
        elif isinstance(c, Node) and c.tag not in SKIP and has_text(c.children, toks):
            return True
    return False


def skipped(n, toks):
    tok = toks[n.start]
    return n.tag in SKIP or re.search(r'\stranslate\s*=\s*"no"', tok) is not None


def only_elements(items, toks):
    """True when a run is just separate tags (a row of links, an icon and a label) with no words between them:
    each tag is then its own segment, so a menu is translated link by link."""
    return all(not isinstance(c, int) or not toks[c].strip() for c in items) and \
        all(isinstance(c, int) or (isinstance(c, Node) and c.tag not in ('svg', 'math', 'img', 'input', 'br', 'wbr')) or isinstance(c, Node) for c in items)


def runs(node, toks, out):
    """Collect (first, last) token ranges that make one segment each."""
    if isinstance(node, Node) and skipped(node, toks): return
    kids = node.children
    if all(is_inline(c) for c in kids):
        if kids and has_text(kids, toks):
            if only_elements(kids, toks):
                for c in kids:
                    if isinstance(c, Node): runs(c, toks, out)
            else:
                out.append((node.start + 1, node.end - 1))
        return
    run = []
    def flush():
        if run and has_text(run, toks) and only_elements(run, toks):
            for c in run:
                if isinstance(c, Node): runs(c, toks, out)
        elif run and has_text(run, toks):
            first = run[0] if isinstance(run[0], int) else run[0].start
            last = run[-1] if isinstance(run[-1], int) else run[-1].end
            out.append((first, last))
        run.clear()
    for c in kids:
        if is_inline(c):
            run.append(c)
        else:
            flush()
            if isinstance(c, Node): runs(c, toks, out)
    flush()


def atoms(toks, first, last):
    """Token indexes inside an <svg>/<math> (kept whole as one placeholder)."""
    hidden, depth = {}, None
    i = first
    while i <= last:
        name = tag_name(toks[i]) if toks[i].startswith('<') else None
        if name in ('svg', 'math') and not toks[i].startswith('</'):
            j = i
            close = f'</{name}'
            if not toks[i].endswith('/>'):
                while j <= last and not toks[j].lower().startswith(close): j += 1
            hidden[i] = j
            i = j + 1
            continue
        i += 1
    return hidden


def encode(toks, first, last):
    """Segment key for a token range, plus the original tags for each placeholder."""
    parts, tags, stack, n = [], {}, [], 0
    hidden = atoms(toks, first, last)
    i = first
    while i <= last:
        tok = toks[i]
        if i in hidden:
            n += 1; tags[n] = ''.join(toks[i:hidden[i] + 1]); parts.append(f'<{n}/>'); i = hidden[i] + 1; continue
        if tok.startswith('<!--'):
            i += 1; continue
        if tok.startswith('</') and tag_name(tok):
            if stack:
                k = stack.pop(); tags[f'/{k}'] = tok; parts.append(f'</{k}>')
        elif tok.startswith('<') and tag_name(tok):
            n += 1
            if tag_name(tok) in VOID or tok.endswith('/>'):
                tags[n] = tok; parts.append(f'<{n}/>')
            else:
                tags[n] = tok; stack.append(n); parts.append(f'<{n}>')
        else:
            parts.append(tok)
        i += 1
    raw = ''.join(parts)
    lead = re.match(r'\s*', raw).group(0)
    trail = re.search(r'\s*$', raw).group(0)
    key = re.sub(r'\s+', ' ', raw).strip()
    return key, tags, lead, trail


PH = re.compile(r'<(/?)(\d+)(/?)>')


def placeholders(s):
    return sorted(m.group(0) for m in PH.finditer(s))


def decode(text, tags):
    def put(m):
        close, num, void = m.groups()
        return tags[f'/{num}'] if close else tags[int(num)]
    return PH.sub(put, text)


# Staff names ("Ms Tippawan (Tip)") and single letters (the G R E E N value leaves) stay as they are.
NAME = re.compile(r"^(?:Mr|Ms|Mrs|Miss|Dr) [A-Z][\w'-]*(?: [A-Z][\w'-]*)*(?: \([^)]*\))?$")


def translatable(key):
    plain = html.unescape(PH.sub('', key)).strip()
    return bool(LETTER.search(plain)) and not NOT_WORDS.match(plain) and not NAME.match(plain) and len(plain) > 1


def hidden_tokens(node, toks, out=None):
    """Token indexes inside elements that are never translated (scripts, translate="no")."""
    out = set() if out is None else out
    for c in node.children:
        if isinstance(c, Node):
            if skipped(c, toks):
                out.update(range(c.start, (c.end or c.start) + 1))
            else:
                hidden_tokens(c, toks, out)
    return out


def page_segments(text):
    """Yield (kind, key, info) for every translatable piece of a page."""
    toks = tokenize(text)
    out = []
    runs(tree(toks), toks, out)
    for first, last in out:
        key, tags, lead, trail = encode(toks, first, last)
        if translatable(key):
            yield 'text', key, (first, last, tags, lead, trail)
    hidden = hidden_tokens(tree(toks), toks)
    for i, tok in enumerate(toks):
        if i in hidden: continue
        if not tok.startswith('<') or tok.startswith('</') or tok.startswith('<!') or not tag_name(tok): continue
        name = tag_name(tok)
        for m in ATTR_RE.finditer(tok):
            attr = m.group(2).lower()
            wanted = attr in ATTRS or (name == 'meta' and attr == 'content' and re.search(r'name="description"', tok)) \
                or (name == 'input' and attr == 'value' and re.search(r'type="(submit|button)"', tok))
            if wanted:
                value = m.group(4).strip('"\'')
                key = re.sub(r'\s+', ' ', value).strip()
                if translatable(key):
                    yield 'attr', key, (i, attr)


def apply(text, lookup):
    """Return the page with every segment passed through lookup(key) -> translated key or None.
    Segments lookup() leaves out stay in English. Returns (html, missing keys)."""
    toks = tokenize(text)
    out = []
    root = tree(toks)
    runs(root, toks, out)
    hidden = hidden_tokens(root, toks)
    missing = []
    replace = {}   # first token index -> (last index, new html)
    for first, last in out:
        key, tags, lead, trail = encode(toks, first, last)
        if not translatable(key): continue
        new = lookup(key)
        if new is None:
            missing.append(key); continue
        replace[first] = (last, lead + decode(new, tags) + trail)
    attr_new = {}
    for i, tok in enumerate(toks):
        if i in hidden: continue
        if not tok.startswith('<') or tok.startswith('</') or tok.startswith('<!') or not tag_name(tok): continue
        name = tag_name(tok)
        def sub(m):
            attr = m.group(2).lower()
            wanted = attr in ATTRS or (name == 'meta' and attr == 'content' and re.search(r'name="description"', tok)) \
                or (name == 'input' and attr == 'value' and re.search(r'type="(submit|button)"', tok))
            if not wanted: return m.group(0)
            value = m.group(4).strip('"\'')
            key = re.sub(r'\s+', ' ', value).strip()
            if not translatable(key): return m.group(0)
            new = lookup(key)
            if new is None:
                missing.append(key); return m.group(0)
            return f'{m.group(1)}{m.group(2)}{m.group(3)}"{new.replace(chr(34), "&quot;")}"'
        new_tok = ATTR_RE.sub(sub, tok)
        if new_tok != tok: attr_new[i] = new_tok
    result, i = [], 0
    while i < len(toks):
        if i in replace:
            last, new = replace[i]
            result.append(new); i = last + 1; continue
        result.append(attr_new.get(i, toks[i])); i += 1
    # Tags inside replaced segments may carry translatable attributes too (e.g. an <img alt> in a link).
    return ''.join(result), missing
