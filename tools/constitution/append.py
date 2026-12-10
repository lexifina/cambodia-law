"""Appends the Constitution of the Kingdom of Cambodia, as amended to 6 August 2022, to cambodia-law (append-only:
new commits on top of main; nothing is rewritten).

    python -X utf8 tools/constitution/append.py --repo DIR [--src DIR] [--dry-run]

1. Fetches the Constitutional Council's trilingual edition of the Constitution (Khmer, English, French; published
   10 October 2023 for the Constitution's 30th anniversary) into --src, or reads it from there, and checks its sha256.
2. Reads the English part (PDF pages 206-299) with the small PDF reader below (standard library only: object
   streams, Flate, ToUnicode CMaps, text operators) and splits it into the preamble, the 17 chapter headings,
   Articles 1-160 and Articles 1-7 of the Additional Constitutional Law of 2004, one Markdown file each in
   constitution/en/ (preamble.md, chapter-NN.md, art-NNN.md, add-art-NNN.md), the layout the folder already had.
   Headings are the bold lines of the PDF; a paragraph starts at the PDF's indent marker (a blank run), and a
   sentence the PDF breaks over a page or a blank line is joined again. Line-end hyphens are kept (by-products,
   high-ranking, Co-Presidents) except the one word break, Consti-tutional.
3. Gate: 160 articles, 17 chapters and 7 additional articles, numbered without gaps; the tenth amendment's
   provisions present (Article 19 new (two), Article 119 new (two), Additional Articles 3 and 4 new (one)).
4. Commits constitution/en/ as one commit credited to the tenth amending law, Kram NS/RKM/0822/007 of 6 August 2022
   (declared urgent, so in force that day), dated 12:00 Asia/Phnom_Penh, with In-force/Source/Kind trailers; then
   constitution/README.md and this script in a commit by Lexifina. The committer is Lexifina, dated now and never
   before the current head. --dry-run writes the files and makes no commit.

The English text is the Council's translation (marked "Unofficial Translation"); only the Khmer text is authentic.
Not done here (see constitution/README.md): the Khmer text, and Kram NS/RKM/0725/029 of 15 July 2025, which
replaced Article 33 and has no official English translation.
"""
import argparse
import datetime as dt
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
import zlib
from pathlib import Path

SRC_URL = 'https://ccc.gov.kh/datapublic/subdata/doclibrary/A000015-2023-update.pdf'
SRC_SHA = '8c3bd0e04d5bf1a89bdba8a1158776aef68d59fc3424708defc59263b38212e9'
A2025_URL = 'https://ccc.gov.kh/datapublic/subdata/doclibrary/constitional_law_33-update-2025.pdf'
A2025_SHA = '012c8bb0dbaad0a662e4ac6cf41fb864d406a450bd8a16dfba6e3fc1a8c5a48a'
EN_PAGES = (206, 299)
SKIP_PAGES = range(276, 296)      # closing signature, annexes, drafting committee, the 2004 Preah Reach Kram
ADD_FROM = 296                    # the Additional Constitutional Law starts here
COMMITTER = ('Lexifina', 'cambodia-law@lexifina.com')
LAW = {
    'author': ('Kram NS/RKM/0822/007 on the amendment of Articles 19, 89, 98, 102, 119 and 125',
               'kram-2022-0822-007@ccc.gov.kh.invalid'),
    'date': '2022-08-06T12:00:00+07:00',
}

# --------------------------------------------------------------------------------------------- PDF reader
WS = b' \t\r\n\f\x00'
DELIM = b'()<>[]{}/%'


class Ref:
    __slots__ = ('n',)

    def __init__(self, n):
        self.n = n


class Name(str):
    pass


class Op(str):
    pass


ESC = {b'n': b'\n', b'r': b'\r', b't': b'\t', b'b': b'\b', b'f': b'\f', b'(': b'(', b')': b')', b'\\': b'\\'}


