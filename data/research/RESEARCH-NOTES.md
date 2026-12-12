# Research annotation pass — 12 December 2026

All additions are unapproved proposals. The owner requested that the Bible variety remain unconfirmed. The vernacular code stays `nzm`; historical evidence from Mzieme (`nme`) is explicitly labelled as a possible comparator. The source catalogue for a Northern Zeme Benreu Bible is a lead, not proof that it is this exact edition.

## What was researched

- **Marrison (1967), via STEDT/Lexibank:** historical Mzieme and Zeme lexical forms, source concepts and digitised phonetic segments. The licensed subset and all original row fields are included. The project matched source spelling exactly, with NFC/case normalisation and optional removal of the source's `◦` delimiter. No fuzzy spelling-to-sound matching was used. Mzieme matches are proposals; the separate Zeme data is retained for comparison.
- **[Matisoff (1995)](https://stedt.johnblowe.com/pdf/JAM/Matisoff_1995_ST-numerals.pdf), pp.153–154 and226:** numeral forms and a combining-tens pattern support a small manually checked numeral family. Some Bible spellings differ from printed forms; each alignment is stated. Compound links target proposed numeral/component senses, so they do not assert that every use of a spelling has the same meaning. The combining element and independent ten word are not automatically declared variants.
- **[Chanu (2016)](https://www.languageinindia.com/july2016/sangitachanuzemenumerals.pdf):** the paper explicitly focuses on Tousem, Manipur. Its numeral morphology and verb-final description are comparative research context, not universal rules applied to this Bible. The differences from the Bible's numeral spellings are reasons to require dialect review.
- Chanu's full descriptive grammar and the NTU phonology thesis were located, but their repositories denied access or required human verification. They were not read and do not support any generated entry analysis.

## Analysis boundaries

Verb categories are project hypotheses inferred from a source's English infinitive concept labels, not published POS tags. No noun/adjective classifications were imposed merely by translating English word classes. The curated numeral hypotheses additionally cite selected Bible contexts.

IPA suggestions concatenate only unambiguous historical CLTS segments; slash-marked ambiguous segments are not resolved. Source segments are preserved separately. This is not a general Zeme text-to-IPA converter. No recordings, speaker confirmation, tone assignment or phonetic validation were fabricated.

Source-delimited parts are not automatically treated as morphological roots. Only the cited numeral family has proposed complex-form links. Inflections and derivations outside that seed remain unanalyzed. Final lexemes, citation forms, affix functions and productive rules require further evidence.

## Conflicts caught before publication

One historical row labels `hena` seventy while another and the comparative numeral table give seven; the conflicting row is quarantined. The spelling `madai` matches a historical numeral, but both Bible occurrences are the name Madai. The corpus name gets a rejected-match warning. A separate source-only numeral hypothesis is created for testing the published `madai`/`mdai` alternative; it is not a numeral attested in this Bible.

Read `summary.json` for counts and `REVIEW-GUIDE.txt` for import and review steps. Source locators and qualifications accompany individual analyses in `annotations.json` and `RESEARCH-DRAFT.lift`. No analysis is speaker-approved. Schema validation is separate from a real FLEx import test.
