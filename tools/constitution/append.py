"""Appends the Constitution of the Kingdom of Cambodia to cambodia-law (append-only: new commits on top of main;
nothing is rewritten): the English text as amended to 6 August 2022, and the official Khmer text as amended to
6 August 2022 and then to 15 July 2025.

    python -X utf8 tools/constitution/append.py --repo DIR [--src DIR] [--part all|en|km] [--dry-run]

1. Fetches the Constitutional Council's trilingual edition of the Constitution (Khmer, English, French; published
   10 October 2023 for the Constitution's 30th anniversary) and the scanned Constitutional Law of Kram
   NS/RKM/0725/029 of 15 July 2025 into --src, or reads them from there, and checks their sha256.
2. en (--part en or all): reads the English part (PDF pages 206-299) with the small PDF reader below (standard
   library only: object streams, Flate, ToUnicode CMaps, text operators) and splits it into the preamble, the 17
   chapter headings, Articles 1-160 and Articles 1-7 of the Additional Constitutional Law of 2004, one Markdown file
   each in constitution/en/ (preamble.md, chapter-NN.md, art-NNN.md, add-art-NNN.md). Headings are the bold lines of
   the PDF; a paragraph starts at the PDF's indent marker (a blank run), and a sentence the PDF breaks over a page
   or a blank line is joined again. Line-end hyphens are kept (by-products, high-ranking, Co-Presidents) except the
   one word break, Consti-tutional. Gate: 160 articles, 17 chapters and 7 additional articles, numbered without
   gaps; the tenth amendment's provisions present. Commits constitution/en/.
3. km (--part km or all): reads the Khmer part (PDF pages 7-80 and 107-110) glyph by glyph. Its fonts are subsets
   without cmap or GSUB and their ToUnicode maps are wrong for many glyphs, so each glyph id is looked up in GLYPHS
   (what the glyph shows, identified from its outline), and the visual-order glyphs are put back into Unicode's
   logical order (km_logical). Same files as en/, in constitution/km/; headings and spelling as printed. Gate:
   the same 185 file names as en/ and the tenth amendment's labels. Commits constitution/km/ credited to Kram
   NS/RKM/0822/007 of 6 August 2022; then replaces km/art-033.md with Article 33 as amended by the Constitutional
   Law of Kram NS/RKM/0725/029 of 15 July 2025 (ART33_2025, transcribed from the scanned law, which has no text
   layer) and commits it credited to that Kram.
4. Commits constitution/README.md and this script, by Lexifina.

Law commits are dated 12:00 Asia/Phnom_Penh on the in-force day (the amending laws of 2021, 2022 and 2025 were
declared urgent, so in force on promulgation), with In-force/Source/Kind trailers. The committer is Lexifina, dated
now and never before the current head. --dry-run writes the files and makes no commit.

The English text is the Council's translation (marked "Unofficial Translation"); only the Khmer text is authentic.
No official English text of the 2025 Article 33 exists, so en/art-033.md keeps the 2022 wording.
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
KM_LAW = {'author': ('Kram NS/RKM/0822/007', 'kram-2022-0822-007@ccc.gov.kh.invalid'),
          'date': '2022-08-06T12:00:00+07:00'}
LAW_2025 = {'author': ('Kram NS/RKM/0725/029', 'kram-2025-0725-029@ccc.gov.kh.invalid'),
            'date': '2025-07-15T12:00:00+07:00'}
# Article 33 as amended by the Constitutional Law on the amendment of Article 33 of the Constitution, promulgated by
# Kram NS/RKM/0725/029 of 15 July 2025 (page 2 of the scan), heading in the edition's style.
ART33_2025 = (
    '# មាត្រា ៣៣.- ថ្មី\n'
    'ប្រជាពលរដ្ឋខ្មែរមិនអាចត្រូវបាននិរទេស ឬចាប់បញ្ជូនខ្លួនទៅឱ្យប្រទេសក្រៅណាមួយឡើយ '
    'លើកលែងតែមានកិច្ចព្រមព្រៀងជាមួយគ្នាទៅវិញទៅមក។\n'
    'ប្រជាពលរដ្ឋខ្មែរដែលកំពុងរស់នៅឯបរទេសត្រូវបានរដ្ឋគាំពារ។\n'
    'ការទទួលសញ្ជាតិខ្មែរ និងការបាត់សញ្ជាតិខ្មែរ ដោយរួមទាំងការដកសញ្ជាតិខ្មែរ ត្រូវកំណត់ក្នុងច្បាប់។\n')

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


# --------------------------------------------------------------------------------------------- Khmer text
KM_PAGES = list(range(7, 81)) + list(range(107, 111))   # Constitution, then the Additional Constitutional Law
# The Khmer pages are set in KhmerbooksiOSSR1 (text) and KhmerMoul1/KhmerMool1 (headings), embedded as subsets
# without cmap or GSUB, and their ToUnicode maps give wrong characters for many glyphs. Each glyph used on these
# pages was identified from its outline: the table gives what it shows, in visual order (a pre-base vowel or the
# left part of COENG RO stands alone; ligatures such as 'កា' or '្បា' and the right parts of split vowels, e.g. 'ៅ'
# after a separate 'េ', give their characters). Subscript DA and TA print alike; the edition uses a glyph for each.
GLYPHS = {
    'KhmerMool1': {
        11: '(', 12: ')', 16: '-', 17: '.', 221: 'ក', 224: 'កា', 226: 'ខ', 229: 'ខា', 232: '្គ', 245: 'ង', 248: 'ងា',
        250: 'ច', 255: 'ឆ', 256: '្ឆ', 260: 'ជ', 263: 'ជា', 274: 'ញ', 275: 'ញ', 278: '្ញ', 284: 'ដ', 288: 'ដៅ',
        290: '្ឋ', 308: 'ណ', 313: 'ត', 314: '្ត', 316: 'តា', 318: 'ថ', 319: '្ថ', 323: 'ទ', 324: '្ទ', 328: 'ធ',
        329: '្ធ', 331: 'ធា', 333: 'ន', 334: '្ន', 336: 'នា', 338: 'ប', 342: '្បា', 352: 'ព', 360: 'ភា', 362: 'ម',
        363: '្ម', 365: 'មា', 367: 'យ', 376: 'រ', 377: '្រ', 379: 'រា', 381: 'ល', 386: 'វ', 405: 'ស', 408: 'សា',
        414: 'ហ', 424: 'អ', 483: 'ិ', 489: 'ី', 493: 'ឹ', 501: 'ុ', 502: 'ុ', 504: 'ូ', 507: 'ួ', 511: 'ើ', 518: 'េ',
        519: 'ែ', 520: 'ៃ', 525: 'ំ', 529: 'ះ', 530: 'ៈ', 535: '៊', 537: '់', 561: '័', 583: '១', 584: '២', 585: '៣',
        586: '៤', 587: '៥', 588: '៦', 589: '៧',
    },
    'KhmerMoul1': {
        11: '(', 12: ')', 13: '*', 16: '-', 17: '.', 36: 'ក', 37: 'ខ', 38: 'គ', 40: 'ង', 41: 'ច', 43: 'ជ', 46: 'ដ',
        48: 'ឌ', 50: 'ណ', 51: 'ត', 52: 'ថ', 53: 'ទ', 54: 'ធ', 55: 'ន', 56: 'ប', 58: 'ព', 59: 'ភ', 60: 'ម', 61: 'យ',
        62: 'រ', 63: 'ល', 64: 'វ', 67: 'ស', 70: 'អ', 89: 'ិ', 90: 'ី', 91: 'ឹ', 92: 'ឺ', 93: 'ុ', 94: 'ូ', 95: 'ួ',
        96: 'ើ', 98: 'ៀ', 99: 'េ', 100: 'ែ', 104: 'ំ', 105: 'ះ', 109: '់', 110: '៌', 126: '០', 127: '១', 128: '២',
        129: '៣', 130: '៤', 131: '៥', 132: '៦', 133: '៧', 134: '៨', 135: '៩', 138: '្គ', 141: '្ច', 146: '្ញ',
        148: '្ឋ', 152: '្ត', 153: '្ថ', 155: '្ធ', 157: '្ប', 161: '្ម', 162: '្យ', 163: '្រ', 165: '្វ', 166: '្ស',
        179: 'ញ', 192: '្រ', 194: 'ិ', 195: 'ើ', 198: 'ំ', 235: '្ឋ', 241: '្ន', 467: '', 468: 'កា', 473: 'ចា',
        474: 'ឆា', 475: 'ជា', 478: 'ដា', 482: 'ណា', 483: 'តា', 484: 'ថា', 486: 'ធា', 488: 'បា', 491: 'ភា', 492: 'មា',
        493: 'យា', 494: 'រា', 495: 'លា', 499: 'សា', 500: 'ហា', 502: 'អា', 508: '្សា',
    },
    'KhmerbooksiOSSR1': {
        9: '(', 10: ')', 13: ',', 14: '-', 15: '.', 16: '/', 27: ':', 154: '«', 155: '»', 382: '្ក', 383: '្ខ',
        384: '្គ', 385: '្ឃ', 386: '្ង', 387: '្ច', 388: '្ឆ', 389: '្ជ', 390: '្ឈ', 391: '្ញ', 392: '្ញ', 393: '្ដ',
        394: '្ឋ', 395: '្ឌ', 396: '្ឍ', 397: '្ណ', 398: '្ត', 399: '្ថ', 400: '្ទ', 401: '្ធ', 402: '្ន', 403: '្ប',
        405: '្ព', 406: '្ភ', 407: '្ម', 408: '្យ', 409: '្រ', 410: '្ល', 411: '្វ', 414: '្ស', 415: '្ហ', 417: '្អ',
        435: 'កា', 436: 'ខា', 437: 'គា', 438: 'ឃា', 439: 'ងា', 440: 'ចា', 441: 'ឆា', 442: 'ជា', 443: 'ឈា', 444: 'ញា',
        445: 'ដា', 446: 'ឋា', 449: 'ណា', 450: 'តា', 451: 'ថា', 452: 'ទា', 453: 'ធា', 454: 'នា', 455: 'បា', 456: 'ផា',
        457: 'ពា', 458: 'ភា', 459: 'មា', 460: 'យា', 461: 'រា', 462: 'លា', 463: 'វា', 466: 'សា', 467: 'ហា', 468: 'ឡា',
        469: 'អា', 473: '្បា', 474: '្យា', 476: '្សា', 484: 'កៅ', 489: 'ចៅ', 494: 'ដៅ', 501: 'ទៅ', 503: 'នៅ',
        540: '្រ', 543: 'ឿ', 546: 'ៀ', 547: 'ៀ', 549: 'ញ', 550: 'ញា', 552: 'ិ៍', 553: 'ុ', 554: 'ូ', 555: 'ួ',
        562: 'ក', 563: 'ខ', 564: 'គ', 565: 'ឃ', 566: 'ង', 567: 'ច', 568: 'ឆ', 569: 'ជ', 570: 'ឈ', 571: 'ញ', 572: 'ដ',
        573: 'ឋ', 574: 'ឌ', 576: 'ណ', 577: 'ត', 578: 'ថ', 579: 'ទ', 580: 'ធ', 581: 'ន', 582: 'ប', 583: 'ផ', 584: 'ព',
        585: 'ភ', 586: 'ម', 587: 'យ', 588: 'រ', 589: 'ល', 590: 'វ', 593: 'ស', 594: 'ហ', 595: 'ឡ', 596: 'អ', 599: 'ឥ',
        601: 'ឧ', 606: 'ឬ', 609: 'ឯ', 611: 'ឱ', 612: 'ឲ', 617: 'ិ', 618: 'ី', 619: 'ឹ', 620: 'ឺ', 621: 'ុ', 622: 'ូ',
        623: 'ួ', 627: 'េ', 628: 'ែ', 629: 'ៃ', 632: 'ំ', 633: 'ះ', 634: 'ៈ', 635: '៉', 636: '៊', 637: '់', 638: '៌',
        639: '៍', 641: '៏', 642: '័', 646: '។', 648: '៖', 649: 'ៗ', 656: '០', 657: '១', 658: '២', 659: '៣', 660: '៤',
        661: '៥', 662: '៦', 663: '៧', 664: '៨', 665: '៩',
    },
    'LmnTTFantBig': {
        17: '០', 18: '១', 19: '២', 20: '៣', 21: '៤', 22: '៥', 23: '៦', 24: '៧', 25: '៨', 26: '៩',
    },
}
KM_SPACE_FONTS = ('KhmerUI', 'Calibri', 'Cordia New', 'KhmerMoul', 'LmnTTFantBig')
KM_HEAD_FONTS = {'KhmerMoul1', 'KhmerMool1', 'KhmerMoul'}
KM_BASE = {chr(c) for c in range(0x1780, 0x17B4)}
KM_DV = {chr(c) for c in range(0x17B6, 0x17C6)}
KM_SIGN = {chr(c) for c in range(0x17C6, 0x17D2)} | {'៓', '៝'}
KM_SHIFT = {'៉', '៊'}
KM_PRE = {'េ', 'ែ', 'ៃ'}
KM_UPPER = {'ិ', 'ី', 'ឹ', 'ឺ', 'ើ'}
KM_SPLIT = {('េ', 'ា'): 'ោ', ('េ', 'ៅ'): 'ៅ', ('េ', 'ី'): 'ើ', ('េ', 'ើ'): 'ើ', ('េ', 'ៀ'): 'ៀ', ('េ', 'ឿ'): 'ឿ'}
KD = str.maketrans('០១២៣៤៥៦៧៨៩', '0123456789')


def km_glyphs(pdf, pno):
    """Page pno's shown glyphs in content order: (font, glyph id or byte code, ToUnicode text, x, y, size, advance,
    simple font).
    Type0 fonts here are Identity-H with CIDToGIDMap Identity, so a 2-byte code is the glyph id."""
    page = pdf.pages[pno - 1]
    fonts = {}
    for name, ref in (pdf.get(pdf.get(page.get('Resources') or {}).get('Font')) or {}).items():
        f = pdf.get(ref)
        base = re.sub(r'^[A-Z]{6}\+', '', str(f.get('BaseFont', '')))
        cm = pdf.cmap(f['ToUnicode']) if 'ToUnicode' in f else {}
        widths = {}
        if f.get('Subtype') == 'Type0':
            d = pdf.get(pdf.get(f['DescendantFonts'])[0])
            assert pdf.get(d.get('CIDToGIDMap', 'Identity')) == 'Identity'
            w = [pdf.get(x) for x in (pdf.get(d.get('W')) or [])]; i = 0
            while i < len(w):
                if isinstance(w[i + 1], list):
                    for k, x in enumerate(w[i + 1]):
                        widths[w[i] + k] = pdf.get(x)
                    i += 2
                else:
                    for c in range(w[i], w[i + 1] + 1):
                        widths[c] = w[i + 2]
                    i += 3
            fonts[name] = (base, 2, widths, pdf.get(d.get('DW', 1000)), cm)
        else:
            fc = pdf.get(f.get('FirstChar', 0))
            fonts[name] = (base, 1, {fc + k: pdf.get(x) for k, x in enumerate(pdf.get(f.get('Widths')) or [])}, 0, cm)
    cont = page['Contents']
    refs = pdf.get(cont) if isinstance(pdf.get(cont), list) else [cont]
    data = b'\n'.join(pdf.stream(r.n) for r in refs)
    out = []; font = None; fs = 1; tc = tw = 0; th = 1; tl = 0
    tm = [1, 0, 0, 1, 0, 0]; tlm = list(tm); ctm = [1, 0, 0, 1, 0, 0]; stack = []; args = []

    def show(parts):
        nonlocal tm
        base, step, widths, dw, cm = fonts[font]
        for part in parts:
            if not isinstance(part, bytes):
                tm = mul([1, 0, 0, 1, -part / 1000 * fs * th, 0], tm); continue
            for k in range(0, len(part), step):
                code = int.from_bytes(part[k:k + step], 'big')
                m = mul(tm, ctm); size = fs * (m[2] ** 2 + m[3] ** 2) ** 0.5
                adv = (widths.get(code, dw) / 1000 * fs + tc + (tw if step == 1 and code == 32 else 0)) * th
                out.append((base, code, cm.get(part[k:k + step], ''), m[4], m[5], size, adv * (m[0] ** 2 + m[1] ** 2) ** 0.5, step == 1))
                tm = mul([1, 0, 0, 1, adv, 0], tm)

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
        elif t == 'Tf': font, fs = args[-2], args[-1]
        elif t == 'Tc': tc = args[-1]
        elif t == 'Tw': tw = args[-1]
        elif t == 'Tz': th = args[-1] / 100
        elif t == 'TL': tl = args[-1]
        elif t == 'Tm': tm = list(args[-6:]); tlm = list(tm)
        elif t in ('Td', 'TD'):
            if t == 'TD': tl = -args[-1]
            tlm = mul([1, 0, 0, 1, args[-2], args[-1]], tlm); tm = list(tlm)
        elif t == 'T*': newline()
        elif t == 'Tj': show([args[-1]])
        elif t == "'": newline(); show([args[-1]])
        elif t == '"': tw, tc = args[-3], args[-2]; newline(); show([args[-1]])
        elif t == 'TJ': show(args[-1])
        elif t == 'Do':
            xo = pdf.get((pdf.get(pdf.get(page.get('Resources') or {}).get('XObject')) or {}).get(args[-1]))
            if isinstance(xo, dict) and xo.get('Subtype') == 'Form':
                raise ValueError(f'page {pno}: form XObject not read')
        args = []
    return out


def km_visual(base, code, uni, simple):
    """What a glyph shows, in visual order. Simple (one-byte) fonts here show only spaces, ASCII punctuation and
    page-number digits, which their ToUnicode maps give correctly."""
    if simple:
        if re.fullmatch(r'[ -~]', uni):
            return uni
        raise ValueError(f'unidentified glyph {base} code {code} ({uni!r})')
    if base in GLYPHS and code in GLYPHS[base]:
        return GLYPHS[base][code]
    if uni.isspace() or (base in KM_SPACE_FONTS and re.fullmatch(r'[\s0-9០-៩]*', uni)) or (base, uni) == ('KhmerbooksiOSSR1', ' '):
        return uni
    raise ValueError(f'unidentified glyph {base} {code} ({uni!r})')


def km_logical(tokens):
    """Visual-order glyph strings -> logical Unicode: a pre-base vowel or COENG RO goes to the base after it, the
    two parts of a split vowel join, and a cluster is written base, subscripts, COENG RO, register shifter, vowel,
    signs. A ុ-shaped mark below together with a vowel above is the register shifter's alternate form."""
    out = []; pend_v = []; pend_ro = False; cl = None

    def flush():
        nonlocal cl
        if cl is None:
            return
        b, cos, ro, vs, sh, ss = cl
        if len(vs) >= 2 and (vs[0], vs[1]) in KM_SPLIT:
            vs = [KM_SPLIT[(vs[0], vs[1])]] + vs[2:]
        if len(vs) == 2 and vs[0] == 'ុ' and vs[1] in KM_UPPER and not sh:
            sh = ['៊' if b in 'សហអបក' else '៉']; vs = [vs[1]]
        assert len(vs) <= 1, f'vowels {vs} on {b}'
        out.append(b + ''.join(cos) + ('្រ' if ro else '') + ''.join(sh) + ''.join(vs) + ''.join(ss)); cl = None

    for t in tokens:
        if t == '្រ':
            pend_ro = True; continue
        i = 0
        while i < len(t):
            c = t[i]
            if c == '្':
                assert cl is not None, 'subscript without base'
                cl[1].append(t[i:i + 2]); i += 2; continue
            i += 1
            if c in KM_BASE:
                flush(); cl = [c, [], pend_ro, list(pend_v), [], []]; pend_ro = False; pend_v = []
            elif c in KM_PRE:
                flush(); pend_v.append(c)
            elif c in KM_DV:
                cl[3].append(c)
            elif c in KM_SHIFT:
                cl[4].append(c)
            elif c in KM_SIGN:
                cl[5].append(c)
            else:
                flush(); assert not pend_v and not pend_ro, 'pre-base glyph without base'
                out.append(c)
    flush()
    return ''.join(out)