def tokens(data, pos=0, end=None):
    end = len(data) if end is None else end
    i = pos
    while i < end:
        c = data[i:i + 1]
        if c in WS:
            i += 1
        elif c == b'%':
            while i < end and data[i:i + 1] not in b'\r\n':
                i += 1
        elif c == b'(':
            depth, j, out = 1, i + 1, bytearray()
            while depth:
                ch = data[j:j + 1]
                if ch == b'\\':
                    nx = data[j + 1:j + 2]
                    if nx in ESC:
                        out += ESC[nx]; j += 2
                    elif nx.isdigit():
                        k = j + 1
                        while k < j + 4 and data[k:k + 1].isdigit() and data[k:k + 1] < b'8':
                            k += 1
                        out.append(int(data[j + 1:k], 8) & 255); j = k
                    else:
                        j += 2
                    continue
                if ch == b'(':
                    depth += 1
                elif ch == b')':
                    depth -= 1
                    if not depth:
                        break
                out += ch; j += 1
            yield bytes(out); i = j + 1
        elif data[i:i + 2] in (b'<<', b'>>'):
            yield Op(data[i:i + 2].decode()); i += 2
        elif c == b'<':
            j = data.index(b'>', i)
            h = re.sub(rb'\s', b'', data[i + 1:j])
            yield bytes.fromhex((h + b'0' * (len(h) % 2)).decode()); i = j + 1
        elif c in b'[]{}':
            yield Op(c.decode()); i += 1
        elif c == b'/':
            j = i + 1
            while j < end and data[j:j + 1] not in WS and data[j:j + 1] not in DELIM:
                j += 1
            yield Name(re.sub(r'#([0-9a-fA-F]{2})', lambda m: chr(int(m.group(1), 16)), data[i + 1:j].decode('latin-1')))
            i = j
        else:
            j = i
            while j < end and data[j:j + 1] not in WS and data[j:j + 1] not in DELIM:
                j += 1
            w = data[i:j].decode('latin-1'); i = j
            if re.fullmatch(r'[+-]?(\d+\.?\d*|\.\d+)', w):
                yield float(w) if '.' in w else int(w)
            else:
                yield Op(w)


def parse_objects(it):
    stack = [[]]
    for t in it:
        if isinstance(t, Op):
            if t in ('[', '<<'):
                stack.append([t]); continue
            if t in (']', '>>'):
                items = stack.pop(); kind = items.pop(0)
                stack[-1].append(items if kind == '[' else {items[k]: items[k + 1] for k in range(0, len(items) - 1, 2)})
                continue
            if t == 'R':
                cur = stack[-1]; cur.pop(); n = cur.pop(); cur.append(Ref(n)); continue
            if t in ('true', 'false', 'null'):
                stack[-1].append({'true': True, 'false': False, 'null': None}[t]); continue
        stack[-1].append(t)
    return stack[0]


def content_tokens(data):
    """Content-stream tokens, with arrays (TJ operands) assembled."""
    stack = []
    for t in tokens(data):
        if isinstance(t, Op) and t == '[':
            stack.append([]); continue
        if isinstance(t, Op) and t == ']':
            arr = stack.pop()
            if stack:
                stack[-1].append(arr)
            else:
                yield arr
            continue
        if stack:
            stack[-1].append(t)
        else:
            yield t


def mul(a, b):
    return [a[0] * b[0] + a[1] * b[2], a[0] * b[1] + a[1] * b[3], a[2] * b[0] + a[3] * b[2],
            a[2] * b[1] + a[3] * b[3], a[4] * b[0] + a[5] * b[2] + b[4], a[4] * b[1] + a[5] * b[3] + b[5]]


