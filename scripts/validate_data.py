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
    result={'lift_schema': '0.13: valid', 'entries': len(entries), 'example_verses': len(package['verses']),
            'concept_domains': len(published)}
    research=root/'data/research'
    if (research/'RESEARCH-DRAFT.lift').exists():
        annotated=etree.parse(str(research/'RESEARCH-DRAFT.lift'))
        schema.assertValid(annotated)
        ann=json.loads((research/'annotations.json').read_text(encoding='utf-8'))
        extra=json.loads((research/'source-only-entries.json').read_text(encoding='utf-8'))
        all_ids=[e.get('id') for e in annotated.findall('.//*[@id]')]
        if len(all_ids)!=len(set(all_ids)):
            raise ValueError('Duplicate research entry or sense ID')
        native_entries=annotated.findall('entry')
        if {e.get('id') for e in native_entries}!={*ids,*(e['id'] for e in extra)}:
            raise ValueError('Research export lost corpus entries or source-only hypotheses')
        if {a['entry_id'] for a in ann}!={e.get('id') for e in native_entries}:
            raise ValueError('Research annotations have missing entries')
        for relation in annotated.findall('.//relation'):
            if relation.get('ref') not in set(all_ids):
                raise ValueError('Unresolved research relation')
            if not relation.find('trait').get('value').startswith('PROPOSED'):
                raise ValueError('Unapproved relation presented as confirmed')
        for grammar in annotated.findall('.//grammatical-info'):
            if not grammar.get('value').endswith('(PROPOSED)'):
                raise ValueError('Unapproved POS presented as confirmed')
        if annotated.findall('.//media'):
            raise ValueError('Research export unexpectedly claims recordings')
        excluded={r['record_id'] for r in json.loads((research/'curated.json').read_text(encoding='utf-8'))['quarantined_records']}
        for a in ann:
            if a['status']!='proposed-needs-dialect-and-speaker-review' or a['recordings']:
                raise ValueError('Research approval or recording incorrectly claimed')
            if any(s['record_id'] in excluded for s in a['source_matches']):
                raise ValueError('Quarantined source leaked into proposals')
        madai=next(a for a in ann if a['entry_id']==next(e['id'] for e in entries if e['headword']=='madai'))
        if madai['grammar_suggestions'] or madai['pronunciation_suggestions'] or not madai['matching_conflicts']:
            raise ValueError('Biblical name Madai incorrectly analysed as numeral')
        result['research_lift_schema']='0.13: valid'
        result['research_entries']=len(native_entries)
        result['research_relations']=len(annotated.findall('.//relation'))
    return result


if __name__ == '__main__':
    print(json.dumps(validate(), indent=2))
