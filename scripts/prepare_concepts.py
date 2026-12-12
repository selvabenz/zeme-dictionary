"""Extract FLEx English/Hindi elicitation prompts without inventing Zeme matches."""
import argparse
from pathlib import Path
import xml.etree.ElementTree as ET
from scripts.build_dictionary import write_json


def pair(unit: ET.Element | None) -> dict:
    if unit is None:
        return {'en': '', 'hi': None, 'hi_status': 'missing'}
    target = unit.find('target')
    approved = unit.get('approved') == 'yes' and target is not None and target.get('state') == 'final'
    return {'en': ''.join(unit.find('source').itertext()),
            'hi': ''.join(target.itertext()).strip() if approved else None,
            'hi_status': 'upstream-approved' if approved else 'not-upstream-approved'}


def concepts(path: Path) -> list[dict]:
    root = ET.parse(path).getroot()
    result = []
    for group in root.iter('group'):
        guid = group.find('{software.sil.org}guid')
        if guid is None:
            continue
        prefix = group.get('id')
        units = {u.get('id'): u for u in group.findall('trans-unit')}
        name = pair(units.get(prefix + '_Name'))
        code = pair(units.get(prefix + '_Abbr'))['en']
        questions = []
        container = group.find(f"group[@id='{prefix}_Qs']")
        if container is not None:
            for question in container.findall('group'):
                qp = question.get('id')
                qu = {u.get('id'): u for u in question.findall('trans-unit')}
                questions.append({'question': pair(qu.get(qp + '_Q')),
                                  'example_words': pair(qu.get(qp + '_EW'))})
        result.append({'id': guid.text, 'code': code, 'name': name, 'prompts': questions,
                       'zeme_matches': [], 'reviewer': 'Keyigumpeule Thou',
                       'status': 'needs-zeme-matching'})
    if not result or len({d['id'] for d in result}) != len(result):
        raise ValueError('Missing domains or duplicate domain IDs')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('vendor/flex/SemanticDomains.hi-IN.xlf'))
    parser.add_argument('--out', type=Path, default=Path('data/review/flex-concepts-en-hi.json'))
    args = parser.parse_args()
    rows = concepts(args.source)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.out, rows)
    print({'domains': len(rows), 'upstream_approved_hindi_names': sum(d['name']['hi'] is not None for d in rows)})
