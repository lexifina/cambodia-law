# How this repository was made (Cambodia)

## Laws, codes, royal decrees, sub-decrees, prakas and decisions (from 2026-11-26)

**Source.** Open Development Cambodia's law records (CKAN, `https://data.opendevelopmentcambodia.net/api/3/action/package_search?fq=type:laws_record`):
4,336 records, of which the runner keeps those whose spatial range is Cambodia (`kh`), whose kind is a law, code,
amendment, constitutional law, royal decree, sub-decree, prakas or decision, and whose status is not draft, under
negotiation or cancelled (2,686 records, 2,909 Khmer or English PDFs). Circulars, instructions, notifications,
letters, policies, strategies and plans are left out.

The official hosts were tried first and refuse this machine: ocm.gov.kh, senate.gov.kh, moj.gov.kh and ccc.gov.kh
answer every request, robots.txt included, with a WAF "Request Rejected" page; national-assembly.org.kh and
cambodiaconstitution.gov.kh do not resolve; cdc.gov.kh answered 520. pressocm.gov.kh (the Council of Ministers'
press unit) is open, but its decree posts are mostly page images; it is not used.

**Text.** Each PDF's own text layer, read with PyMuPDF, without OCR and without correction. A Khmer text is taken
only when it is real Khmer Unicode (more Khmer than Latin letters, and common legal words such as មាត្រា and ច្បាប់
found as Unicode). Khmer PDFs set in legacy fonts (Limon, ABC: the text layer is Latin letters standing for Khmer
glyphs, e.g. `rdæb,evNI` for រដ្ឋប្បវេណី) and scans without a text layer are held: they are not converted and not
OCRed. Page numbers are dropped; line breaks are the PDF's. Articles are split at `Article N` / `មាត្រា N` or at a
line holding only `N.` (the Civil Code's layout), taking only numbers in sequence; a text with fewer than two
articles found is filed whole as `text.md`.

**Khmer in Limon fonts (from 2026-11-26).** `kh_limon.py` streams every other Khmer PDF; one whose first 256 KB
holds images and no font is dropped there as a scan. In the rest, each text span is classed by its font name: runs in
Limon-family fonts (LimonS1, LimonR1, LmnTT, ...) are converted to Khmer Unicode with the Limon table and cluster
reordering of KhmerConverter (Khmer Software Initiative, khmeros.info; github.com/olivierberten/KhmerConverter at
ef262e9, GPL; `fontdata.xml` and `unicodeReorder.py`, ported to Python 3 unchanged in logic); other spans are kept as
they are. A PDF is converted only with at least 1,000 Limon-font characters and other legacy fonts (ABC and others)
under 1% of that; the rest are held. This is a fixed character mapping, not OCR. It was checked against independent
Unicode copies on Wikisource: the Constitution (156 articles, 37,900 characters) matches 99.64% of characters and
the Civil Code articles Wikisource holds (1-6, about 5,000 characters) 99.09%, counting subscript ta (្ត) and
subscript da (្ដ) as one (Limon has one glyph for both; the conversion writes ្ត) and leaving out two articles per
text where the split caught a foreword or table of contents. Without those two adjustments the raw figures are
92.6% and 26.7%. Each converted text is its own commit, after the English one on the same day, with the trailers
`Text-source: legacy-font conversion` and `Conversion:`.

**Dates.** One commit per instrument, at 12:00 Asia/Phnom_Penh on ODC's recorded effective date
(`In-force-basis: effective-date`), or on the promulgation or signature date when no later effective date is
recorded (`In-force-basis: promulgation`). Records without a valid date are held. ODC's editions of the
Constitution itself are held: their recorded date is the 1993 promulgation, not the edition's.

**Runner** (`scripts/cambodia-law/runner/` in Lexifina's workspace): `kh_meta.py` reads the CKAN metadata;
`kh_fetch.py` downloads each PDF (one request in flight, about a second apart, rising to five only while there are
no errors; 429/503 pause it; a 403 stops it), keeps its text verdict and text, and deletes the PDF; `kh_build.py`
appends the commits to `main` with `git fast-import` and pushes fast-forward only, checking each push with
`git ls-remote`. The first commit of this build is a pure rename of `constitution/*.md` to `constitution/en/`.

**Held** (counts at the last build are in the runner's state): Khmer PDFs in legacy fonts; scans; records with no
Khmer or English PDF on ODC's hosts; records without a date. **Case law**: the domestic courts publish none
openly, and the Constitutional Council's site (ccc.gov.kh) refuses this machine; the ECCC's decisions are in
`lexifina/cambodia-law-caselaw` (see below).

## FAOLEX secondary copies (from 2026-11-27)

**Source.** FAOLEX record pages for Cambodia (`-khm-` in FAOLEX's public sitemaps: 385 records; policies,
strategies and plans left out by name, 248 read), each record's JSON (`prerendered-document`) and its full-text PDFs
on `faolex.fao.org/docs/pdf/`, one request at a time about a second apart (`kh_faolex.py`). A record is used only
when it is a law, code, royal decree, sub-decree, prakas, decision or agreement, has a full `date_of_text`, has an
English PDF with a text layer (no OCR of our own; a scan's own layer is marked `Text-source: publisher OCR`), and is
not already in the repository from Open Development Cambodia (same year within one, title words overlapping 60% or
more). It is filed like the ODC instruments, under `en/`, plus `agreements/<year>/` for agreements, dated at noon on
FAOLEX's date of the text (`In-force-basis: date-of-text`; FAOLEX records no separate entry into force for them),
with `Source-status: secondary copy (FAOLEX, ...)`.

**WIPO Lex.** The 34 records on WIPO Lex's Cambodia profile (`kh_wipo.py`): each record's dates and English PDF.
Used on the same terms as FAOLEX (text layer only, not already in the repository, not a consolidated "amended up
to" text), dated on WIPO Lex's entry-into-force date (`In-force-basis: entry-into-force`) or else its
promulgation or adoption date, with `Source-status: secondary copy (WIPO Lex, ...)`.

**Unreadable layers.** A FAOLEX or WIPO Lex text is held when its layer is mostly unreadable (more than 1.5% stray
symbols, or more than 10% one-letter words: poor OCR, or Khmer set in a legacy font showing as Latin letters beside
the English). Fourteen FAOLEX texts pushed before this check were taken out again by `Kind: correction` commits.

**Case law.** Decisions, orders and judgments of the Extraordinary Chambers in the Courts of Cambodia are in the
separate repository `lexifina/cambodia-law-caselaw` (private), built from the ECCC's public judicial archive.

## Constitution, treaties and Wikidata (first build, 2026-10-30)

This file is written by the build on 2026-10-30, the day the source data was retrieved.

### Sources

| Source | Address | Retrieved | Licence |
| --- | --- | --- | --- |
| United Nations Treaty Collection (multilateral treaties deposited with the Secretary-General) | <https://treaties.un.org/> | 2026-10-30 | Facts only (treaty names, kinds of action, dates). |
| Wikidata | <https://www.wikidata.org/> | 2026-10-30 | CC0 1.0 |
| Senate Secretariat General compilation, hosted by the Ministry of Foreign Affairs (mfaic.gov.kh) | <https://www.mfaic.gov.kh/files/uploads/2Z87AYOO63VI/Constitution%20of%20the%20Kingdom%20of%20Cambodia.pdf> | 2026-10-30 | Not protected by copyright: Law on Copyright and Related Rights (2003), Article 10(a) and (d) exclude the Constitution and translations of it. |

Every word of law in this repository comes from these sources. Lexifina reads them and records each act's dated versions, and the laws that made each change, in one corpus file. This repository is built from that file.

### What is in it

| Act | Title | Versions | Span |
| --- | --- | ---: | --- |
| `constitution` | Constitution of the Kingdom of Cambodia (as amended to February 2008), English translation | 1 | 2008-02-19 to 2008-02-19 |
| `treaties` | Treaty actions of Cambodia (UN Treaty Collection): signature, ratification, accession | 50 | 1950-05-17 to 2026-02-06 |
| `legal-system` | Legal system of Cambodia: open facts from Wikidata | 1 | 2026-10-28 to 2026-10-28 |

The build made 52 commits:

| Commits | Kind |
| ---: | --- |
| 3 | first version of an act |
| 49 | one law on its in-force day |
| 0 | changes no amendment note explains, credited to the publisher |

Other counts:
- 0 commits on the branch `future`: laws not yet in force on 2026-10-30.
- 6 commits dated 1 January 1970: in force before 1970, with the real day in their `In-force` trailer.
- 50 laws in the record.
- 101 tags.

### Dates

Each commit is dated at noon (Asia/Phnom_Penh) on the day the change took effect. The other dates, enacted and published, are trailers.

When a law gives no date of its own, the default rule applies: No single commencement rule is applied: each version is dated by the event date its source records (treaty action date, last-modified day of a Wikidata item, or the compilation date of the Senate edition). https://treaties.un.org/

### How the history is built

`tools/build.py` turns the corpus into this history in one pass: one commit per law, on the day it took effect. The same corpus always gives the same commit hashes. `tools/check_repo.py` reads every version back from git and compares it with the corpus. `tools/on.py` shows the law as it stood on any date. The corpus format is described in `tools/SCHEMA.md`.

- Corpus: sha256 `20a3b95a0201812080d862f30a387c23e0efaf4225a4ad948c2175bf049fed41` (149266 bytes).
- Builder blob hashes (`git hash-object`): `build.py` `a4faa25af85facb64b956b372f6b528aafdd7ec1`, `check.py` `3e59cb6f05eccb94a9ec14431a7f6781221e83ef`, `on.py` `644a6c0857fbcc72562032b58d57aa113fee0641`.
- Python 3.12.10; git version 2.46.0.windows.1.

### Checks

Not yet run for this build.

No second build of this corpus has been compared yet.

### Decisions made by hand

- Treaty actions are dated by the action date shown in the UN Treaty Collection; each date is one version credited to a law key untc-<date>.
- Signature, ratification, accession (a), succession (d), acceptance (A), approval (AA) and formal confirmation (c) are copied as the Treaty Collection records them, under the participant name it uses.
- The legal-system act is a single snapshot of Wikidata facts dated by the item own last-modified day, as the oldest version available.
- Constitution: the English text of the Senate Secretariat General compilation, as archived on 2021-11-02, is one oldest-version-available snapshot dated 2008-02-19; the source gives no per-article amendment history.
- Paragraphs: the PDF's hard line wraps were joined into one paragraph per line (a line of 90 or more characters continues on the next line); hyphenated line ends were joined without a space.
- The Khmer original is authentic and is not in this repository; the English text is the Senate's own non-official translation.

### What AI did and did not do

The scripts that read the sources and build this repository were written by Claude Code running Claude Opus 5.5 (`claude-opus-5-5`) under Lexifina's direction.

No model wrote, translated or corrected legal text. No model runs at build time. Every word of law in this repository comes from the official sources above.

## Laws read by OCR (from 2026-12-08)

The laws (kinds law, code, amendments) that Open Development Cambodia lists but the steps above left out are added by
`scripts/khfleet/kh_fleet.py` (Lexifina tooling). The Khmer PDF's text layer is used when it is real Khmer Unicode;
otherwise each page is rendered at 300 dpi and read by Tesseract 5.4 with the tessdata_best `khm` model (English
translations: text layer, else `eng`), not corrected. Commits carry `Text: ocr` and `Text-source: OCR (...)` and the
PDF's `Source-sha256`. Folders, dates and articles follow the rules above; a text whose articles cannot be found in
sequence is filed whole as `text.md`.

The commit messages are written by `build.py` from the source data.

Model use at data-build time:
- none
