# Constitution of the Kingdom of Cambodia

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

Retrieved 2026-12-09 from the Constitutional Council of Cambodia's library (ccc.gov.kh):

- <https://ccc.gov.kh/datapublic/subdata/doclibrary/A000015-2023-update.pdf> (English pages 206-299), sha256 `8c3bd0e04d5bf1a89bdba8a1158776aef68d59fc3424708defc59263b38212e9`
- <https://ccc.gov.kh/datapublic/subdata/doclibrary/constitional_law_33-update-2025.pdf> (the 2025 Kram, scanned), sha256 `012c8bb0dbaad0a662e4ac6cf41fb864d406a450bd8a16dfba6e3fc1a8c5a48a`

Recreate `en/` and these commits with `python -X utf8 tools/constitution/append.py --repo .` (standard library and
git only).
