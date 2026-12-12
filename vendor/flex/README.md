# FLEx semantic-domain prompts

`SemanticDomains.hi-IN.xlf` is copied without modification from `hi-IN/Lists/SemanticDomains.hi-IN.xlf` inside SIL's [FwLocalizations release v9.3.7-beta-7-g710ba8b](https://github.com/sillsdev/FwLocalizations/releases/tag/v9.3.7-beta-7-g710ba8b), asset `crowdin.zip`, downloaded 12 December 2026.

It contains English source prompts and Hindi translations used by FieldWorks. The upstream copyright and LGPL 2.1-or-later licence are reproduced in `LICENSE`. The unmodified source is included here to make regeneration possible. Generated concept data in `data/review/flex-concepts-en-hi.json` derives from this resource and carries the same upstream licence. It is kept separate from Bible-derived dictionary data.

Hindi text is copied into the generated list only where the translation unit has both `approved="yes"` and `state="final"`; remaining Hindi cells are null. Upstream approval applies to Hindi concept prompts, not to any Zeme lexical analysis. English/Hindi example-word lists are not aligned word by word. Zeme matches are deliberately empty until reviewed by a speaker.

Regenerate from the repository root with `python -m scripts.prepare_concepts`.
