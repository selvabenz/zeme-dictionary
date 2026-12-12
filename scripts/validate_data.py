"""Validate the published snapshot against LIFT 0.13 and its Android bundle."""
import json
from pathlib import Path
from lxml import etree
from scripts.prepare_concepts import concepts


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
    xml_entries = {e.get('id'): e for e in tree.findall('entry')}
    for entry in entries:
        if entry['status'] != 'unreviewed-word-form' or any(entry['definitions'].values()):
            raise ValueError('Draft snapshot includes an unverified meaning or approval')
        for ref in entry['references']:
            if not package['verses'].get(ref):
                raise ValueError(f'Missing example: {ref}')
        examples = xml_entries[entry['id']].findall('./sense/example')
        if [e.get('source') for e in examples] != entry['references']:
            raise ValueError('LIFT examples differ from bundle references')
        if any(e.findtext('./form/text') != package['verses'][e.get('source')] for e in examples):
            raise ValueError('LIFT example text differs from bundle text')
    audit = json.loads((data / 'audit.json').read_text(encoding='utf-8'))
    if len(entries) != audit['candidate_word_forms']:
        raise ValueError('Audit count does not match bundle')
    expected = concepts(root / 'vendor/flex/SemanticDomains.hi-IN.xlf')
    published = json.loads((root / 'data/review/flex-concepts-en-hi.json').read_text(encoding='utf-8'))
    if expected != published:
        raise ValueError('Published FLEx concepts differ from the upstream source extraction')
    return {'lift_schema': '0.13: valid', 'entries': len(entries), 'example_verses': len(package['verses']),
            'concept_domains': len(published)}


if __name__ == '__main__':
    print(json.dumps(validate(), indent=2))