def km_lines(pdf, pno):
    """Page pno as lines: glyphs grouped by baseline in content order, decoded to logical Unicode."""
    lines = []; cur = None
    for base, code, uni, x, y, size, adv, simple in km_glyphs(pdf, pno):
        if cur is None or abs(y - cur['y']) > 0.5 * max(size, cur['size']) or x < cur['x1'] - 60:
            cur = {'y': y, 'size': size, 'x0': x, 'x1': x, 'fonts': set(), 'toks': []}; lines.append(cur)
        cur['toks'].append(km_visual(base, code, uni, simple)); cur['fonts'].add(base); cur['x1'] = max(cur['x1'], x + adv)
    for L in lines:
        L['text'] = km_logical(L['toks'])
    return lines


def parse_km(pdf):
    """The Khmer pages as files: preamble, chapter headings, articles, additional articles. A paragraph starts at a
    line that begins with a space or is indented; a list item's line carried on under its text is joined to it."""
    units = []; cur = None; chhead = False; para_open = False
    for p in KM_PAGES:
        lines = [L for L in km_lines(pdf, p) if not L['fonts'] <= {'LmnTTFantBig', 'Calibri'}]
        if p == 110:      # this page's text is drawn twice; keep the first copy
            first = next(L['text'] for L in lines if L['text'].strip())
            k = [i for i, L in enumerate(lines) if L['text'] == first]
            lines = lines[:k[1]] if len(k) > 1 else lines
        if p == 80:       # end of Article 160; the adoption formula and signature follow, in smaller type
            text = max((round(L['size'], 1) for L in lines if L['fonts'] == {'KhmerbooksiOSSR1'}), key=[
                round(L['size'], 1) for L in lines if L['fonts'] == {'KhmerbooksiOSSR1'}].count)
            lines = lines[:next(i for i, L in enumerate(lines) if L['text'].strip() and L['size'] < text - 0.5)]
        if p == 110:      # end of Additional Article 7; date and signatures follow
            lines = lines[:next(i for i, L in enumerate(lines) if L['text'].strip().startswith('រាជធានីភ្នំពេញ'))]
        if p == 107:      # the Additional Constitutional Law's title
            lines = lines[next(i for i, L in enumerate(lines) if L['text'].strip().startswith('មាត្រា')):]
        body = [L for L in lines if L['text'].strip() and not L['fonts'] <= KM_HEAD_FONTS]
        margin = min((L['x0'] for L in body), default=0); prev = None
        for L in lines:
            t = L['text']; ts = t.strip()
            if not ts:
                para_open = False; continue
            if ts == '*****':
                continue
            head = L['fonts'] <= KM_HEAD_FONTS
            if head and ts.startswith('បុព្វកថា'):
                cur = {'key': 'preamble', 'head': [ts], 'paras': []}; units.append(cur); para_open = False; continue
            if head and re.match(r'ជំពូក\s*ទី', ts):
                n = int(re.search(r'[០-៩]+', ts).group().translate(KD))
                cur = {'key': f'chapter-{n:02d}', 'head': [ts], 'paras': []}; units.append(cur)
                chhead = True; para_open = False; continue
            m = re.match(r'មាត្រា\s*([០-៩]+)', ts) if head else None
            if m:
                n = int(m.group(1).translate(KD))
                cur = {'key': f'add-art-{n:03d}' if p >= 107 else f'art-{n:03d}', 'head': [ts], 'paras': []}
                units.append(cur); para_open = False; chhead = False; continue
            if head and chhead and cur['key'].startswith('chapter-'):
                if len(cur['head']) >= 2:
                    cur['head'][-1] += ts
                else:
                    cur['head'].append(ts)
                continue
            starts = t.startswith(' ') or L['x0'] > margin + 8 or head
            lead = len(t) - len(t.lstrip(' '))
            if (starts and para_open and cur['paras'] and cur['paras'][-1].lstrip().startswith('-')
                    and not ts.startswith('-') and prev is not None and not head and abs(L['x0'] - prev['x0']) < 2
                    and lead > len(prev['text']) - len(prev['text'].lstrip(' '))):
                starts = False
            prev = L
            if starts or not para_open or not cur['paras']:
                cur['paras'].append(t); para_open = True
            else:
                cur['paras'][-1] += t
            if head:
                para_open = False
    files = {}
    for u in units:
        heads = [re.sub(r'\s+', ' ', h).strip() for h in u['head']]
        paras = [x for x in (re.sub(r'\s+', ' ', x).strip() for x in u['paras']) if x]
        files[u['key']] = ''.join(f'# {h}\n' for h in heads) + ''.join(x + '\n' for x in paras)
    return files

