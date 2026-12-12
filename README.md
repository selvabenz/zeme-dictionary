# Zeme Dictionary

A Zeme–English–Hindi dictionary project for the Zeme community in Nagaland, with FLEx LIFT data and an offline Android application.

**Current edition: corpus review preview.** The extracted headwords are word forms, not verified lemmas. English and Hindi definitions are pending Zeme speaker review. This repository must not be represented as a finished trilingual dictionary.

[Download the Android preview APK](https://github.com/selvabenz/zeme-dictionary/releases/download/v0.1.0-preview/zeme-dictionary-0.1.0-preview.apk) · [Download the draft FLEx LIFT lexicon](https://github.com/selvabenz/zeme-dictionary/releases/download/v0.1.0-preview/DRAFT-candidates.lift) · [Release details and checksums](https://github.com/selvabenz/zeme-dictionary/releases/tag/v0.1.0-preview)

**Remote reviewer: [download the COMPLETE offline review package, version2](https://github.com/selvabenz/zeme-dictionary/releases/download/v0.1.0-preview/zeme-dictionary-FULL-offline-review-v2.zip).** This includes all 12,123 candidates in FLEx LIFT, the full 31,103-verse corpus, every word-to-verse association, a searchable offline HTML reference, readable text lists, glossary, English/Hindi concept prompts, optional Android preview, source records, checksums, and offline import/backup/return instructions. Version2 adds unapproved grammar, pronunciation and morphology research; read `research/REVIEW-GUIDE.txt` before importing `research/RESEARCH-DRAFT.lift`. Extract the ZIP and read `Zeme-Full-Review/START-HERE.txt`. FLEx itself must be installed separately before going offline. The previous 100-word package is only a starter subset. [Original version1 without research](https://github.com/selvabenz/zeme-dictionary/releases/download/v0.1.0-preview/zeme-dictionary-FULL-offline-review-v1.zip) is retained.

## Research additions and their limits

Version2 contains proposed grammatical categories for 130 entries, source-based IPA suggestions for 319 corpus entries, six proposed numeral complex forms and one source-alternative relationship. It does not complete the analysis of all 12,123 words. The research LIFT contains one additional source-only numeral-sense hypothesis; the original corpus word count and IDs are unchanged. All new grammar categories and relationship types are explicitly marked PROPOSED. Compound relations target proposed numeral/component senses. Original candidates, definitions and app data are unchanged.

The Bible variety stays unconfirmed at the owner's request, and the vernacular code remains `nzm`. Historical Mzieme (`nme`) source matches are comparative proposals; they are not confirmed identifications of Bible meanings or pronunciation. Source transcriptions, source record IDs, methods, conflicting records and rejected homographs accompany the annotations. No recordings, tone assignments or speaker approvals are invented. There is no validated global text-to-IPA converter in this project. Inflections, derivations and roots outside the cited seed remain to be analysed.

See `data/research/RESEARCH-NOTES.md`, `sources.json`, `summary.json`, `annotations.json` and `REVIEW-GUIDE.txt`. Licensed historical source data is in `vendor/marrison/`. Regenerate annotations with `python -m scripts.enrich_dictionary` after corpus extraction. Rebuild the remote package with `python -m scripts.prepare_full_review --destination build/full-review-v2 --research data/research --apk build/release/zeme-dictionary-0.1.0-preview.apk`. The included Android APK is still the original read-only corpus preview and does not display new research annotations.

## What is available

- 12,123 draft word forms from 66 Bible books, with frequency and up to three verse references each.
- A draft LIFT lexicon for importing candidate entries into FLEx.
- 157 source glossary entries, kept separate because their headwords mix languages.
- Offline Android search, Bible examples, saved words, and fields for English and Hindi meanings.
- Repeatable extraction scripts, source SHA-256 hashes, data findings, and automated checks.
- 1,792 FLEx English/Hindi semantic domains in `data/review/flex-concepts-en-hi.json`, including 1,695 upstream-approved Hindi names and bilingual prompts, with empty Zeme matches for Keyigumpeule Thou to review. The source and its upstream LGPL licence are included in `vendor/flex/`.

The original Bible files stay at `D:\Zeme`. Published derived data is in `data/draft/`. Permission to publish extracted words and Bible examples was confirmed by the project owner on 12 December 2026; see `project.json`. Exact Bible copyright wording and the app publisher remain to be supplied. No general reuse licence is asserted for the Bible text or this repository.

## Project plan

1. **Extract and audit:** preserve the originals; read UTF-8 USFM; exclude notes, headings and introductions from verse counts; retain references and Unicode; identify source anomalies.
2. **Build the lexicon:** Keyigumpeule Thou will review the Zeme entries. Use the FLEx built-in starter/concept list as elicitation prompts. Zeme speakers select headwords, restore preferred capitalisation, group inflections, separate names and loanwords, distinguish senses, and add English and Hindi meanings. Begin with frequent words and the source glossary. Concept prompts are not verified translations of Zeme Bible words. No meaning is inferred solely from frequency or English Bible alignment.
3. **Review in FLEx:** import draft candidates into a separate new project, using Zeme (`nzm`) as the vernacular writing system and English/Hindi as analysis languages. Check sample entries before importing all candidates. A FLEx import on a real installation still needs verification.
4. **Community review:** check at least a first set of 100 entries with named reviewers; expand to ordinary Nagaland community vocabulary absent from the Bible. Record reviewer and approval for each sense. Add pronunciation recordings only when speakers and permissions are available.
5. **Android preview and release:** build an installable preview APK, test search, Hindi rendering, saved words and offline startup on Android devices; then produce a release signed with a publisher-controlled key. Preserve that key for future updates. Google Play distribution is a later step.

## Rebuild locally

Python 3.12 or newer; extraction has no external dependencies. Run from the repository root:

```powershell
python -m unittest discover -s tests -v
python scripts/build_dictionary.py extract --source D:\Zeme
python -m scripts.prepare_app
```

Full extraction outputs stay in `.local/draft/`. The Android bundle goes to `data/draft/dictionary.json`. Published audit and LIFT files are snapshots copied from the local extraction outputs. `data/draft/source-manifest.json` identifies the exact input files by hash.

The tokenizer normalises Unicode to NFC, combines case, normalises apostrophe variants and preserves `ü` and internal hyphens. It does not stem words, infer morphemes, distinguish proper names, or define the community's alphabet order. Original capitalisation remains visible in Bible examples. Three references are samples, not an exhaustive concordance.

Unsupported USFM markers, unclosed notes and duplicate verse references stop extraction. This is a parser for the supplied corpus's marker set, not a general-purpose USFM implementation.

## Review and export

Start Keyigumpeule Thou's review with `data/review/first-100-candidates.lift`, containing the 100 most frequent candidate word forms and their Bible examples. It uses the same IDs as the full LIFT file, so import it into the same review project when merging later. The matching JSON file is available for the scripted export workflow. Regenerate this batch and a downloadable review archive with `python -m scripts.prepare_review`.

For a single transfer to a remote reviewer, use the complete offline package instead. Rebuild it after corpus extraction with `python -m scripts.prepare_full_review --apk build/release/zeme-dictionary-0.1.0-preview.apk` (omit `--apk` to exclude the phone app). The full concordance is checked against every candidate frequency and uses every verse, without the three-example limit. The LIFT retains three examples per entry for manageable FLEx imports; the full concordance and HTML provide the additional occurrences. The HTML is reference-only; save edits in FLEx and return an exported lexicon plus a project backup.

Copy selected rows from `.local/draft/candidates.json` to `.local/reviewed.json`. Fill `definitions.en`, `definitions.hi`, and `reviewer`; correct `headword` as needed; set `status` to `approved` only after speaker review. Keep the stable `id`. A row currently represents one sense. Multiple senses and morphological relationships should be edited in FLEx; this initial JSON exporter does not yet model them.

```powershell
python scripts/build_dictionary.py export-reviewed --input .local/reviewed.json --verses .local/draft/verses.json
python -m scripts.prepare_app --reviewed .local/reviewed.json
```

The exporter requires both English and Hindi definitions and a named reviewer. It rejects unapproved rows and duplicate headwords/IDs. These checks enforce data structure; they cannot establish linguistic correctness. Do not mark machine suggestions as speaker-approved.

Use `data/review/flex-concepts-en-hi.json` alongside this work. It preserves FLEx domain identifiers, English/Hindi domain names and elicitation questions. Only upstream-approved Hindi translations are included; missing translations stay empty. These prompts help elicit and classify Zeme words. They do not automatically provide definitions for the extracted Bible word forms, and the English/Hindi word lists inside each prompt must not be aligned mechanically.

In FLEx, use **File → Import → LIFT Lexicon**. Import `data/draft/DRAFT-candidates.lift` for collection and review, or `.local/release/zeme-dictionary.lift` after approval. Back up an existing project first. Draft entries deliberately have notes rather than fabricated definitions.

## Android build

The project uses native Android Java views, JDK 17, Android SDK 35, Android Gradle Plugin 8.13.2 and Gradle 8.13. There are no runtime libraries or network permissions. Open `android/` in Android Studio, or with a configured SDK and Gradle:

```powershell
gradle -p android lint assembleDebug
```

GitHub Actions builds an installable **debug-signed preview** as the `zeme-dictionary-preview-apk` artifact. This is for testing; it is not the publisher-signed production release. Download the artifact, unzip it, and install the APK on an Android 6.0+ device. Future preview builds may use different debug keys, requiring uninstall/reinstall and loss of locally saved words. A stable release key is required before a community production release.

## Quality checks and limitations

The extraction contains 31,103 verse records and 704,553 word tokens. Verse counts follow the supplied files' versification. Findings include 25 English template headers and two lines containing Cyrillic characters. These are flagged in `data/draft/findings.json`; source spelling is preserved.

Automated tests cover note/heading exclusion, poetry continuations, diacritics, unknown markup, unclosed notes, duplicate references, mixed-language glossary handling and reviewed-export requirements. LIFT XML parsing alone does not prove FLEx compatibility. Actual FLEx import, device testing, attribution, language review and publisher signing are separate release checks.

The draft export also passes the official LIFT 0.13 Relax NG schema vendored in `vendor/lift/`. Run `pip install -r requirements-dev.txt` followed by `python -m scripts.validate_data` to repeat schema and bundle consistency validation. Schema validity still requires a real FLEx import check.

Official references: [FLEx dictionary creation](https://software.sil.org/fieldworks/features/how-to-create-a-dictionary-using-fieldworks/), [LIFT import](https://software.sil.org/lifttools/), [Dictionary App Builder format support](https://software.sil.org/dictionaryappbuilder/help/faq/), [Android build tool compatibility](https://developer.android.com/build/releases/agp-8-13-0-release-notes).
