"""Bundle a draft or reviewed lexicon for the offline Android application."""
import argparse
import json
from pathlib import Path

from scripts.build_dictionary import write_json


def prepare(draft: Path, out: Path, reviewed: Path | None = None) -> dict:
    candidates = json.loads((draft / 'candidates.json').read_text(encoding='utf-8'))
    verses = {v['reference']: v['text'] for v in json.loads((draft / 'verses.json').read_text(encoding='utf-8'))}
    if reviewed:
        candidates = json.loads(reviewed.read_text(encoding='utf-8'))
        if not candidates or any(e.get('status') != 'approved' for e in candidates):
            raise ValueError('Use export-reviewed to validate data before bundling reviewed entries')
        # Reuse the authoritative publication validator.
        from scripts.build_dictionary import export_reviewed
        export_reviewed(reviewed, out.parent / 'validated', verses)
    used = {r for e in candidates for r in e.get('references', [])}
    missing = used - verses.keys()
    if missing:
        raise ValueError(f'Missing Bible references: {sorted(missing)}')
    package = {'title': 'Zeme Dictionary', 'stage': 'reviewed' if reviewed else 'draft',
               'languages': ['nzm', 'en', 'hi'],
               'credits': 'Bible: Benreu Bible Project – Zeme (source glossary header). Publisher attribution to be confirmed.',
               'notice': ('Community dictionary with reviewer-approved English and Hindi meanings.' if reviewed else
                          'Community review edition. Word forms are extracted from the Bible. English and Hindi meanings require Zeme speaker review.'),
               'entries': sorted(candidates, key=lambda e: e['headword']),
               'verses': {r: verses[r] for r in sorted(used)}}
    out.parent.mkdir(parents=True, exist_ok=True)
    write_json(out, package)
    return {'entries': len(candidates), 'example_verses': len(used), 'stage': package['stage']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--draft', type=Path, default=Path('.local/draft'))
    parser.add_argument('--out', type=Path, default=Path('data/draft/dictionary.json'))
    parser.add_argument('--reviewed', type=Path)
    args = parser.parse_args()
    print(json.dumps(prepare(args.draft, args.out, args.reviewed)))