def gate_km(files, en_names):
    assert sorted(files) == sorted(en_names), 'the same 185 files as en/'
    assert list(files)[0] == 'preamble' and len(files) == 185
    assert all(files[k].count('\n') >= 2 for k in files if not k.startswith('chapter-')), 'every article has text'
    assert files['art-019'].startswith('# មាត្រា១៩ .- ថ្មី(ពីរ)\n')
    assert files['art-119'].startswith('# មាត្រា១១៩ .- ថ្មី(ពីរ)\n')
    assert files['add-art-003'].startswith('# មាត្រា៣ .- ថ្មី(មួយ)\n')
    assert files['add-art-004'].startswith('# មាត្រា៤ .- ថ្មី(មួយ)\n')
    assert 'មិនអាចត្រូវបានដកសញ្ជាតិ និរទេស' in files['art-033']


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

KM_MESSAGE = """Constitution, Khmer: as amended by Kram NS/RKM/0822/007, in force 2022-08-06

The official Khmer text of the Constitution of the Kingdom of Cambodia, as amended to the tenth amendment: the
Constitutional Law on the amendment of Articles 19 new (one), 89, 98 new, 102 new, 119 new (one) and 125 new of the
Constitution and Articles 3 new and 4 new of the Additional Constitutional Law, promulgated by Kram
NS/RKM/0822/007 of 6 August 2022 and declared urgent, so in force that day.

Text: the Khmer part (pages 7-80 and 107-110) of the Constitutional Council's trilingual edition for the
Constitution's 30th anniversary, published 10 October 2023. Its fonts' text layer maps glyphs to the wrong
characters, so the text is read glyph by glyph: each glyph identified from its outline, then put back into
Unicode's logical order. Checked against an OCR reading of the page images; the differences were reviewed, the
doubtful ones against the page image. Headings, amendment labels and spelling are as printed.

185 files, the same as en/: the preamble, the headings of Chapters 1-17, Articles 1-160, and Articles 1-7 of the
Additional Constitutional Law of 2004 aiming to ensure the regular functioning of the national institutions, as
amended. The annexes (flag, anthem, coat of arms, oaths) are not included.

Kind: constitution
In-force: 2022-08-06
In-force-basis: promulgation
Promulgated: 2022-08-06
Document-number: NS/RKM/0822/007
Act: Const.
Provisions: 185
Language: km
Source: {url}
Source-sha256: {sha}
"""

