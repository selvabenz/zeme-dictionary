"""Attach traceable, unapproved research proposals without changing the raw lexicon."""
from __future__ import annotations
from collections import defaultdict
import json
from pathlib import Path
import unicodedata
import uuid
import xml.etree.ElementTree as ET
from scripts.build_dictionary import NAMESPACE, lift, words, write_json

STATUS = 'proposed-needs-dialect-and-speaker-review'


def sense_id(entry_id: str, proposal: dict) -> str:
    key = proposal.get('analysis_key') or proposal.get('record_id') or 'number:' + str(proposal.get('suggested_numeric_value'))
    return str(uuid.uuid5(NAMESPACE, entry_id + ':research:' + key))


def normal(text: str) -> str:
    return unicodedata.normalize('NFC', text).casefold()


def ipa_from_segments(segments: str) -> str | None:
    # Copy only unambiguous source tokens; never resolve upstream slash ambiguities.
    tokens = segments.split()
    if not tokens or any('/' in token or token in {'?', '�'} for token in tokens):
        return None
    return ''.join(token for token in tokens if token != '+')


def analyse(entries: list[dict], records: list[dict], curated: dict, verses: dict[str, str]) -> tuple[list[dict], list[dict]]:
    by_word = {entry['headword']: entry for entry in entries}
    annotations = {entry['id']: {'entry_id': entry['id'], 'headword': entry['headword'],
                    'status': STATUS, 'source_matches': [], 'grammar_suggestions': [],
                    'pronunciation_suggestions': [], 'morphology_suggestions': [],
                    'recordings': [], 'phonetic_review': 'not-performed', 'matching_conflicts': []} for entry in entries}
    excluded = {r['record_id'] for r in curated['quarantined_records']}
    blocked = {r['word']:r['reason'] for r in curated.get('blocked_surface_matches',[])}
    for record in records:
        # Preserve the Zeme comparator in vendor data, but do not mix varieties silently.
        if record['Language_ID'] != 'Mzieme' or record['ID'] in excluded:
            continue
        surface = normal(record['Value'].replace('◦', ''))
        if surface not in by_word:
            continue
        ann = annotations[by_word[surface]['id']]
        if surface in blocked:
            ann['matching_conflicts'] = [blocked[surface]]
            continue
        evidence = {'source_id': 'Marrison1967-Lexibank', 'record_id': record['ID'],
                    'source_language': 'Mzieme', 'source_iso': 'nme',
                    'source_form': record['Value'], 'source_concept': record['concept'],
                    'source_segments': record['Segments'], 'source_comment': record['Comment'],
                    'match': 'exact-source-spelling' if '◦' not in record['Value'] else 'source-separator-removed',
                    'status': STATUS,
                    'caution': 'Spelling match only; homographs and dialect differences remain unresolved.'}
        ann['source_matches'].append(evidence)
        ipa = ipa_from_segments(record['Segments'])
        if ipa:
            ann['pronunciation_suggestions'].append({'ipa': ipa, 'record_id': record['ID'],
                'source_id': 'Marrison1967-Lexibank', 'status': STATUS,
                'method': 'Concatenate unambiguous source CLTS segments; remove source + boundaries only',
                'tone': 'unverified; do not infer missing tone', 'audio': None,
                'caution': 'Transferred source suggestion, not recorded or verified Bible-variety pronunciation.'})
        # Infinitive English labels support a verb hypothesis, not a confirmed Zeme POS.
        if record['concept'].strip().casefold().startswith('to '):
            ann['grammar_suggestions'].append({'pos': 'Verb', 'source_concept': record['concept'],
                'source_id': 'Marrison1967-Lexibank', 'record_id': record['ID'], 'status': STATUS,
                'basis': 'Project inference from source infinitive gloss; not a POS tag asserted by the source',
                'sense_scope': 'Candidate source meaning only; other Bible uses may differ'})

    for number in curated['numerals']:
        word = number['word']
        if word not in by_word or word not in words(verses[number['corpus_reference']]):
            raise ValueError(f'Curated numeral lacks corpus evidence: {word}')
        annotations[by_word[word]['id']]['grammar_suggestions'].append({
            'pos': 'Numeral', 'suggested_numeric_value': number['value'], 'source_form': number['source_form'],
            'source_id': 'Matisoff1995', 'locator': 'p.226, table C',
            'corpus_reference': number['corpus_reference'], 'status': STATUS,
            'basis': number.get('alignment', 'Published numeral plus manually inspected Bible context'),
            'sense_scope': 'Numeral sense only; not every occurrence of this spelling'})
    for component,value in [('riak',10),('dai',4),('ngei',5)]:
        if component in by_word:
            annotations[by_word[component]['id']]['grammar_suggestions'].append({
                'pos':'Numeral component', 'suggested_numeric_value':value, 'analysis_key':'numeral-component',
                'source_id':'Matisoff1995','locator':'pp.153-154','status':STATUS,
                'basis':'Proposed combining element in the cited numeral compounds; not the independent-word meaning',
                'sense_scope':'Combining element only; root status and boundness need review'})
    for compound in curated['compounds']:
        if compound['word'] not in by_word or any(c not in by_word for c in compound['components']):
            raise ValueError('Morphology proposal has an unattested corpus endpoint')
        ann = annotations[by_word[compound['word']]['id']]
        ann['grammar_suggestions'].append({'pos': 'Numeral', 'suggested_numeric_value': compound['value'],
            'source_id': 'Matisoff1995', 'locator': compound['locator'], 'status': STATUS,
            'basis': compound['basis'], 'sense_scope': 'Proposed compound numeral sense only'})
        component_senses=[]
        for word in compound['components']:
            candidate = next(p for p in annotations[by_word[word]['id']]['grammar_suggestions']
                             if p['pos'] in {'Numeral','Numeral component'})
            component_senses.append(sense_id(by_word[word]['id'],candidate))
        ann['morphology_suggestions'].append({**compound, 'kind': 'complex-form', 'status': STATUS,
            'type': 'PROPOSED numeral compound', 'source_id': 'Matisoff1995',
            'component_ids': [by_word[c]['id'] for c in compound['components']],
            'component_sense_ids':component_senses,
            'caution': 'Component spellings alone do not establish their root status or all senses.'})
    source_only = []
    for variant in curated['alternative_forms']:
        if variant['main'] not in by_word:
            raise ValueError('Alternative-form proposal needs a main corpus entry')
        if variant.get('source_only_sense'):
            identifier=str(uuid.uuid5(NAMESPACE,'source-only-numeral:'+variant['word']))
            source_only.append({'id':identifier,'headword':variant['word'],'frequency':0,'references':[],
                'status':'source-only-numeral-sense','definitions':{'en':'','hi':''},'reviewer':''})
            annotations[identifier]={'entry_id':identifier,'headword':variant['word'],'status':STATUS,
                'source_matches':[],'grammar_suggestions':[],'pronunciation_suggestions':[],
                'morphology_suggestions':[],'recordings':[],'phonetic_review':'not-performed','matching_conflicts':[]}
            ann=annotations[identifier]
        else:
            ann = annotations[by_word[variant['word']]['id']]
        ann['grammar_suggestions'].append({'pos':'Numeral', 'suggested_numeric_value':variant['value'],
            'status':STATUS, 'source_id':'Matisoff1995', 'locator':variant['locator'], 'basis':variant['basis']})
        main_proposal=next(p for p in annotations[by_word[variant['main']]['id']]['grammar_suggestions'] if p['pos']=='Numeral')
        ann['morphology_suggestions'].append({**variant, 'kind':'variant', 'status':STATUS,
            'type':'PROPOSED source alternative (not confirmed variant)',
            'main_id':by_word[variant['main']]['id'], 'main_sense_id':sense_id(by_word[variant['main']]['id'],main_proposal),
            'source_id':'Matisoff1995'})
    return list(annotations.values()), source_only


