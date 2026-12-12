"""Validate the published snapshot against LIFT 0.13 and its Android bundle."""
import json
from pathlib import Path
from lxml import etree


def validate(root: Path = Path('.')) -> dict:
    data = root / 'data/draft'
    schema = etree.RelaxNG(etree.parse(str(root / 'vendor/lift/lift-0.13.rng')))
    tree = etree.parse(str(data / 'DRAFT-candidates.lift'))
    schema.assertValid(tree)
    package = json.loads((data / 'dictionary.json').read_text(encoding='utf-8'))
    entries = package['entries']
    if package['stage'] != 'draft':
        raise ValueError('Published candidate snapshot must be labelled draft')
    ids = [e['id'] for e in entries]
    xml_ids = [e.get('id') for e in tree.findall('entry')]
    if len(set(ids)) != len(ids) or set(ids) != set(xml_ids):
        raise ValueError('Duplicate or mismatched bundle/LIFT entry IDs')
    for entry in entries:
        if entry['status'] != 'unreviewed-word-form' or any(entry['definitions'].values()):
            raise ValueError('Draft snapshot includes an unverified meaning or approval')
        for ref in entry['references']:
            if not package['verses'].get(ref):
                raise ValueError(f'Missing example: {ref}')
    audit = json.loads((data / 'audit.json').read_text(encoding='utf-8'))
    if len(entries) != audit['candidate_word_forms']:
        raise ValueError('Audit count does not match bundle')
    return {'lift_schema': '0.13: valid', 'entries': len(entries), 'example_verses': len(package['verses'])}


if __name__ == '__main__':
    print(json.dumps(validate(), indent=2))