class Pdf:
    def __init__(self, data):
        self.objs = {}
        for m in re.finditer(rb'(?<![0-9])(\d+)\s+(\d+)\s+obj\b', data):
            body = data[m.end():data.find(b'endobj', m.end())]
            s = re.search(rb'stream\r?\n', body)
            if s and b'endstream' in body:
                self.objs[int(m.group(1))] = (parse_objects(tokens(body[:s.start()]))[0],
                                              body[s.end():body.rfind(b'endstream')])
            else:
                vals = parse_objects(tokens(body))
                self.objs[int(m.group(1))] = (vals[0] if vals else None, None)
        for n, (head, raw) in list(self.objs.items()):
            if isinstance(head, dict) and head.get('Type') == 'ObjStm':
                d = self.stream(n); first = head['First']
                nums = parse_objects(tokens(d[:first]))
                for k in range(0, len(nums), 2):
                    nxt = nums[k + 3] if k + 3 < len(nums) else len(d) - first
                    vals = parse_objects(tokens(d, first + nums[k + 1], first + nxt))
                    self.objs.setdefault(nums[k], (vals[0] if vals else None, None))
        root = int(re.findall(rb'/Root\s+(\d+)\s+\d+\s+R', data)[-1])
        self.pages = []
        self._walk(self.get(self.get(Ref(root))['Pages']), {})

    def get(self, v):
        while isinstance(v, Ref):
            v = self.objs.get(v.n, (None, None))[0]
        return v

    def stream(self, n):
        head, raw = self.objs[n]
        length = self.get(head.get('Length'))
        if isinstance(length, int) and length <= len(raw):
            raw = raw[:length]
        flt = self.get(head.get('Filter'))
        for f in (flt if isinstance(flt, list) else [flt] if flt else []):
            if f != 'FlateDecode':
                raise ValueError(f'unsupported filter {f}')
            raw = zlib.decompressobj().decompress(raw)
        return raw

    def _walk(self, node, inherited):
        inh = dict(inherited)
        if 'Resources' in node:
            inh['Resources'] = node['Resources']
        if node.get('Type') == 'Pages':
            for kid in self.get(node['Kids']):
                self._walk(self.get(kid), inh)
        else:
            page = dict(inh); page.update(node); self.pages.append(page)

    def cmap(self, ref):
        toks = list(tokens(self.stream(ref.n))); m = {}; i = 0
        while i < len(toks):
            if toks[i] == 'beginbfchar':
                i += 1
                while toks[i] != 'endbfchar':
                    m[toks[i]] = toks[i + 1].decode('utf-16-be'); i += 2
            elif toks[i] == 'beginbfrange':
                i += 1
                while toks[i] != 'endbfrange':
                    lo, hi, dst = toks[i:i + 3]
                    a, b = int.from_bytes(lo, 'big'), int.from_bytes(hi, 'big')
                    for c in range(a, b + 1):
                        if isinstance(dst, list):
                            u = dst[c - a].decode('utf-16-be')
                        else:
                            u = (int.from_bytes(dst, 'big') + c - a).to_bytes(len(dst), 'big').decode('utf-16-be', 'replace')
                        m[c.to_bytes(len(lo), 'big')] = u
                    i += 3
            i += 1
        return m

    def lines(self, pno):
        """Page pno (1-based) as lines, each a list of (font name, text) runs. A run is one show operator, or the
        part of a TJ array before or after a gap of half an em or more; whitespace runs are kept (indent markers)."""
        page = self.pages[pno - 1]
        fonts = {}
        for name, ref in (self.get(self.get(page.get('Resources') or {}).get('Font')) or {}).items():
            f = self.get(ref)
            fonts[name] = (re.sub(r'^[A-Z]{6}\+', '', str(f.get('BaseFont', ''))), f.get('Subtype') == 'Type0',
                           self.cmap(f['ToUnicode']) if 'ToUnicode' in f else {})
        cont = page['Contents']
        refs = self.get(cont) if isinstance(self.get(cont), list) else [cont]
        data = b'\n'.join(self.stream(r.n) for r in refs)
        runs = []; font = None; tm = [1, 0, 0, 1, 0, 0]; tlm = list(tm); tl = 0; ctm = [1, 0, 0, 1, 0, 0]
        stack = []; args = []

        def decode(s):
            base, two, cm = fonts[font]; step = 2 if two else 1
            return ''.join(cm.get(s[k:k + step], '' if two else s[k:k + step].decode('cp1252', 'replace'))
                           for k in range(0, len(s), step))

        def show(parts):
            y = mul(tm, ctm)[5]; seg = ''
            for p in parts:
                if isinstance(p, bytes):
                    seg += decode(p)
                elif p <= -500:
                    runs.append((y, fonts[font][0], seg)); seg = ''
            runs.append((y, fonts[font][0], seg))

        def newline():
            nonlocal tlm, tm
            tlm = mul([1, 0, 0, 1, 0, -tl], tlm); tm = list(tlm)

        for t in content_tokens(data):
            if not isinstance(t, Op):
                args.append(t); continue
            if t == 'q': stack.append(list(ctm))
            elif t == 'Q': ctm = stack.pop() if stack else ctm
            elif t == 'cm': ctm = mul(args[-6:], ctm)
            elif t == 'BT': tm = [1, 0, 0, 1, 0, 0]; tlm = list(tm)
            elif t == 'Tf': font = args[-2]
            elif t == 'TL': tl = args[-1]
            elif t == 'Tm': tm = list(args[-6:]); tlm = list(tm)
            elif t in ('Td', 'TD'):
                if t == 'TD': tl = -args[-1]
                tlm = mul([1, 0, 0, 1, args[-2], args[-1]], tlm); tm = list(tlm)
            elif t == 'T*': newline()
            elif t == 'Tj': show([args[-1]])
            elif t in ("'", '"'): newline(); show([args[-1]])
            elif t == 'TJ': show(args[-1])
            args = []
        out = []
        for y, f, s in runs:
            if s:
                if out and abs(out[-1][0] - y) < 2:
                    out[-1][1].append((f, s))
                else:
                    out.append((y, [(f, s)]))
        return [L for _, L in out]