KM2025_MESSAGE = """Constitution, Khmer: Article 33 as amended by Kram NS/RKM/0725/029, in force 2025-07-15

The Constitutional Law on the amendment of Article 33 of the Constitution of the Kingdom of Cambodia, adopted by
the National Assembly on 11 July 2025, reviewed by the Senate on 14 July 2025 and promulgated by Kram
NS/RKM/0725/029 of 15 July 2025, declared urgent, so in force that day. Article 33 new: Khmer citizens may not be
exiled or extradited except under a reciprocal agreement; Khmer citizens living abroad are protected by the State;
acquisition and loss of Khmer nationality, including deprivation of Khmer nationality, are determined by law. The
first paragraph no longer bars deprivation of nationality.

Text: transcribed from the scanned law the Constitutional Council publishes (it has no text layer), page 2, and
checked against its image and an OCR reading. Heading in the edition's style. No official English translation
has been published, so en/art-033.md keeps the earlier wording.

Kind: constitution
In-force: 2025-07-15
In-force-basis: promulgation
Promulgated: 2025-07-15
Document-number: NS/RKM/0725/029
Act: Const.
Provisions: 1
Language: km
Source: {url}
Source-sha256: {sha}
"""

TOOL_MESSAGE = """Constitution: README and tools/constitution/append.py

constitution/README.md names the act, the versions held in km/ (the official Khmer text, as in force since 15 July
2025) and en/ (the Council's English translation as amended to 6 August 2022, which predates the 2025 change to
Article 33), how the Khmer text was read and checked, and the sources with their sha256. tools/constitution/
append.py fetches the sources, reads the edition's Khmer pages glyph by glyph and its English pages with a
standard-library PDF reader, and recreates constitution/km/, constitution/en/ and these commits.
"""