def note(parent: ET.Element, text: str) -> None:
    node = ET.SubElement(parent, 'note', {'type':'general'})
    ET.SubElement(ET.SubElement(node, 'form', {'lang':'en'}), 'text').text = text


def research_lift(base: Path, output: Path, annotations: list[dict], source_only: list[dict]) -> None:
    tree = ET.parse(base)
    root = tree.getroot()
    for item in source_only:
        entry = ET.SubElement(root, 'entry', {'id':item['id'], 'guid':item['id']})
        unit = ET.SubElement(entry, 'lexical-unit')
        ET.SubElement(ET.SubElement(unit, 'form', {'lang':'nzm'}), 'text').text = item['headword']
        note(entry, 'SOURCE-ONLY NUMERAL SENSE PROPOSAL; frequency zero for this sense. The corpus has the proper name Madai with the same spelling; do not merge their meanings. Not speaker-approved.')
    by_id = {e.get('id'):e for e in root.findall('entry')}
    for ann in annotations:
        entry = by_id[ann['entry_id']]
        matches = ann['source_matches']
        if matches:
            note(entry, 'RESEARCH PROPOSALS ONLY. ' + json.dumps(matches, ensure_ascii=False))
        for conflict in ann['matching_conflicts']:
            note(entry,'REJECTED SPELLING-ONLY MATCH: '+conflict)
        for proposal in ann['grammar_suggestions']:
            # Dedicated proposed senses preserve the original unanalysed example sense.
            sense = ET.SubElement(entry, 'sense', {'id':sense_id(ann['entry_id'],proposal)})
            ET.SubElement(sense, 'grammatical-info', {'value':proposal['pos'] + ' (PROPOSED)'})
            note(sense, 'UNAPPROVED ANALYSIS; dialect and meaning must be checked. ' + json.dumps(proposal, ensure_ascii=False))
            if proposal.get('corpus_reference'):
                note(sense, 'Inspect Bible context: ' + proposal['corpus_reference'])
        unique_ipa = defaultdict(list)
        for proposal in ann['pronunciation_suggestions']:
            unique_ipa[proposal['ipa']].append(proposal['record_id'])
        for ipa, record_ids in unique_ipa.items():
            pron = ET.SubElement(entry, 'pronunciation')
            ET.SubElement(ET.SubElement(pron, 'form', {'lang':'nzm-fonipa'}), 'text').text = ipa
            # location is a supported FLEx pronunciation field, visible alongside IPA.
            ET.SubElement(pron, 'trait', {'name':'location', 'value':'PROPOSED source Mzieme; dialect and tone unverified'})
            # Source provenance also appears in the entry's general note.
            note(entry, f'PROPOSED IPA [{ipa}]; source records {", ".join(record_ids)}. No speaker recording, tone check or phonetic approval. See research annotations.')
        for proposal in ann['morphology_suggestions']:
            components = proposal['component_sense_ids'] if proposal['kind']=='complex-form' else [proposal['main_sense_id']]
            for order, endpoint in enumerate(components):
                relation = ET.SubElement(entry, 'relation', {'type':'_component-lexeme', 'ref':endpoint, 'order':str(order)})
                kind = 'complex-form-type' if proposal['kind']=='complex-form' else 'variant-type'
                ET.SubElement(relation, 'trait', {'name':kind, 'value':proposal['type']})
                summary = ET.SubElement(relation, 'field', {'type':'summary'})
                ET.SubElement(ET.SubElement(summary,'form',{'lang':'en'}),'text').text = 'UNAPPROVED; numeral sense only. ' + json.dumps(proposal,ensure_ascii=False)
    ET.indent(root)
    tree.write(output, encoding='utf-8', xml_declaration=True)