# --------------------------------------------------------------------------------------------- English text
SOFT = {('Consti-', 'tutional')}      # the one line-end hyphen that splits a word rather than joining two


def clean(s):
    return s.replace('ﬁ ', 'fi').replace('ﬂ ', 'fl').replace('ﬁ', 'fi').replace('ﬂ', 'fl') \
            .replace(' ', ' ')


def pdf_lines(pdf, a, b):
    """(page, text, font of the first non-blank run); an indent marker at the start of a line becomes a blank line."""
    for p in range(a, b + 1):
        for runs in pdf.lines(p):
            if runs and not runs[0][1].strip() and len(runs) > 1:
                yield p, ' ', runs[0][0]
                runs = runs[1:]
            fonts = [f for f, s in runs if s.strip()]
            yield p, clean(''.join(s for f, s in runs)), (fonts[0] if fonts else '')


def roman(r):
    v = {'I': 1, 'V': 5, 'X': 10, 'L': 50}
    return sum(-v[c] if i + 1 < len(r) and v[r[i + 1]] > v[c] else v[c] for i, c in enumerate(r))


def parse_en(lines):
    units, order = {}, []
    st = {'cur': None, 'para': [], 'chapter_open': False, 'stop': False}

    def flush():
        para, cur = st['para'], st['cur']
        st['para'] = []
        if not para or cur is None:
            return
        txt = ''
        for x in (x.strip() for _, x in para if x.strip()):
            if re.search(r'[A-Za-z]-$', txt) and x[:1].isalpha():
                txt = txt[:-1] + x if (txt.rsplit(' ', 1)[-1], x.split(' ', 1)[0]) in SOFT else txt + x
            else:
                txt = (txt + ' ' + x) if txt else x
        txt = re.sub(r'\s+', ' ', txt).strip()
        u = units[cur]
        if txt and u['paras'] and not u['paras'][-1].endswith(('.', ';', ':', ',', '!', '?')) \
                and not re.match(r'([a-z] ?)?-', txt) \
                and not (re.match(r'([a-z] ?)?-', u['paras'][-1]) and txt[0].isupper() and len(txt) > 20):
            u['paras'][-1] += ' ' + txt         # a sentence the PDF breaks over a page or a blank line
        elif txt:
            u['paras'].append(txt)

    def start(key, head):
        flush(); st['cur'] = key; order.append(key); units[key] = {'head': head, 'paras': []}

    for p, t, font in lines:
        s = t.strip(); bold = 'Bold' in font
        if st['stop'] or p in SKIP_PAGES or ('Italic' in font and 'Translation' in s):
            continue
        if re.fullmatch(r'\d+', s) and not bold:
            continue                                  # page numbers
        if s == '':
            flush(); continue
        if bold and s == 'PREAMBLE':
            start('preamble', ['Preamble']); continue
        m = re.match(r'CHAPTER\s+([IVXL]+)\b', s) if bold else None
        if m:
            start(f'chapter-{roman(m.group(1)):02d}', [s]); st['chapter_open'] = True; continue
        m = re.match(r'Article\s*(\d+)\s*\.?\s*(.*)$', s) if bold else None
        if m:
            st['chapter_open'] = False
            n = int(m.group(1)); label = m.group(2).strip().rstrip('.').strip()
            if p >= ADD_FROM:
                label = re.sub(r'\s*of the Additional Constitutional Law$', '', label)
                key, head = f'add-art-{n:03d}', f'Additional provision, Art. {n}'
            else:
                key, head = f'art-{n:03d}', f'Art. {n}'
            start(key, [head + (f' ({label})' if label else '')]); continue
        if bold and st['chapter_open']:
            flush(); hd = units[st['cur']]['head']
            if len(hd) == 1:
                hd.append(s)
            else:
                hd[-1] += ' ' + s
            continue
        if p >= ADD_FROM and bold and not st['cur'].startswith('add-art'):
            continue                                  # the Additional Constitutional Law's title
        if s.startswith('Phnom Penh, July 13, 2004'):
            flush(); st['stop'] = True; continue
        st['para'].append((p, s))
    flush()
    return {k: ''.join(f'# {h}\n' for h in units[k]['head']) + ''.join(x + '\n' for x in units[k]['paras'])
            for k in order}