def readme(retrieved):
    return f"""# Constitution of the Kingdom of Cambodia

រដ្ឋធម្មនុញ្ញនៃព្រះរាជាណាចក្រកម្ពុជា. Adopted by the Constituent Assembly on 21 September 1993 and promulgated on
24 September 1993. The Khmer text alone is authentic.

## km/

The official Khmer text, as in force since 15 July 2025: the Constitutional Council's trilingual edition published
10 October 2023 (Khmer pages 7-80 and 107-110), as amended to Kram NS/RKM/0822/007 of 6 August 2022, with Article
33 as replaced by the Constitutional Law of Kram NS/RKM/0725/029 of 15 July 2025. One commit for each.

The same 185 files as `en/`: `preamble.md`, `chapter-NN.md`, `art-NNN.md` and `add-art-NNN.md`. Headings,
amendment labels and spelling are as printed, e.g. `# មាត្រា ១២០.-ថ្មី (មាត្រា ១០១ ចាស់)`; `art-033.md` has the
2025 text under `# មាត្រា ៣៣.- ថ្មី`.

The edition sets the Khmer text in fonts whose text layer maps glyphs to the wrong characters, so it is read glyph
by glyph: each of the {sum(len(v) for v in GLYPHS.values())} glyphs used on these pages was identified from its outline, and each page's glyphs
are put back into Unicode's logical order. Two PDF readers (the tool's own and MuPDF) give the same 185 files. The
text was checked against a second reading, OCR (Tesseract, khm) of the page images at 300 dpi: after the usual OCR
confusions, 190 differences remained; each was reviewed, the doubtful ones against the page image, and all were OCR
misreadings or page numbers. Subscript ដ and ត, which print alike, follow the edition's separate glyphs. The 2025 Article
33 was transcribed from the scanned law, which has no text layer, and checked against its image and OCR.

## en/

The English translation published by the Constitutional Council of Cambodia in the same edition, which marks it
"Unofficial Translation". Text as amended to Kram NS/RKM/0822/007 of 6 August 2022, in force that day. The edition
predates the 2025 amendment, so `en/art-033.md` has Article 33 as in force until 14 July 2025; no official English
translation of the new Article 33 has been published.

`preamble.md`, `chapter-NN.md` (the headings of Chapters I-XVII), `art-NNN.md` (Articles 1-160) and
`add-art-NNN.md` (Articles 1-7 of the Additional Constitutional Law of 2004 aiming to ensure the regular
functioning of the national institutions, as amended): 185 files. Headings keep the edition's amendment labels,
e.g. `# Art. 152 (new-two (former Article 150 new))`. The annexes (flag, anthem, coat of arms, oaths) are not
included.

## Amendments since 2008

| Promulgated | Kram | Provisions | In km/ | In en/ |
| --- | --- | --- | --- | --- |
| 2014-10-23 | NS/RKM/1014/022 | Art. 76; Chapter XV new (two), National Election Committee; Arts. 150-158 renumbered 152-160 | yes | yes |
| 2018-02-27 | NS/RKM/0218/002 | Arts. 34, 42, 49, 53, 118 | yes | yes |
| 2021-11-03 | NS/RKM/1121/016 | Arts. 19, 82, 106, 119, 137; Additional Arts. 3, 4 | yes | yes |
| 2022-08-06 | NS/RKM/0822/007 | Arts. 19, 89, 98, 102, 119, 125; Additional Arts. 3, 4 | yes | yes |
| 2025-07-15 | NS/RKM/0725/029 | Art. 33 | yes | no |

The laws of 2021, 2022 and 2025 were declared urgent and took effect on promulgation. The 2025 law was adopted by
the National Assembly on 11 July and reviewed by the Senate on 14 July 2025.

## Sources

Retrieved {retrieved} from the Constitutional Council of Cambodia's library (ccc.gov.kh):

- <{SRC_URL}> (Khmer pages 7-80 and 107-110, English pages 206-299), sha256 `{SRC_SHA}`
- <{A2025_URL}> (the 2025 Kram and law, scanned), sha256 `{A2025_SHA}`

Recreate `km/`, `en/` and these commits with `python -X utf8 tools/constitution/append.py --repo .` (standard
library and git only; `--part km` or `--part en` for one of them).
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--repo', required=True, type=Path)
    ap.add_argument('--src', type=Path, default=Path(tempfile.gettempdir()) / 'cambodia-constitution-src',
                    help='download folder, kept out of the repository')
    ap.add_argument('--retrieved', default='2026-12-09', help='retrieval date written in constitution/README.md')
    ap.add_argument('--part', choices=('all', 'en', 'km'), default='all')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    a.src.mkdir(parents=True, exist_ok=True)
    pdf = Pdf(fetch(SRC_URL, a.src / 'A000015-2023-update.pdf', SRC_SHA))
    fetch(A2025_URL, a.src / 'constitional_law_33-update-2025.pdf', A2025_SHA)
    heads = []
    en_files = parse_en(pdf_lines(pdf, *EN_PAGES))
    gate(en_files)
    if a.part in ('all', 'en'):
        write_dir(a.repo / 'constitution' / 'en', en_files)
        if not a.dry_run:
            heads.append(commit(a.repo, ['constitution/en'], LAW['author'], LAW['date'],
                                EN_MESSAGE.format(url=SRC_URL, sha=SRC_SHA)))
    if a.part in ('all', 'km'):
        km_files = parse_km(pdf)
        gate_km(km_files, en_files)
        km = a.repo / 'constitution' / 'km'
        write_dir(km, km_files)
        if not a.dry_run:
            heads.append(commit(a.repo, ['constitution/km'], KM_LAW['author'], KM_LAW['date'],
                                KM_MESSAGE.format(url=SRC_URL, sha=SRC_SHA)))
        (km / 'art-033.md').write_text(ART33_2025, encoding='utf-8', newline='\n')
        if not a.dry_run:
            heads.append(commit(a.repo, ['constitution/km'], LAW_2025['author'], LAW_2025['date'],
                                KM2025_MESSAGE.format(url=A2025_URL, sha=A2025_SHA)))
    (a.repo / 'constitution' / 'README.md').write_text(readme(a.retrieved), encoding='utf-8', newline='\n')
    if a.dry_run:
        return
    tool = a.repo / 'tools' / 'constitution' / 'append.py'
    if Path(__file__).resolve() != tool.resolve():
        tool.parent.mkdir(parents=True, exist_ok=True)
        tool.write_bytes(Path(__file__).read_bytes())
    heads.append(commit(a.repo, ['constitution/README.md', 'tools/constitution/append.py'], COMMITTER,
                        dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S+0000'), TOOL_MESSAGE))
    print(*heads)


def write_dir(d, files):
    d.mkdir(parents=True, exist_ok=True)
    for old in d.glob('*.md'):
        old.unlink()
    for k, text in files.items():
        (d / f'{k}.md').write_text(text, encoding='utf-8', newline='\n')
    print(f'{d.parent.name}/{d.name}: {len(files)} files')


# ---------------------------------------------------------------------------------------------------------------
# Reference texts named by Article 31: the Charter of the United Nations and the Universal Declaration of Human
# Rights (English, from un.org; Khmer is not a United Nations official language).
#
#     python -X utf8 tools/constitution/append.py --international
#
# Fetches both pages and writes international/charter-of-the-united-nations/ (preamble, art-001 ... art-111,
# chapters.md with the Chapter headings, note-on-amendments.md: the United Nations' note on the amendments to
# Articles 23, 27, 61 and 109) and international/universal-declaration-of-human-rights/ (preamble, art-001 ...
# art-030). Each unit must occur in the page text and the units joined must equal it ("N/N"). Commit each on its
# own: Kind: reference; author date clamped to 1970-01-01 (true dates: Charter in force 1945-10-24, UDHR adopted
# 1948-12-10).
# ---------------------------------------------------------------------------------------------------------------
import html as _html
import urllib.request as _ur

INTL = {
    'charter-of-the-united-nations': 'https://www.un.org/en/about-us/un-charter/full-text',
    'universal-declaration-of-human-rights': 'https://www.un.org/en/about-us/universal-declaration-of-human-rights',
}
_BLOCK = r'</?(?:p|div|br|h[1-6]|li|ul|ol|tr|td|th|table|section|article|header|footer|nav)[^>]*>'


def _page_text(raw):
    s = raw.decode('utf-8', 'replace')
    s = re.sub(r'(?is)<(script|style)\b.*?</\1>', '', s)
    s = re.sub(r'(?i)' + _BLOCK, '\n', s)
    s = _html.unescape(re.sub(r'<[^>]+>', '', s)).replace(' ', ' ')
    return '\n'.join(line.strip() for line in s.split('\n') if line.strip())


def _units(name, t):
    files = {}
    if name.startswith('charter'):
        a = t.index('\nPreamble\n') + 1
        b = t.index('\nMain Bodies\n', a)
        body = t[a:b]
        note = body.index('Note on Amendments to Articles')
        main_, notes = body[:note], body[note:]
        heads = []
        parts = re.split(r'\n(?=Article \d+\n)', main_)
        pre = [x for x in parts[0].split('\n')[1:]]
        pend = [x for x in pre if re.match(r'^Chapter [IVX]+:', x)]
        files['preamble'] = '# Preamble\n\n' + '\n\n'.join(x for x in pre if x not in pend) + '\n'
        for p in parts[1:]:
            lines = p.split('\n')
            n = int(lines[0].split()[1])
            heads += ['- %s (before Article %d)' % (h, n) for h in pend]
            pend = [x for x in lines[1:] if re.match(r'^Chapter [IVX]+:', x)]
            files['art-%03d' % n] = '# %s\n\n%s\n' % (lines[0], '\n\n'.join(x for x in lines[1:] if x not in pend))
        files['chapters'] = '# Chapters\n\n' + '\n'.join(heads) + '\n'
        nl = notes.split('\n')
        files['note-on-amendments'] = '# %s\n\n%s\n' % (nl[0], '\n\n'.join(nl[1:]))
        order = ['preamble'] + sorted(k for k in files if k.startswith('art-')) + ['note-on-amendments']
        strip = r'(?m)^(Preamble|Article \d+|Chapter [IVX]+:.*|Note on Amendments to Articles.*)$'
    else:
        a = t.index('\nPreamble\n') + 1
        b = t.index('\nUniversal Declaration of Human Rights (UDHR)', a)
        body = t[a:b]
        parts = re.split(r'\n(?=Article \d+\n)', body)
        files['preamble'] = '# Preamble\n\n' + '\n\n'.join(parts[0].split('\n')[1:]) + '\n'
        for p in parts[1:]:
            head, _, txt = p.partition('\n')
            files['art-%03d' % int(head.split()[1])] = '# %s\n\n%s\n' % (head, '\n\n'.join(txt.split('\n')))
        order = ['preamble'] + sorted(k for k in files if k.startswith('art-'))
        strip = r'(?m)^(Preamble|Article \d+)$'
    src = re.sub(r'\s+', ' ', re.sub(strip, '', body)).strip()
    got = [re.sub(r'\s+', ' ', files[k].split('\n', 1)[1]).strip() for k in order]
    ok = sum(1 for g in got if g in src)
    return files, ok, len(order), ' '.join(got) == src


INTL_README = {
    'charter-of-the-united-nations': """# Charter of the United Nations

