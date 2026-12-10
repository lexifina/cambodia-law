# Constitution of the Kingdom of Cambodia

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
by glyph: each of the 342 glyphs used on these pages was identified from its outline, and each page's glyphs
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

Retrieved 2026-12-09 from the Constitutional Council of Cambodia's library (ccc.gov.kh):

- <https://ccc.gov.kh/datapublic/subdata/doclibrary/A000015-2023-update.pdf> (Khmer pages 7-80 and 107-110, English pages 206-299), sha256 `8c3bd0e04d5bf1a89bdba8a1158776aef68d59fc3424708defc59263b38212e9`
- <https://ccc.gov.kh/datapublic/subdata/doclibrary/constitional_law_33-update-2025.pdf> (the 2025 Kram and law, scanned), sha256 `012c8bb0dbaad0a662e4ac6cf41fb864d406a450bd8a16dfba6e3fc1a8c5a48a`

Recreate `km/`, `en/` and these commits with `python -X utf8 tools/constitution/append.py --repo .` (standard
library and git only; `--part km` or `--part en` for one of them).