def gate(files):
    keys = list(files)
    arts = [k for k in keys if k.startswith('art-')]
    adds = [k for k in keys if k.startswith('add-art-')]
    chaps = [k for k in keys if k.startswith('chapter-')]
    assert arts == [f'art-{n:03d}' for n in range(1, 161)], 'articles 1-160'
    assert adds == [f'add-art-{n:03d}' for n in range(1, 8)], 'additional articles 1-7'
    assert sorted(chaps) == [f'chapter-{n:02d}' for n in range(1, 18)], 'chapters 1-17'
    assert keys[0] == 'preamble' and len(keys) == 185
    assert all(files[k].count('\n') >= 2 for k in arts + adds + ['preamble']), 'every article has text'
    assert files['art-019'].startswith('# Art. 19 (new (two))\n')
    assert files['art-119'].startswith('# Art. 119 (new (two))\n')
    assert 'must be a Member of the National Assembly holding only one Khmer nationality' in files['art-119']
    assert files['add-art-003'].startswith('# Additional provision, Art. 3 (new (one))\n')
    assert files['add-art-004'].startswith('# Additional provision, Art. 4 (new (one))\n')


# --------------------------------------------------------------------------------------------- fetch, write, commit
def fetch(url, path, sha):
    if not path.exists():
        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
                          'Chrome/131.0 Safari/537.36',
            'Accept': '*/*', 'Accept-Language': 'en-US,en;q=0.9', 'Referer': 'https://ccc.gov.kh/library.php'})
        with urllib.request.urlopen(req, timeout=300) as r:
            path.write_bytes(r.read())
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != sha:
        sys.exit(f'{path.name}: sha256 {got}, expected {sha}')
    return path.read_bytes()