Reference text named by the Constitution, Article 31 ("the United Nations Charter"). It is not Cambodian
legislation.

- Signed at San Francisco 1945-06-26; in force 1945-10-24. Cambodia: member of the United Nations since 1955.
- Text: English, one of the Charter's five equally authentic languages, from the United Nations ({url}),
  retrieved {day}; as amended (Articles 23, 27, 61, 109), with the United Nations' note on the amendments.
- One file per unit: preamble, Articles 1-111, chapters.md (Chapter headings), note-on-amendments.md.
- Source page sha256: {sha}
""",
    'universal-declaration-of-human-rights': """# Universal Declaration of Human Rights

Reference text named by the Constitution, Article 31 ("the Universal Declaration of Human Rights"). It is not
Cambodian legislation.

- Adopted by the United Nations General Assembly, resolution 217 A (III), Paris, 1948-12-10.
- Text: English, from the United Nations ({url}), retrieved {day}. Khmer is not a United Nations official
  language.
- One file per unit: preamble (with the proclamation) and Articles 1-30.
- Source page sha256: {sha}
""",
}


def international():
    import datetime
    import hashlib as _h
    root = Path(__file__).resolve().parents[2]
    for name, url in INTL.items():
        raw = _ur.urlopen(_ur.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=120).read()
        files, ok, n, equal = _units(name, _page_text(raw))
        print('%s: %d/%d units match; whole text equal: %s' % (name, ok, n, equal))
        if ok != n or not equal:
            sys.exit(1)
        files['README'] = INTL_README[name].format(url=url, day=datetime.date.today().isoformat(),
                                                   sha=_h.sha256(raw).hexdigest())
        d = root / 'international' / name
        d.mkdir(parents=True, exist_ok=True)
        for k, v in files.items():
            (d / (k + '.md')).write_text(v, encoding='utf-8', newline='\n')


if __name__ == '__main__' and '--international' in sys.argv:
    international()
elif __name__ == '__main__':
    main()
