"""Static site builder for hyeonlee.net
content/posts/*.html (header comment + body) -> dist/
"""
import json, re, os, html, shutil, glob, datetime
from urllib.parse import quote, unquote

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, 'dist')
C = json.load(open(os.path.join(ROOT, 'config.json'), encoding='utf-8'))
E = html.escape
KST = datetime.timezone(datetime.timedelta(hours=9))
LABELS = C.get('labels', {})
HIDDEN = set(C.get('hidden_categories', []))
UNLISTED = set(C.get('unlisted', []))

SVG = {
    'search': '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
    'moon': '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg>',
    'menu': '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
    'down': '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>',
}


# ---------- tags ----------
def tkey(t):
    return re.sub(r'[\s\-_·]', '', t.lower())


ALIAS = {tkey(k): v for k, v in C.get('tag_alias', {}).items()}
DROP = {tkey(t) for t in C.get('tag_drop', [])}


def norm_tags(raw):
    out, seen = [], set()
    for t in raw:
        k = tkey(t)
        if not k or k in DROP:
            continue
        v = ALIAS.get(k, t)
        if tkey(v) not in seen:
            seen.add(tkey(v)); out.append(v)
    return out


# ---------- load ----------
def parse(path):
    raw = open(path, encoding='utf-8').read()
    m = re.match(r'\s*<!--(.*?)-->\s*', raw, re.S)
    meta = {}
    for line in m.group(1).strip().splitlines():
        if ':' in line:
            k, v = line.split(':', 1)
            meta[k.strip()] = v.strip()
    body = raw[m.end():]
    pid = meta.get('id') or os.path.basename(path).split('.')[0]
    p = dict(id=int(pid), title=meta['제목'], cat=meta.get('카테고리', 'Archive'),
             tags=norm_tags([t.strip() for t in meta.get('태그', '').split(',') if t.strip()]),
             date=meta.get('날짜', ''), mod=meta.get('수정', meta.get('날짜', '')),
             fmt=meta.get('형식', 'html' if ('<style' in body or '<article' in body) else 'legacy'),
             thumb=meta.get('썸네일'), body=body, draft=meta.get('공개', '').lower() in ('n', 'no', '비공개'))
    p['excerpt'] = excerpt(body)
    txt = re.sub(r'<style.*?</style>|<script.*?</script>|<pre.*?</pre>', '', body, flags=re.S)
    txt = re.sub(r'\s+', '', re.sub(r'<[^>]+>', ' ', txt))
    p['mins'] = max(1, round(len(txt) / 400))
    p['series'] = None
    for s in C['series']:
        if s.get('category') and not (p['cat'] == s['category'] or p['cat'].startswith(s['category'] + '/')):
            continue
        if s.get('pattern'):
            mm = re.search(s['pattern'], body)
        elif s.get('title'):
            mm = re.search(s['title'], p['title'])
        else:
            mm = True
        if mm:
            num = None
            if mm is not True and mm.groups() and (mm.group(1) or '').isdigit():
                num = int(mm.group(1))
            p['series'] = [s['key'], num]
            break
    return p