def git(repo, *args, env=None, inp=None):
    e = dict(os.environ); e.update(env or {})
    r = subprocess.run(['git', '-c', f'user.name={COMMITTER[0]}', '-c', f'user.email={COMMITTER[1]}',
                        '-c', 'core.autocrlf=false', *args],
                       cwd=repo, env=e, input=inp, capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        sys.exit(f'git {args[0]}: {r.stderr.strip()}')
    return r.stdout.strip()


def commit(repo, paths, author, adate, message):
    head_ct = int(git(repo, 'log', '-1', '--format=%ct', 'HEAD'))
    now = max(int(dt.datetime.now(dt.timezone.utc).timestamp()), head_ct)
    git(repo, 'add', '-A', '--', *paths)
    env = {'GIT_AUTHOR_NAME': author[0], 'GIT_AUTHOR_EMAIL': author[1], 'GIT_AUTHOR_DATE': adate,
           'GIT_COMMITTER_NAME': COMMITTER[0], 'GIT_COMMITTER_EMAIL': COMMITTER[1],
           'GIT_COMMITTER_DATE': f'{now} +0000'}
    git(repo, 'commit', '-q', '-F', '-', env=env, inp=message)
    return git(repo, 'rev-parse', 'HEAD')


EN_MESSAGE = """Constitution, English: as amended by Kram NS/RKM/0822/007, in force 2022-08-06

The Constitution of the Kingdom of Cambodia in English, as amended to the tenth amendment: the Constitutional Law
on the amendment of Articles 19 new (one), 89, 98 new, 102 new, 119 new (one) and 125 new of the Constitution and
Articles 3 new and 4 new of the Additional Constitutional Law, promulgated by Kram NS/RKM/0822/007 of 6 August 2022
and declared urgent, so in force that day.

Text: the English part of the Constitutional Council's trilingual edition (Khmer, English, French) for the
Constitution's 30th anniversary, published 10 October 2023, which its publisher marks "Unofficial Translation";
the Khmer text alone is authentic. It replaces the Senate's English edition as amended to February 2008, a
different translation, so the wording changes throughout, and brings in at once the amendments of 23 October 2014
(Kram NS/RKM/1014/022: Article 76, Chapter XV new (two) on the National Election Committee, Articles 150-158
renumbered 152-160), 27 February 2018 (Kram NS/RKM/0218/002: Articles 34, 42, 49, 53, 118), 3 November 2021
(Kram NS/RKM/1121/016: Articles 19, 82, 106, 119, 137 and Additional Articles 3, 4) and 6 August 2022. No official
English text of the versions in between is held, so they are not separate commits.

185 files: the preamble, the headings of Chapters I-XVII, Articles 1-160, and Articles 1-7 of the Additional
Constitutional Law of 2004 aiming to ensure the regular functioning of the national institutions, as amended. The
annexes (flag, anthem, coat of arms, oaths) are not included.

Kind: constitution
In-force: 2022-08-06
In-force-basis: promulgation
Promulgated: 2022-08-06
Document-number: NS/RKM/0822/007
Act: Const.
Provisions: 185
Language: en
Source: {url}
Source-sha256: {sha}
"""

TOOL_MESSAGE = """Constitution: README and tools/constitution/append.py

constitution/README.md names the act, the version held in en/ (as amended to 6 August 2022), its source and
sha256, and what is not held yet: Kram NS/RKM/0725/029 of 15 July 2025, which replaced Article 33 and has no
official English translation, and the Khmer text. tools/constitution/append.py fetches the Constitutional
Council's edition, reads its English pages with a standard-library PDF reader and recreates constitution/en/ and
these commits.
"""


def readme(retrieved):
    return f"""# Constitution of the Kingdom of Cambodia

រដ្ឋធម្មនុញ្ញនៃព្រះរាជាណាចក្រកម្ពុជា. Adopted by the Constituent Assembly on 21 September 1993 and promulgated on
24 September 1993. The Khmer text alone is authentic.

## en/

The English translation published by the Constitutional Council of Cambodia in its trilingual edition (Khmer,
English, French) for the Constitution's 30th anniversary, published 10 October 2023, which marks it "Unofficial
Translation". Text as amended to Kram NS/RKM/0822/007 of 6 August 2022, in force that day.

`preamble.md`, `chapter-NN.md` (the headings of Chapters I-XVII), `art-NNN.md` (Articles 1-160) and
`add-art-NNN.md` (Articles 1-7 of the Additional Constitutional Law of 2004 aiming to ensure the regular
functioning of the national institutions, as amended): 185 files. Headings keep the edition's amendment labels,
e.g. `# Art. 152 (new-two (former Article 150 new))`. The annexes (flag, anthem, coat of arms, oaths) are not
included.

## Amendments since 2008

| Promulgated | Kram | Provisions | In en/ |
| --- | --- | --- | --- |
| 2014-10-23 | NS/RKM/1014/022 | Art. 76; Chapter XV new (two), National Election Committee; Arts. 150-158 renumbered 152-160 | yes |
| 2018-02-27 | NS/RKM/0218/002 | Arts. 34, 42, 49, 53, 118 | yes |
| 2021-11-03 | NS/RKM/1121/016 | Arts. 19, 82, 106, 119, 137; Additional Arts. 3, 4 | yes |
| 2022-08-06 | NS/RKM/0822/007 | Arts. 19, 89, 98, 102, 119, 125; Additional Arts. 3, 4 | yes |
| 2025-07-15 | NS/RKM/0725/029 | Art. 33 | no |

The laws of 2021, 2022 and 2025 were declared urgent and took effect on promulgation.

## Not held yet

- Article 33 as replaced by the Constitutional Law of Kram NS/RKM/0725/029 of 15 July 2025 (adopted by the National
  Assembly on 11 July and reviewed by the Senate on 14 July 2025). No official English translation has been
  published, so `en/art-033.md` still has the earlier wording. The official Khmer text of the new Article 33 is:

  > ប្រជាពលរដ្ឋខ្មែរមិនអាចត្រូវបាននិរទេស ឬចាប់បញ្ជូនខ្លួនទៅឱ្យប្រទេសក្រៅណាមួយឡើយ លើកលែងតែមានកិច្ចព្រមព្រៀងជាមួយគ្នាទៅវិញទៅមក។
  >
  > ប្រជាពលរដ្ឋខ្មែរដែលកំពុងរស់នៅឯបរទេសត្រូវបានរដ្ឋគាំពារ។
  >
  > ការទទួលសញ្ជាតិខ្មែរ និងការបាត់សញ្ជាតិខ្មែរ ដោយរួមទាំងការដកសញ្ជាតិខ្មែរ ត្រូវកំណត់ក្នុងច្បាប់។

- The Khmer text (`km/`). The Council's edition sets it in fonts whose text layer maps glyphs to the wrong Khmer
  characters, so it cannot be read from the PDF; it needs a transcription checked against the page images.

## Sources

Retrieved {retrieved} from the Constitutional Council of Cambodia's library (ccc.gov.kh):

- <{SRC_URL}> (English pages 206-299), sha256 `{SRC_SHA}`
- <{A2025_URL}> (the 2025 Kram, scanned), sha256 `{A2025_SHA}`

Recreate `en/` and these commits with `python -X utf8 tools/constitution/append.py --repo .` (standard library and
git only).
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--repo', required=True, type=Path)
    ap.add_argument('--src', type=Path, default=Path(tempfile.gettempdir()) / 'cambodia-constitution-src',
                    help='download folder, kept out of the repository')
    ap.add_argument('--retrieved', default='2026-12-09', help='retrieval date written in constitution/README.md')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    a.src.mkdir(parents=True, exist_ok=True)
    pdf = Pdf(fetch(SRC_URL, a.src / 'A000015-2023-update.pdf', SRC_SHA))
    fetch(A2025_URL, a.src / 'constitional_law_33-update-2025.pdf', A2025_SHA)
    files = parse_en(pdf_lines(pdf, *EN_PAGES))
    gate(files)
    en = a.repo / 'constitution' / 'en'
    en.mkdir(parents=True, exist_ok=True)
    for old in en.glob('*.md'):
        old.unlink()
    for k, text in files.items():
        (en / f'{k}.md').write_text(text, encoding='utf-8', newline='\n')
    print(f'constitution/en: {len(files)} files')
    if a.dry_run:
        (a.repo / 'constitution' / 'README.md').write_text(readme(a.retrieved), encoding='utf-8', newline='\n')
        return
    h1 = commit(a.repo, ['constitution/en'], LAW['author'], LAW['date'], EN_MESSAGE.format(url=SRC_URL, sha=SRC_SHA))
    (a.repo / 'constitution' / 'README.md').write_text(readme(a.retrieved), encoding='utf-8', newline='\n')
    tool = a.repo / 'tools' / 'constitution' / 'append.py'
    if Path(__file__).resolve() != tool.resolve():
        tool.parent.mkdir(parents=True, exist_ok=True)
        tool.write_bytes(Path(__file__).read_bytes())
    h2 = commit(a.repo, ['constitution/README.md', 'tools/constitution/append.py'], COMMITTER,
                dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S+0000'), TOOL_MESSAGE)
    print(h1, h2)


if __name__ == '__main__':
    main()
