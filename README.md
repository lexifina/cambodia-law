# Cambodia: law history in git

[ភាសាខ្មែរ](README.km.md)

<picture>
<source media="(prefers-color-scheme: dark)" srcset="data/effort-dark.svg">
<img alt="Cambodian law in this repository: what it holds, changes by the year they took effect, completeness against the official sources, and the correctness of what is held" src="data/effort-light.svg" width="880">
</picture>

The law of Cambodia as a git history: one file per provision, one commit per version on the day it took effect, and the act that made each change, where the source names one, as the commit's author. `git blame` names the source of every line; `git log` lists every change to a provision; picking a date gives the text in force that day.

Part of [lexifina/global-law](https://github.com/lexifina/global-law), one git history for every country's law: this is Cambodia's national law, which global-law reads at `cambodia/national/acts/`.

**What is in it now:** the Constitution (English, as amended to February 2008); the main codes (Civil, Criminal, Civil Procedure, Criminal Procedure), the Labour Law and other laws, royal decrees, sub-decrees, prakas and decisions, each as published, in Khmer where the published PDF carries real Khmer text and in English translation, being added from Open Development Cambodia's law records, with English texts from FAOLEX (FAO) and WIPO Lex where ODC has none; UN treaty actions 1950-2026; and Wikidata facts. The layout is in [STRUCTURE.md](STRUCTURE.md); what is held back is in [REPRODUCE.md](REPRODUCE.md). Each folder's `README.md` lists its files; [`data/commits.csv`](data/commits.csv) lists every commit of the build.

Each part is a folder: `laws/<year>/<number>-<slug>/`, `royal-decrees/`, `sub-decrees/`, `prakas/` and `decisions/` hold one instrument per folder, with the Khmer text in `km/` and the English in `en/`, one file per article (`laws/2007/ns-rk-1207-030-civil-code/en/art-001.md`); `constitution/en/` has one file per article (`constitution/en/art-036.md` is Article 36, on work and trade unions), with the preamble, the chapter headings and the additional provisions (`add-art-001.md` to `add-art-007.md`); `treaties/` has one file per treaty, named by its UN number (`treaty-iv-15.md` is the Convention on the Rights of Persons with Disabilities); `legal-system/` holds the Wikidata facts.

The Constitution is in English: the Senate Secretariat General's own translation, which its foreword says has no official character. Only the Khmer text is authentic; English translations of other instruments are not official either.

## Questions as git commands

| Question | Command |
| --- | --- |
| Every change to Article 36 of the Constitution | `git log -p --word-diff -- constitution/en/art-036.md` |
| Which source wrote each line of Article 36? | `git blame constitution/en/art-036.md` |
| Every version of the Constitution, with the day each took effect | `git log --format="%h %(trailers:key=In-force,valueonly,separator=) %an" -- constitution ':!constitution/README.md'` |
| Article 36 as in force on 1 January 2015 | `python tools/on.py 2015-01-01 constitution en/art-036` |

**Outside git**, we also host this record publicly, for free:

- **[Ask Claude about Cambodian law](https://global-law.lexifina.com/v1/try_claude?country=cambodia)**: opens Claude with a first question ready.
- **[Ask ChatGPT](https://global-law.lexifina.com/v1/try_chatgpt?country=cambodia)**: the same question in ChatGPT.
- **[Search Cambodian law on our site](https://lexifina.com/law?country=cambodia&q=trade+unions)**: a search for "trade unions", with each provision's text and its versions, no account needed.
- **[Developer REST API](https://global-law.lexifina.com/v1/search_law?query=trade+unions&jurisdiction=cambodia)**: the same search as JSON, with no key. See the [documentation here](https://lexifina.com/api/global-law).

Both assistants read the record through the free Global law connector (MCP, `https://global-law.lexifina.com/mcp`); the first time, the chat gives you the link that adds it. Ask in English.

**Host it yourself easily.** All it takes is git and Python, and the tools run on your machine:

```sh
git clone --depth 1 https://github.com/lexifina/global-law && cd global-law
python3 tools/countries.py add cambodia/national/acts
python3 tools/law.py show 2026-01-01 cambodia/national/acts/constitution/en/art-036.md
```

Opened in Claude Code, Cursor, VS Code or Codex, the clone also starts a local MCP server with the same tools ([MCP.md](https://github.com/lexifina/global-law/blob/main/MCP.md)).

## Dates

Each commit is dated at noon, Asia/Phnom_Penh, on the day the version took effect, and carries it in its `In-force:` trailer:

- the Constitution has one version, dated 19 February 2008: the Senate's foreword says the last amendment was promulgated in February 2008, and the publisher's file name carries that date;
- treaty actions have one version per day the UN Treaty Collection records an action; the Wikidata facts are one snapshot, dated by the item's last change (28 October 2026);
- git cannot store dates before 1970, so the 6 earlier commits (1950 to 1969) are dated from 1970-01-01, one second apart, with the real day in `In-force:`. Ask for a date with `tools/on.py`, not `git log --before`.

Each day's treaty actions are credited to that day's batch (`UN Treaty Collection: actions of 2012-12-20`). The Constitution, the Wikidata snapshot and the first treaty version are credited to the publisher as the oldest version available, not to a law.

## How it is checked

- `tools/check_repo.py` reads every version back from git on the day it took effect and on the day before, and compares it with the corpus the history was built from (its hash is in `data/corpus.sha256`).
- It also checks that every commit's trailers parse, that there are no merge commits, that commit dates never go backwards along `main` and that nothing is dated in the future.
- `tools/build.py` writes the history from the corpus in one pass; the same corpus gives the same commit hashes. [`REPRODUCE.md`](REPRODUCE.md) records that the checks have not yet been run for this build and that no second build has been compared.
- The Constitution's wording is the source's: only the PDF's line wraps were joined, and the text was split into one file per article.
- [vulnerabilities/](vulnerabilities/): possible drafting mistakes in this law, found by global-law's detectors and checked by hand. Not run yet.

## What it does not show

- **Khmer text that is scanned or set in non-Limon legacy fonts.** Khmer PDFs in Limon fonts are converted to Unicode with a fixed character table (`Text-source: legacy-font conversion`); for laws, scans and other legacy fonts are read by OCR (Tesseract, Khmer model, uncorrected, `Text-source: OCR`); for other instruments they are held, so those appear only in English, or not at all. Circulars, instructions, notifications, letters, policies and plans are left out.
- **Amendments after February 2008**, among them those of 2014, 2018 and 2022, and any history of the Constitution before that edition.
- **Consolidated texts.** Each instrument is filed as published; amending laws are their own folders, not merged into the law they amend.
- **Treaty texts, and treaties not deposited with the UN Secretary-General.** Only the names, kinds of action and dates are copied.
- **Case law.** The decisions of the Extraordinary Chambers in the Courts of Cambodia are in a separate repository, `lexifina/cambodia-law-caselaw`; the domestic courts publish none openly.

## Sources

| Source | Kind | Past versions | Notes |
| --- | --- | --- | --- |
| Senate Secretariat General, hosted by the [Ministry of Foreign Affairs and International Cooperation](https://www.mfaic.gov.kh) | The Constitution, English translation (March 2008) | no, one edition | Read from the Internet Archive capture of 2 November 2021 |
| [United Nations Treaty Collection](https://treaties.un.org) | Treaty actions (multilateral treaties deposited with the Secretary-General) | yes, each action with its day | Facts only: treaty names, kinds of action, dates |
| [Open Development Cambodia](https://data.opendevelopmentcambodia.net/laws_record) | Laws, codes, royal decrees, sub-decrees, prakas, decisions: Khmer and English PDFs | no, each instrument as published | Records CC BY-SA 4.0 or unspecified; the texts themselves are excluded from copyright (Law on Copyright, 2003, Art. 10) |
| [FAOLEX](https://www.fao.org/faolex/) (FAO) | Laws, sub-decrees, prakas and agreements on land, forests, fisheries, water, environment and food: English PDFs | no, each instrument as published | Secondary copy, used only where ODC has no text; FAO terms: non-commercial reuse with credit |
| [WIPO Lex](https://www.wipo.int/wipolex/en/members/profile/KH) | Intellectual-property, trade and cultural-heritage laws, sub-decrees and prakas: English PDFs | no, each instrument as published | Secondary copy, used only where ODC has no text |
| [Wikidata](https://www.wikidata.org/wiki/Q424) | Facts on the state, its courts and legal texts | no, one snapshot | CC0 1.0 |

## Licence

See [`LICENSE`](LICENSE). Laws, royal decrees, sub-decrees, other regulations and translations of them are not protected by copyright in Cambodia (Law on Copyright and Related Rights, 2003, Article 10(a) and (d)); the treaty entries are facts, and Wikidata is CC0 1.0. The history, commit messages, tables and tools are CC0 1.0.

No AI model wrote, translated or corrected legal text; the scripts were written by an AI model (see [`REPRODUCE.md`](REPRODUCE.md)).

## Visualisations

- [visualisations/](visualisations/): charts drawn from this repository. Not drawn yet.

## More

From [lexifina/global-law](https://github.com/lexifina/global-law):

- [FEATURES.md](https://github.com/lexifina/global-law/blob/main/FEATURES.md): every feature, and what every corpus must support (`git blame`, `law.py`, the MCP tools)
- [FAQ.md](https://github.com/lexifina/global-law/blob/main/FAQ.md): questions and answers · [CONTRIBUTING.md](https://github.com/lexifina/global-law/blob/main/CONTRIBUTING.md): proposing changes · [MCP.md](https://github.com/lexifina/global-law/blob/main/MCP.md): the MCP server · [REPRODUCE.md](https://github.com/lexifina/global-law/blob/main/REPRODUCE.md): how it was built · [CHANGELOG.md](https://github.com/lexifina/global-law/blob/main/CHANGELOG.md)
- [FRESHNESS.md](https://github.com/lexifina/global-law/blob/main/FRESHNESS.md): how current each corpus is · [Monitoring](https://github.com/lexifina/global-law/tree/main/monitoring): whether updates are running · [WATCHING.md](https://github.com/lexifina/global-law/blob/main/WATCHING.md): how each official source is watched for changes
- [performance/](https://github.com/lexifina/global-law/tree/main/performance): how fast the tools are, measured
- [visualisations/](https://github.com/lexifina/global-law/tree/main/visualisations): charts and bridges across the world's law
- [Vulnerabilities](https://github.com/lexifina/global-law/tree/main/vulnerabilities): mistakes in legislation as published