def excerpt(c, n=150):
    m = re.search(r'class="(?:mxb|hl|pc)-lead"[^>]*>(.*?)</p>', c, re.S)
    t = m.group(1) if m else c
    t = re.sub(r'<style.*?</style>|<script.*?</script>|<figcaption.*?</figcaption>', '', t, flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = re.sub(r'\s+', ' ', html.unescape(t)).strip()
    return t[:n]


def top_of(p):
    return p['cat'].split('/')[0]


allposts = [parse(f) for f in glob.glob(os.path.join(ROOT, 'content/posts/*.html'))]
allposts = [p for p in allposts if not p['draft']]
allposts.sort(key=lambda p: (p['date'], p['id']), reverse=True)
posts = [p for p in allposts if top_of(p) not in HIDDEN and top_of(p) not in UNLISTED]  # listings, menu, search, feeds
SER = {s['key']: s for s in C['series']}
for s in C['series']:
    members = sorted([p for p in posts if p['series'] and p['series'][0] == s['key']], key=lambda p: (p['date'], p['id']))
    for i, p in enumerate(members, 1):
        if p['series'][1] is None:
            p['series'][1] = i
    s['count'] = len(members)
    s['posts'] = sorted(members, key=lambda p: (p['series'][1], p['date']))
    s['last'] = max((p['date'] for p in members), default='')

TAGC = {}
for p in posts:
    for t in p['tags']:
        TAGC[t] = TAGC.get(t, 0) + 1
TAGPAGE = {t for t, n in TAGC.items() if n >= C.get('tag_min', 2)}


def in_cat(p, c):
    return p['cat'] == c or p['cat'].startswith(c + '/')


def count(c):
    return sum(1 for p in posts if in_cat(p, c))


def lbl(x):
    return LABELS.get(x, x)


def leaf(c):
    return lbl(c.split('/')[-1])


menu = [[top, list(subs)] for top, subs in C['menu'] if top not in HIDDEN]
for p in posts:
    top, *sub = p['cat'].split('/')
    item_ = next((m for m in menu if m[0] == top), None)
    if not item_:
        menu.append([top, []]); item_ = menu[-1]
    if sub and sub[0] not in item_[1]:
        item_[1].append(sub[0])
menu = [[t, [s for s in subs if count(f'{t}/{s}')]] for t, subs in menu if count(t)]


def cat_url(c):
    return '/category/' + '/'.join(quote(x) for x in c.split('/')) + '/'


def tag_url(t):
    return '/tag/' + quote(t.replace('/', '-'), safe='') + '/'


def ser_url(s):
    return f'/series/{s["key"].lower()}/'


def purl(p):
    return f'/{p["id"]}/'


def fdate(d):
    return d[:10].replace('-', '.')


# ---------- body transforms ----------
EMOJI_MAP = {'✅': '✓', '✔️': '✓', '✔': '✓', '☑️': '✓', '❌': '✕', '✖️': '✕', '❎': '✕', '⭐': '★', '🌟': '★'}
EMOJI_RE = re.compile('(?:[\U0001F000-\U0001FAFF☀-☄☇-⛿✀-✒✔✖-➿⭐⬆⬇⬅➡⤴⤵〰〽㊗㊙‼⁉ℹⓂ↩↪⌚⌛⌨⏏⏩-⏳⏸-⏺][️‍⃣]*)+[  ]?')


def clean_emoji(s):
    for k, v in EMOJI_MAP.items():
        s = s.replace(k, v)
    # an element that only held an emoji would leave an empty box behind
    s = re.sub(r'<(div|span|i|p)\b([^<>]*)>(?:\s|&nbsp;)*(?:' + EMOJI_RE.pattern + r')(?:\s|&nbsp;)*</\1>', r'<\1\2 hidden></\1>', s)
    s = re.sub('([0-9#*])️?⃣[  ]?', r'\1. ', s)
    s = EMOJI_RE.sub('', s)
    return s.replace('️', '')


# --- style normalizer: snap post-local CSS to the site scale ---
FS_OK = {13, 15, 17, 19, 22, 24, 28, 32, 40}
FS_SNAP = [13, 15, 17, 19, 24, 32, 40]
COLOR_RE = r'color-mix\((?:[^()]|\([^()]*\))*\)|var\(--[\w-]+\)|#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)'
BADGE_RE = re.compile(r'badge|chip|tag|pill|label|kbd|bc-|-no\b|num', re.I)
BTN_RE = re.compile(r'btn|button|tab\b|toggle', re.I)


def _px(tok):
    m = re.fullmatch(r'(-?[\d.]+)(px|rem|pt)?', tok.strip())
    if not m or (m.group(2) is None and float(m.group(1)) != 0):
        return None
    return float(m.group(1)) * {'px': 1, 'rem': 16, 'pt': 4 / 3, None: 1}[m.group(2)]


def _fs(m):
    v = m.group(2).strip()
    c = re.fullmatch(r'clamp\((.*),([^,]+)\)', v)
    px = _px(c.group(2) if c else v)
    if px is None or px <= 0:
        return m.group(0)
    n = px if px in FS_OK else min(FS_SNAP, key=lambda a: (abs(a - px), -a))
    return f'{m.group(1)}{int(n)}px'


def _even(v):
    return 0 if v <= 0 else min(12, max(2, int(-(-v // 2) * 2)))


def _radius(val, sel, decl):
    if '/' in val or '%' in val or 'var(' in val or 'calc(' in val:
        return val
    toks = val.split()
    nums = [_px(t) for t in toks]
    if not toks or any(n is None for n in nums):
        return val
    mx = max(nums)
    if mx <= 0:
        return val
    w, h = re.search(r'(?<![-\w])width\s*:\s*([\d.]+)px', decl), re.search(r'(?<![-\w])height\s*:\s*([\d.]+)px', decl)
    if mx >= 30 and w and h and w.group(1) == h.group(1):
        return '50%'
    if mx > 12:
        cap = 6 if BTN_RE.search(sel) else 4 if (mx >= 30 or BADGE_RE.search(sel)) else 12
        return ' '.join('0' if n <= 0 else f'{cap}px' for n in nums) if len(nums) > 1 and min(nums) <= 0 and nums[0] > 0 else f'{cap}px'
    if len(nums) == 4 and nums[0] <= 0 and nums[3] <= 0 and nums[1] > 0:   # left side squared for an accent bar that no longer exists
        return f'{_even(mx)}px'
    return ' '.join('0' if n <= 0 else f'{_even(n)}px' for n in nums)


def _grad(val):
    m = re.search(r'(?:repeating-)?(linear|radial|conic)-gradient\(', val)
    if not m:
        return None
    j, depth = m.end(), 1
    while j < len(val) and depth:
        depth += {'(': 1, ')': -1}.get(val[j], 0); j += 1
    inner = val[m.end():j - 1]
    if m.group(1) != 'linear' or 'transparent' in inner or re.search(r'\d(px|%)\s*,[^,]*\s\d+(px|%)', inner):
        return 'transparent'
    c = re.search(COLOR_RE, inner)
    return c.group(0) if c else 'transparent'


def _shadow(val):
    v = val.strip()
    if v == 'none' or 'inset' in v or v.startswith('var('):
        return val
    first = re.split(r',(?![^()]*\))', v)[0]
    nums = [float(x) for x in re.findall(r'(?<![\w#.-])(-?[\d.]+)(?:px)?(?=\s|$)', re.sub(COLOR_RE, '', first))]
    if len(nums) >= 4 and nums[0] == 0 and nums[1] == 0 and nums[2] == 0:
        return val   # focus ring
    blur = nums[2] if len(nums) >= 3 else 0
    return 'var(--sh1)' if blur <= 4 else 'var(--sh2)' if blur <= 14 else 'var(--sh3)'


def _lum(v):
    m = re.fullmatch(r'#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})', v.strip())
    if m:
        h = m.group(1)
        h = ''.join(c * 2 for c in h) if len(h) == 3 else h
        rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    else:
        m = re.fullmatch(r'rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)', v.strip())
        if not m:
            return None
        rgb = [int(x) for x in m.groups()]
    return (.2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2]) / 255


def norm_decls(decl, sel=''):
    clip = re.search(r'background-clip\s*:\s*text', decl)
    white = re.search(r'(?<![-\w])color\s*:\s*(#fff(fff)?|white)\b', decl, re.I)
    out = []
    for d in re.split(r';(?![^()]*\))', decl):
        if ':' not in d:
            out.append(d); continue
        prop, val = d.split(':', 1)
        p, imp = prop.strip().lower(), ''
        if '!important' in val:
            val, imp = val.replace('!important', ''), '!important'
        v = val.strip()
        if p in ('background', 'background-color') and 'var(--' in v:   # strong fills keep their colour in dark mode
            val = v = re.sub(r'var\(--(p|r|y|s|i)(50|60|70)\)', r'var(--f\1\2)', v)
            val = v = re.sub(r'var\(--([\w-]+)\)', lambda m: f'var(--f{LOCAL[m.group(1)]})' if m.group(1) in LOCAL else m.group(0), v)
            if white:
                val = v = re.sub(r'var\(--g(70|90)\)', r'var(--fg\1)', v)
            d = f'{prop}:{v}{imp}'
        if not sel and p == 'color' and _lum(v) is not None and _lum(v) < .2:
            continue   # editor default text colours break dark mode
        if not sel and p in ('background', 'background-color') and _lum(v) is not None and _lum(v) > .9:
            continue
        if clip and (p.endswith('background-clip') or p == '-webkit-text-fill-color' or (p == 'color' and v == 'transparent')):
            continue
        if p == 'font-size':
            d = _fs(re.match(r'(.*?:\s*)(.*)', f'{prop}:{v}', re.S)) + imp
        elif p == 'font-weight':
            n = {'bold': 700, 'bolder': 700, 'lighter': 400}.get(v) or (int(v) if v.isdigit() else None)
            if n is not None:
                d = f'{prop}:{400 if n < 500 else 500 if n == 500 else 700}{imp}'
        elif p == 'line-height':
            if re.fullmatch(r'[\d.]+', v) and 1.0 < float(v) < 1.5:
                d = f'{prop}:1.5{imp}'
        elif p.endswith('radius') and (p.startswith('border') or p.startswith('--')):
            d = f'{prop}:{_radius(v, sel, decl)}{imp}'
        elif p in ('background', 'background-image') and 'gradient(' in v:
            g = None if clip else _grad(v)
            if clip:
                continue
            d = f'{prop}:{g}{imp}' if p == 'background' else f'background-image:none{imp}' + ('' if g == 'transparent' else f';background-color:{g}{imp}')
        elif p == 'box-shadow' or (p.startswith('--') and 'shadow' in p):
            d = f'{prop}:{_shadow(v)}{imp}'
        elif p == 'text-shadow':
            d = f'{prop}:none{imp}'
        elif p == 'letter-spacing':
            if not v.startswith('-') and v not in ('0', 'normal'):
                d = f'{prop}:0{imp}'
        out.append(d)
    return ';'.join(out)


LOCAL = {}   # post-local custom properties that alias a strong token, e.g. --primary: var(--p60)


def norm_css(body):
    LOCAL.clear()
    LOCAL.update({m.group(1): m.group(2) for m in re.finditer(r'--([\w-]+)\s*:\s*var\(--((?:p|r|y|s|i)(?:50|60|70))\)\s*[;}]', body)
                  if not re.fullmatch(r'[prysig]\d+', m.group(1))})
    def block(m):
        return m.group(1) + re.sub(r'([^{}]*)\{([^{}]*)\}', lambda r: r.group(1) + '{' + norm_decls(r.group(2), r.group(1)) + '}', m.group(2)) + m.group(3)
    body = re.sub(r'(<style[^>]*>)(.*?)(</style>)', block, body, flags=re.S)
    parts = re.split(r'(<script.*?</script>|<style.*?</style>)', body, flags=re.S)
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r'(<[^<>]*?\sstyle=")([^"]*)(")', lambda m: m.group(1) + norm_decls(html.unescape(m.group(2))).replace('"', '&quot;') + m.group(3), parts[i])
    return ''.join(parts)


def transform(p):
    body = p['body']
    body = re.sub(r'href="(?:https?://hyeonlee\.net)?/(\d+)"', r'href="/\1/"', body)
    n = [0]

    def alt(m):
        n[0] += 1
        return f'{m.group(1)}alt="{E(p["title"])} 그림 {n[0]}"'
    body = re.sub(r'(<img\b[^>]*?)alt=""', alt, body)
    body = re.sub(r'<li>시리즈 \d+/\d+</li>', '', body)
    if p['fmt'] != 'pc':
        body = norm_css(clean_emoji(body))
    lvl = 'h2' if len(re.findall(r'<h2[\s>]', body)) >= 3 else ('h3' if len(re.findall(r'<h3[\s>]', body)) >= 3 else None)
    toc = []
    if lvl:
        def hid(m):
            attrs, inner = m.group(1) or '', m.group(2)
            text = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', inner))).strip()
            if not text:
                return m.group(0)
            idm = re.search(r'\bid="([^"]+)"', attrs)
            hid_ = idm.group(1) if idm else f's{len(toc) + 1}'
            toc.append((hid_, text[:60]))
            if not idm:
                attrs = f' id="{hid_}"' + attrs
            return f'<{lvl}{attrs}>{inner}</{lvl}>'
        body = re.sub(rf'<{lvl}(\s[^>]*)?>(.*?)</{lvl}>', hid, body, flags=re.S)
    return body, (toc if len(toc) >= 4 else [])


# ---------- components ----------
def head(title, desc, url, image=None, extra='', noindex=False, cur=None):
    full = f"{title} | {C['site']}" if title != C['site'] else title
    img = C['url'] + (image or '/img/og.png')
    ads = (f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={C["adsense"]}" '
           f'crossorigin="anonymous"></script>') if C.get('adsense') else ''
    if C.get('goatcounter'):
        ads += f'<script data-goatcounter="https://{C["goatcounter"]}.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>'
    robots = '<meta name="robots" content="noindex,follow">\n' if noindex else ''
    return f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(full)}</title>
<meta name="description" content="{E(desc)}">
{robots}<link rel="canonical" href="{C['url']}{url}">
<meta property="og:type" content="{'article' if extra else 'website'}">
<meta property="og:site_name" content="{C['site']}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{C['url']}{url}">
<meta property="og:image" content="{img}">
<meta name="twitter:card" content="summary_large_image">
<meta name="google-site-verification" content="{C['google_verification']}">
<link rel="alternate" type="application/rss+xml" title="{C['site']}" href="/rss.xml">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap">
<link rel="stylesheet" href="/base.css?v={VER}">
<script>try{{var t=localStorage.getItem('theme');if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
{ads}
{extra}
</head>
<body>
{topbar(cur)}'''


def tree(cur=None):
    """category + series navigation, shared by the side menu and the mobile drawer"""
    def a(url, text, n, cls, key):
        on = ' on' if cur == key else ''
        return f'<a class="{cls}{on}" href="{url}"{" aria-current=page" if on else ""}>{E(text)}<span>{n}</span></a>'
    cats = f'<li>{a("/category/", "전체 글", len(posts), "n1", "all")}</li>' + ''.join(
        f'<li>{a(cat_url(t), lbl(t), count(t), "n1", t)}' +
        (('<ul>' + ''.join(f'<li>{a(cat_url(t + "/" + s), lbl(s), count(t + "/" + s), "n2", t + "/" + s)}</li>' for s in subs) + '</ul>') if subs else '') +
        '</li>' for t, subs in menu)
    sers = ''.join(f'<li>{a(ser_url(s), s["name"], s["count"], "n2", "ser:" + s["key"])}</li>' for s in C['series'] if s['count'])
    return f'<p class="nt">분류</p><ul class="nv">{cats}</ul><p class="nt">시리즈</p><ul class="nv">{sers}</ul>'


def topbar(cur=None):
    ctop = (cur or '').split('/')[0]
    nav = []
    for top, subs in menu:
        on = ' on' if ctop == top else ''
        if not subs:
            nav.append(f'<div class="gi"><a class="gt{on}" href="{cat_url(top)}">{E(lbl(top))}</a></div>')
        else:
            dd = f'<a href="{cat_url(top)}">전체<span>{count(top)}</span></a>' + ''.join(
                f'<a href="{cat_url(top + "/" + s)}">{E(lbl(s))}<span>{count(top + "/" + s)}</span></a>' for s in subs)
            nav.append(f'<div class="gi"><button class="gt{on}" type="button" aria-haspopup="true">{E(lbl(top))}{SVG["down"]}</button><div class="gd">{dd}</div></div>')
    nav.append(f'<div class="gi"><a class="gt{" on" if ctop.startswith("ser:") or cur == "series" else ""}" href="/series/">시리즈</a></div>')
    return f'''<a class="skip" href="#main">본문 바로가기</a>
<header class="topbar"><div class="wrap">
  <a class="logo" href="/">{C['site']}</a>
  <nav class="gnb" aria-label="주 메뉴">{''.join(nav)}</nav>
  <form class="gs" action="/search/" role="search"><input name="q" type="search" placeholder="글 검색" aria-label="글 검색" autocomplete="off"><button type="submit" aria-label="검색">{SVG['search']}</button></form>
  <a class="gt gl" href="{C['about']}">소개</a>
  <a class="ib sb" href="/search/" aria-label="검색">{SVG['search']}</a>
  <button class="ib" id="theme" type="button" aria-label="화면 모드 전환">{SVG['moon']}</button>
  <button class="ib mb" id="menu" type="button" aria-label="메뉴" aria-expanded="false" aria-controls="drawer">{SVG['menu']}</button>
</div>
<div class="drawer" id="drawer"><div class="wrap">{tree(cur)}<ul class="nv"><li><a class="n1" href="{C['about']}">소개</a></li></ul></div></div></header>'''


def footer():
    return f'''<footer class="ft"><div class="wrap"><span>© {C['site']}</span><nav aria-label="하단 메뉴"><a href="{C['about']}">소개</a><a href="/series/">시리즈</a><a href="/rss.xml">RSS</a></nav></div></footer>
<script src="/site.js?v={VER}" defer></script>
</body></html>'''


def ser_badge(p, link=False):
    if not p['series']:
        return ''
    s = SER[p['series'][0]]
    t = f'{E(s["name"])} {p["series"][1]}/{s["count"]}'
    return f'<a class="sr" href="{ser_url(s)}">{t}</a>' if link else f'<span class="sr">{t}</span>'


def row(p, no=''):
    ex = f'<span class="ex">{E(p["excerpt"])}</span>' if p['excerpt'] and p['excerpt'] != p['title'] else ''
    return (f'<tr><td class="cn">{no}</td><td class="ct"><a href="{purl(p)}"><b>{E(p["title"])}</b>{ex}</a>{ser_badge(p)}</td>'
            f'<td class="cc">{E(leaf(p["cat"]))}</td><td class="cd">{fdate(p["date"])}</td></tr>')


def table(items, nums=None, paged=0, plain=False):
    """nums: list of numbers for the No column (None = descending position)"""
    nums = nums if nums is not None else [len(items) - i for i in range(len(items))]
    body = ''.join(row(p, n) for p, n in zip(items, nums)) or '<tr class="emp"><td colspan="4">글이 없습니다</td></tr>'
    thead = '' if plain else '<thead><tr><th class="cn" scope="col">No</th><th scope="col">제목</th><th class="cc" scope="col">분류</th><th class="cd" scope="col">날짜</th></tr></thead>'
    pg = '<div class="pager"></div>' if paged else ''
    return (f'<div class="pnl"><table class="lst{" nn" if plain else ""}">{thead}'
            f'<tbody{f" data-page={paged}" if paged else ""}>{body}</tbody></table>{pg}</div>')


def crumbs(items):
    """items: [(label, url or None)]"""
    out = ['<a href="/">홈</a>']
    for t, u in items:
        out.append(f'<a href="{u}">{E(t)}</a>' if u else f'<span aria-current="page">{E(t)}</span>')
    return '<nav class="bc" aria-label="현재 위치">' + '<i></i>'.join(out) + '</nav>'


def cat_crumbs(c, link_last=False):
    top, *sub = c.split('/')
    hid = top in HIDDEN or top in UNLISTED
    out = [(lbl(top), None if hid or (not sub and not link_last) else cat_url(top))]
    if sub:
        out.append((lbl(sub[0]), None if hid or not link_last else cat_url(c)))
    return out


def shell(main, cur=None, rail=None, cls=''):
    side = rail if rail is not None else tree(cur)
    return (f'<div class="wrap shell"><aside class="lnb" aria-label="{"글 탐색" if rail is not None else "분류"}">{side}</aside>'
            f'<main id="main" class="main{cls}">{main}</main></div>')


def page_head(title, n=None, bc=None, unit='편'):
    cnt = f'<span class="cnt"><b>{n}</b>{unit}</span>' if n is not None else ''
    return f'{crumbs(bc or [(title, None)])}<div class="ph"><h1>{E(title)}</h1>{cnt}</div>'


def write(path, s):
    full = os.path.join(DIST, unquote(path).lstrip('/'))
    if full.endswith('/'):
        full += 'index.html'
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'w', encoding='utf-8').write(s)


def listing(title, url, items, cur=None, bc=None, tabs='', nums=None, noindex=False, desc=None):
    main = page_head(title, len(items), bc) + tabs + table(items, nums, paged=10)
    return head(title, desc or f'{title} {len(items)}편', url, noindex=noindex, cur=cur) + shell(main, cur) + footer()


# ---------- build ----------
VER = datetime.datetime.now(KST).strftime('%Y%m%d%H%M')
if os.path.exists(DIST):
    shutil.rmtree(DIST)
shutil.copytree(os.path.join(ROOT, 'static'), DIST)

# home
BYID = {p['id']: p for p in allposts}
feat = [BYID[i] for i in C.get('featured', []) if i in BYID]
nser = sum(1 for s in C['series'] if s['count'])


def ser_card(s):
    return (f'<a class="sc" href="{ser_url(s)}"><b>{E(s["name"])}</b><span>{E(s["desc"])}</span>'
            f'<small>{s["count"]}편<i></i>최근 {fdate(s["last"])}</small></a>')


recent = [q for q in posts if q not in feat][:8]
home = f'''<div class="wrap"><section class="hintro">
  <div><h1>{E(C['lead'])}</h1><p>글 {len(posts)}편<i></i>시리즈 {nser}개</p>
  <div class="btns"><a class="btn pri" href="{C['about']}">소개</a><a class="btn" href="/category/">전체 글</a></div></div>
  <img src="/img/cover.webp" alt="" width="720" height="480" decoding="async">
</section></div>''' + shell(
    '<div class="sh"><h2>시리즈</h2><a href="/series/">전체 보기</a></div><div class="sg">' +
    ''.join(ser_card(s) for s in C['series'] if s['count'] and s.get('home')) + '</div>'
    '<div class="sh"><h2>대표 글</h2></div>' + table(feat, list(range(1, len(feat) + 1))) +
    '<div class="sh"><h2>최근 글</h2><a href="/category/">전체 보기</a></div>' +
    table(recent, [len(posts) - posts.index(q) for q in recent]), cur=None, cls=' home')
write('/', head(C['site'], C['lead'], '/') + home + footer())

# all posts + categories
write('/category/', listing('전체 글', '/category/', posts, cur='all'))
for top, subs in menu:
    for c in [top] + [f'{top}/{s}' for s in subs]:
        items = [p for p in posts if in_cat(p, c)]
        tabs = ''
        if subs:
            tabs = '<div class="seg">' + f'<a class="{"on" if c == top else ""}" href="{cat_url(top)}">전체 {count(top)}</a>' + ''.join(
                f'<a class="{"on" if c == top + "/" + s else ""}" href="{cat_url(top + "/" + s)}">{E(lbl(s))} {count(top + "/" + s)}</a>' for s in subs) + '</div>'
        write(cat_url(c), listing(leaf(c), cat_url(c), items, cur=c, bc=cat_crumbs(c), tabs=tabs))

# series
srows = ''.join(
    f'<tr><td class="cn">{i}</td><td class="ct"><a href="{ser_url(s)}"><b>{E(s["name"])}</b><span class="ex">{E(s["desc"])}</span></a></td>'
    f'<td class="cc">{s["count"]}편</td><td class="cd">{fdate(s["last"])}</td></tr>'
    for i, s in enumerate([s for s in C['series'] if s['count']], 1))
write('/series/', head('시리즈', f'연재 글 모음 {nser}개', '/series/', cur='series') + shell(
    page_head('시리즈', nser, unit='개') +
    '<div class="pnl"><table class="lst"><thead><tr><th class="cn" scope="col">No</th><th scope="col">시리즈</th>'
    '<th class="cc" scope="col">편수</th><th class="cd" scope="col">최근 글</th></tr></thead><tbody>' + srows + '</tbody></table></div>',
    cur='series') + footer())
for s in C['series']:
    if s['count']:
        write(ser_url(s), listing(s['name'], ser_url(s), s['posts'], cur='ser:' + s['key'], bc=[('시리즈', '/series/'), (s['name'], None)],
                                  nums=[p['series'][1] for p in s['posts']], desc=f'{s["name"]} {s["count"]}편, {s["desc"]}'))

# tags (only tags shared by 2+ posts)
for t in TAGPAGE:
    items = [p for p in posts if t in p['tags']]
    write(tag_url(t), listing('#' + t, tag_url(t), items, bc=[('태그', None), (t, None)]))


# posts
def related(p, n=3):
    pool = [q for q in posts if q is not p and not (p['series'] and q['series'] and q['series'][0] == p['series'][0])]

    def score(q):
        s = len(set(q['tags']) & set(p['tags'])) * 2
        if q['cat'] == p['cat']:
            s += 3
        elif top_of(q) == top_of(p):
            s += 1
        return (s, q['date'])
    pool.sort(key=score, reverse=True)
    return [q for q in pool[:n] if score(q)[0] > 0]


GISCUS = C['giscus']
for p in allposts:
    hidden = top_of(p) in HIDDEN
    unl = hidden or top_of(p) in UNLISTED
    ser = SER[p['series'][0]] if p['series'] and not hidden else None
    if ser:
        sp = ser['posts']
        i = sp.index(p)
        prev, nxt = (sp[i - 1] if i > 0 else None), (sp[i + 1] if i + 1 < len(sp) else None)
        kp, kn = '이전 편', '다음 편'
    else:
        same = [q for q in allposts if q['cat'] == p['cat']]
        i = same.index(p)
        prev, nxt = (same[i + 1] if i + 1 < len(same) else None), (same[i - 1] if i > 0 else None)
        kp, kn = '이전 글', '다음 글'
    tags = ''.join(f'<a class="ptag" href="{tag_url(t)}">#{E(t)}</a>' for t in p['tags'] if t in TAGPAGE and not hidden)
    pn = (f'<a class="prev" href="{purl(prev)}"><small>{kp}</small><b>{E(prev["title"])}</b></a>' if prev else '<span></span>') + \
         (f'<a class="next" href="{purl(nxt)}"><small>{kn}</small><b>{E(nxt["title"])}</b></a>' if nxt else '')
    body, toc = transform(p)
    paper = ' paper' if p['fmt'] == 'html' and 'var(--g90)' not in body and 'class="pb pb-' not in body else ''
    if p['fmt'] == 'legacy':
        body = f'<div class="legacy">{body}</div>'
    kind = ' k-aws' if p['cat'] == 'Study/AWS' else ''
    # side rail: contents, then the series or the category
    rail = ''
    if toc:
        rail += '<nav class="rtoc" aria-label="목차"><p class="nt">목차</p><ol>' + ''.join(f'<li><a href="#{E(h)}">{E(t)}</a></li>' for h, t in toc) + '</ol></nav>'
    serbox = ''
    if ser:
        lis = ''.join(f'<li{" class=on" if q is p else ""}><a href="{purl(q)}"><span>{q["series"][1]}</span>{E(q["title"])}</a></li>' for q in ser['posts'])
        rail += f'<nav aria-label="시리즈"><p class="nt">시리즈</p><a class="rsn" href="{ser_url(ser)}">{E(ser["name"])}<span>{p["series"][1]}/{ser["count"]}</span></a><ol class="rsl">{lis}</ol></nav>'
        serbox = (f'<details class="serbox"><summary><small>시리즈</small><b>{E(ser["name"])}</b>'
                  f'<span>{p["series"][1]}/{ser["count"]}</span></summary><ol class="rsl">{lis}</ol></details>')
    elif not unl:
        same5 = [q for q in posts if q['cat'] == p['cat']][:6]
        lis = ''.join(f'<li{" class=on" if q is p else ""}><a href="{purl(q)}">{E(q["title"])}</a></li>' for q in same5)
        rail += f'<nav aria-label="같은 분류 글"><p class="nt">{E(leaf(p["cat"]))}</p><ol class="rsl">{lis}</ol><a class="rmore" href="{cat_url(p["cat"])}">전체 보기</a></nav>'
    if not rail:
        rail = tree()
    rel = [] if hidden else related(p)
    relbox = ('<div class="sh"><h2>함께 읽을 글</h2></div>' + table(rel, plain=True)) if rel else ''
    cm = ''
    if GISCUS.get('repo_id') and GISCUS.get('category_id'):
        cm = (f'<div class="sh"><h2>댓글</h2></div><div class="pnl cmt"><script src="https://giscus.app/client.js" data-repo="{GISCUS["repo"]}" '
              f'data-repo-id="{GISCUS["repo_id"]}" data-category="{GISCUS["category"]}" data-category-id="{GISCUS["category_id"]}" '
              f'data-mapping="pathname" data-strict="1" data-reactions-enabled="1" data-emit-metadata="0" data-input-position="top" '
              f'data-theme="preferred_color_scheme" data-lang="ko" data-loading="lazy" crossorigin="anonymous" async></script></div>')
    ld = json.dumps({"@context": "https://schema.org", "@type": "BlogPosting", "headline": p['title'],
                     "datePublished": p['date'].replace(' ', 'T') + ':00+09:00', "dateModified": p['mod'].replace(' ', 'T') + ':00+09:00',
                     "url": f"{C['url']}{purl(p)}", "author": {"@type": "Person", "name": C['site']}}, ensure_ascii=False)
    hl = ''
    if p['fmt'] == 'legacy' and '<pre' in body:
        hl = ('<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github-dark.min.css">'
              '<script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js" defer></script>'
              '<script>addEventListener("DOMContentLoaded",function(){if(window.hljs)document.querySelectorAll(".legacy pre code").forEach(function(e){hljs.highlightElement(e)})})</script>')
    meta = f'<span>{fdate(p["date"])}</span><span>읽는 시간 {p["mins"]}분</span>' + (ser_badge(p, True) if ser else '')
    foot = f'<div class="post-foot">{tags}</div>' if tags else ''
    main = f'''{crumbs(cat_crumbs(p['cat'], True))}
<header class="pth"><h1>{E(p['title'])}</h1><div class="pm">{meta}</div></header>
<article class="post-card{paper}{kind}"><div class="post-body">{body}</div>{foot}</article>
{serbox}<nav class="pn" aria-label="이전 다음">{pn}</nav>
{relbox}{cm}'''
    write(purl(p), head(p['title'], p['excerpt'] or p['title'], purl(p), p['thumb'],
                        f'<script type="application/ld+json">{ld}</script>{hl}', noindex=hidden, cur=None if unl else p['cat']) +
          shell(main, rail=rail, cls=' post' + (' has-toc' if toc else '')) + footer())

# redirects for moved category pages
for old, new in C.get('redirects', {}).items():
    write(old, f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="robots" content="noindex">'
               f'<link rel="canonical" href="{C["url"]}{new}"><meta http-equiv="refresh" content="0; url={new}">'
               f'<title>이동</title></head><body><a href="{new}">이동</a></body></html>')

# search
idx = [dict(i=p['id'], t=p['title'], e=p['excerpt'], c=leaf(p['cat']), d=fdate(p['date']), g=p['tags']) for p in posts]
json.dump(idx, open(os.path.join(DIST, 'search.json'), 'w', encoding='utf-8'), ensure_ascii=False)
write('/search/', head('검색', '글 검색', '/search/', noindex=True) + shell(
    page_head('검색') + '<form class="sf" role="search" onsubmit="return false"><input id="q" type="search" placeholder="검색어 입력" autocomplete="off" aria-label="검색어"></form>'
    '<div class="pnl"><table class="lst"><thead><tr><th class="cn" scope="col">No</th><th scope="col">제목</th><th class="cc" scope="col">분류</th>'
    '<th class="cd" scope="col">날짜</th></tr></thead><tbody id="results"><tr class="emp"><td colspan="4">제목, 요약, 태그에서 찾습니다</td></tr></tbody></table></div>') + footer())

# 404
write('/404.html', head('페이지 없음', '페이지를 찾을 수 없습니다', '/404.html', noindex=True) + shell(
    page_head('페이지를 찾을 수 없습니다') + '<div class="btns"><a class="btn pri" href="/">홈으로</a><a class="btn" href="/search/">검색</a></div>') + footer())

# rss
now = datetime.datetime.now(KST)


def rfc(d):
    return datetime.datetime.strptime(d[:16], '%Y-%m-%d %H:%M').replace(tzinfo=KST).strftime('%a, %d %b %Y %H:%M:%S +0900')


rss = ''.join(f'<item><title>{E(p["title"])}</title><link>{C["url"]}{purl(p)}</link><guid>{C["url"]}{purl(p)}</guid>'
              f'<pubDate>{rfc(p["date"])}</pubDate><category>{E(leaf(p["cat"]))}</category><description>{E(p["excerpt"])}</description></item>' for p in posts[:30])
open(os.path.join(DIST, 'rss.xml'), 'w', encoding='utf-8').write(
    f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{C["site"]}</title><link>{C["url"]}</link>'
    f'<description>{E(C["lead"])}</description><language>ko</language><lastBuildDate>{now.strftime("%a, %d %b %Y %H:%M:%S +0900")}</lastBuildDate>{rss}</channel></rss>')

# sitemap / robots / ads / CNAME
listed_extra = [p for p in allposts if top_of(p) in UNLISTED]
urls = [('/', None), ('/category/', None), ('/series/', None)] + [(cat_url(t), None) for t, _ in menu] + \
       [(cat_url(f'{t}/{s}'), None) for t, ss in menu for s in ss] + [(ser_url(s), None) for s in C['series'] if s['count']] + \
       [(purl(p), p['mod'][:10]) for p in posts + listed_extra]
open(os.path.join(DIST, 'sitemap.xml'), 'w', encoding='utf-8').write(
    '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
    ''.join(f'<url><loc>{C["url"]}{u}</loc>' + (f'<lastmod>{m}</lastmod>' if m else '') + '</url>' for u, m in urls) + '</urlset>')
open(os.path.join(DIST, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\nDisallow: /admin/\nSitemap: {C["url"]}/sitemap.xml\n')
if C.get('adsense'):
    open(os.path.join(DIST, 'ads.txt'), 'w').write(f'google.com, {C["adsense"].replace("ca-", "")}, DIRECT, f08c47fec0942fa0\n')
open(os.path.join(DIST, 'CNAME'), 'w').write(C['url'].split('//')[1] + '\n')
open(os.path.join(DIST, '.nojekyll'), 'w').write('')
print(f'built {len(posts)} listed / {len(allposts)} total posts, {len(TAGPAGE)} tag pages, {len(menu)} top categories -> {DIST}')