def main() -> None:
    out = Path('data/research')
    entries = json.loads(Path('data/draft/dictionary.json').read_text(encoding='utf-8'))['entries']
    verses = {v['reference']:v['text'] for v in json.loads(Path('.local/draft/verses.json').read_text(encoding='utf-8'))}
    records = json.loads(Path('vendor/marrison/records.json').read_text(encoding='utf-8'))
    curated = json.loads((out/'curated.json').read_text(encoding='utf-8'))
    annotations, extra = analyse(entries, records, curated, verses)
    write_json(out/'annotations.json', annotations)
    write_json(out/'source-only-entries.json', extra)
    research_lift(Path('data/draft/DRAFT-candidates.lift'), out/'RESEARCH-DRAFT.lift', annotations, extra)
    summary = {'corpus_entries':len(entries), 'source_only_entries':len(extra),
        'entries_with_source_matches':sum(bool(a['source_matches']) for a in annotations),
        'source_matches':sum(len(a['source_matches']) for a in annotations),
        'entries_with_pos_proposals':sum(bool(a['grammar_suggestions']) for a in annotations),
        'pos_proposals':sum(len(a['grammar_suggestions']) for a in annotations),
        'entries_with_ipa_suggestions':sum(bool(a['pronunciation_suggestions']) for a in annotations),
        'complex_form_proposals':sum(p['kind']=='complex-form' for a in annotations for p in a['morphology_suggestions']),
        'variant_proposals':sum(p['kind']=='variant' for a in annotations for p in a['morphology_suggestions']),
        'quarantined_records':curated['quarantined_records'], 'speaker_approved_analyses':0,
        'blocked_surface_matches':curated.get('blocked_surface_matches',[]),
        'audio_recordings':0, 'global_ipa_converter':None,
        'status':STATUS, 'language_code':'nzm retained; variety explicitly unconfirmed at project owner request'}
    write_json(out/'summary.json',summary)
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
