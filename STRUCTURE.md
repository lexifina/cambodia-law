# Structure

Folder names are romanised English type names (the repository's first language was English, and the searchers of
the English translations outnumber those of the Khmer text online); each folder's README gives the Khmer title.

| Folder | What it holds |
| --- | --- |
| `constitution/` | The Constitution of the Kingdom of Cambodia: `en/` is the Senate's English edition as amended to February 2008 |
| `constitution-texts/<year>/<number>-<slug>/` | Other constitutional texts: constitutional laws amending the Constitution, editions of it, and earlier constitutions, by the year they were promulgated |
| `laws/<year>/<number>-<slug>/` | Laws (ច្បាប់, chbab) and codes (ក្រម, krom), by the year they were promulgated, e.g. `laws/2007/ns-rk-1207-030-civil-code/` |
| `royal-decrees/<year>/<number>-<slug>/` | Royal decrees (ព្រះរាជក្រឹត្យ, preah reach kret) |
| `sub-decrees/<year>/<number>-<slug>/` | Sub-decrees (អនុក្រឹត្យ, anukret) |
| `prakas/<year>/<number>-<slug>/` | Prakas (ប្រកាស, ministerial and inter-ministerial regulations) |
| `decisions/<year>/<number>-<slug>/` | Decisions (សេចក្តីសម្រេច, sech kdei samrach) of the Royal Government and ministries |
| `agreements/<year>/<slug>/` | International and regional agreements Cambodia signed, as FAOLEX holds them (English) |
| `treaties/` | Cambodia's actions on multilateral treaties deposited with the UN Secretary-General (facts only) |
| `legal-system/` | Wikidata facts on the state, its courts and its legal texts |

`<number>` is the instrument's own number as published (e.g. `NS/RKM/1109/022` becomes `ns-rkm-1109-022`), left
out when it has none; `<slug>` is from the English title. No folder holds more than 1,000 entries.

Each instrument folder holds:

- `km/`: the Khmer text, the only authentic one, one file per article (`km/art-001.md` is Article 1, មាត្រា ១),
  with `km/preamble.md` for the text before Article 1, or `km/text.md` when the instrument has no numbered articles;
- `en/`: an English translation, laid out the same way. English translations are not official;
- `README.md`: the kind, number, promulgation and in-force dates, and the source of each text.

The Khmer text is taken from the publisher's PDF text layer. Where that PDF is set in a Limon-family legacy font
(its text layer is Latin letters standing for Khmer glyphs), each run of Limon-font text is converted to Khmer
Unicode with a fixed character table, in its own commit with the trailer `Text-source: legacy-font conversion`
(see REPRODUCE.md). Laws (`laws/`) whose Khmer PDF is a scan or in another legacy font (ABC and others) are read by OCR (Tesseract 5.4,
Khmer model, from 2026-12-08), uncorrected, with the trailer `Text-source: OCR (...)`; other kinds of instrument in
those PDFs are held and appear only through their English translation when there is one.

## Dates

Each instrument is one commit, dated 12:00 Asia/Phnom_Penh on the day it took effect, which its `In-force:` trailer
repeats. `In-force-basis:` says where that day comes from:

- `effective-date`: the effective date Open Development Cambodia records for the instrument;
- `promulgation`: the day it was promulgated or signed, when no later effective date is recorded (most Cambodian
  instruments state that they take effect from the day they are signed).
- `date-of-text`: FAOLEX's date of the text (its signature or promulgation), for the English texts taken from
  FAOLEX (`Source-status: secondary copy`), which record no separate entry into force.

`Promulgated:` and `Document-number:` trailers give the rest. Instruments in force before 1970 are dated 1 January
1970 (git cannot store earlier dates), with the real day in the trailer. No date in this repository is the day we
downloaded anything.
