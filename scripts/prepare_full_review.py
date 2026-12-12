"""Build a self-contained exhaustive corpus review handoff for remote FLEx work."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import shutil
import zipfile
from scripts.build_dictionary import words, write_json


def concordance(entries: list[dict], verses: list[dict]) -> dict[str, list[int]]:
    counts = Counter()
    index = defaultdict(list)
    refs = set()
    for number, verse in enumerate(verses):
        if verse['reference'] in refs:
            raise ValueError('Duplicate verse reference in full corpus')
        refs.add(verse['reference'])
        tokens = words(verse['text'])
        counts.update(tokens)
        for word in dict.fromkeys(tokens):
            index[word].append(number)
    expected = {e['headword']: e['frequency'] for e in entries}
    if len(expected) != len(entries) or dict(counts) != expected:
        raise ValueError('Full corpus vocabulary/frequencies do not match the candidate set')
    return {w: index[w] for w in sorted(index)}


def prepare(verses_path: Path, destination: Path, apk: Path | None = None, research: Path | None = None) -> Path:
    package = json.loads(Path('data/draft/dictionary.json').read_text(encoding='utf-8'))
    entries = package['entries']
    verses = json.loads(verses_path.read_text(encoding='utf-8'))
    index = concordance(entries, verses)
    glossary = json.loads(Path('data/draft/glossary-draft.json').read_text(encoding='utf-8'))
    concepts = json.loads(Path('data/review/flex-concepts-en-hi.json').read_text(encoding='utf-8'))
    audit = json.loads(Path('data/draft/audit.json').read_text(encoding='utf-8'))
    if len(verses) != audit['verse_records'] or sum(e['frequency'] for e in entries) != audit['word_tokens']:
        raise ValueError('Full corpus does not match published audit counts')
    for e in entries:
        actual = {verses[i]['reference'] for i in index[e['headword']]}
        if not set(e['references']).issubset(actual):
            raise ValueError('Sample reference is missing from complete concordance')

    destination.mkdir(parents=True, exist_ok=True)
    data_dir = destination / 'data'
    data_dir.mkdir(exist_ok=True)
    write_json(data_dir / 'all-candidates.json', entries)
    write_json(data_dir / 'all-verses.json', verses)
    write_json(data_dir / 'full-concordance.json', index)
    for source in ['data/draft/glossary-draft.json', 'data/draft/findings.json',
                   'data/draft/source-manifest.json', 'data/draft/audit.json',
                   'data/review/flex-concepts-en-hi.json', 'project.json']:
        shutil.copyfile(source, data_dir / Path(source).name)
    shutil.copyfile('data/draft/DRAFT-candidates.lift', destination / 'FULL-DRAFT-12123-WORDS.lift')
    shutil.copyfile('scripts/full_review_instructions.txt', destination / 'START-HERE.txt')
    upstream = destination / 'upstream-flex'
    upstream.mkdir(exist_ok=True)
    for source in Path('vendor/flex').iterdir():
        if source.is_file():
            shutil.copyfile(source, upstream / source.name)
    if apk:
        shutil.copyfile(apk, destination / 'ANDROID-PREVIEW.apk')
    research_data=[]
    source_only=[]
    if research:
        for folder,target in [(research,destination/'research'),(Path('vendor/marrison'),destination/'upstream-marrison')]:
            target.mkdir(exist_ok=True)
            for path in folder.iterdir():
                if path.is_file():
                    shutil.copyfile(path,target/path.name)
        research_data=json.loads((research/'annotations.json').read_text(encoding='utf-8'))
        source_only=json.loads((research/'source-only-entries.json').read_text(encoding='utf-8'))
        instructions=(destination/'START-HERE.txt').read_text(encoding='utf-8')
        (destination/'START-HERE.txt').write_text(
            'VERSION 2 — RESEARCH PROPOSALS INCLUDED\n\n'
            'Read research/REVIEW-GUIDE.txt first. For the research review, import\n'
            'research/RESEARCH-DRAFT.lift into a separate NEW FLEx project.\n'
            'It has all 12,123 corpus candidates plus one source-only numeral-sense\n'
            'hypothesis. Grammar, IPA and relationship additions are PROPOSED.\n'
            'Original unannotated FULL-DRAFT-12123-WORDS.lift is also retained.\n'
            'The HTML now displays proposed research beside each word. The included\n'
            'Android preview is unchanged and does not display the new research.\n'
            'The Bible variety remains unconfirmed. No recordings or speaker\n'
            'approvals are included. Do not treat inferred forms as verified.\n\n'+instructions,encoding='utf-8-sig')
        lines=['RESEARCH PROPOSALS — NO SPEAKER APPROVALS','']
        for ann in research_data:
            if not any(ann[k] for k in ['source_matches','grammar_suggestions','pronunciation_suggestions','morphology_suggestions','matching_conflicts']):
                continue
            lines.extend([ann['headword']+' | '+ann['entry_id'],json.dumps(ann,ensure_ascii=False,indent=2),''])
        (destination/'RESEARCH-ANNOTATIONS.txt').write_text('\n'.join(lines),encoding='utf-8-sig')

    alphabetical = sorted(entries, key=lambda e: e['headword'])
    frequent = sorted(entries, key=lambda e: (-e['frequency'], e['headword']))
    for name, rows in [('ALL-WORDS-ALPHABETICAL.txt', alphabetical), ('ALL-WORDS-BY-FREQUENCY.txt', frequent)]:
        (destination / name).write_text('COMPLETE DRAFT WORD-FORM INVENTORY — meanings awaiting review\n\n' +
            '\n'.join(f"{i}. {e['headword']} — {e['frequency']} occurrences" for i, e in enumerate(rows, 1)) + '\n', encoding='utf-8-sig')
    (destination / 'ALL-WORDS-ALL-VERSE-REFERENCES.txt').write_text(
        'COMPLETE VERSE CONCORDANCE — one reference per verse per word\n\n' + '\n\n'.join(
            f"{e['headword']} — {e['frequency']} occurrences in {len(index[e['headword']])} verses\n" +
            '; '.join(verses[i]['reference'] for i in index[e['headword']]) for e in alphabetical) + '\n', encoding='utf-8-sig')
    (destination / 'SOURCE-GLOSSARY.txt').write_text('SOURCE GLOSSARY — headword languages require review\n\n' +
        '\n\n'.join(e['headword'] + '\n' + e['source_explanation'] for e in glossary) + '\n', encoding='utf-8-sig')
    lines = ['FLEx ENGLISH / HINDI CONCEPT PROMPTS — Zeme matches require review', '']
    for domain in concepts:
        lines.extend([domain['code'] + ' ' + domain['name']['en'], domain['name']['hi'] or '[Hindi name unavailable / unapproved]'])
        for q in domain['prompts']:
            lines.extend([q['question']['en'], q['question']['hi'] or '', 'English: ' + q['example_words']['en'],
                          'Hindi: ' + (q['example_words']['hi'] or '[unavailable / unapproved]')])
        lines.append('')
    (destination / 'FLEX-CONCEPTS-EN-HI.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8-sig')

    browser_data = {'words': entries, 'verses': verses, 'concordance': index, 'glossary': glossary, 'concepts': concepts,
                    'research':{a['entry_id']:a for a in research_data},'sourceonly':source_only}
    payload = json.dumps(browser_data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    template = Path('scripts/full_review.html').read_text(encoding='utf-8')
    if template.count('__DATA__') != 1:
        raise ValueError('Offline reference template must have exactly one data placeholder')
    (destination / 'OPEN-OFFLINE-REFERENCE.html').write_text(template.replace('__DATA__', payload), encoding='utf-8')
    version='v2' if research else 'v1'
    manifest = {'edition': 'Full offline corpus review '+version, 'prepared': '2026-12-12',
                'reviewer': 'Keyigumpeule Thou', 'candidate_word_forms': len(entries),
                'verse_records': len(verses), 'word_tokens': sum(e['frequency'] for e in entries),
                'word_to_verse_links': sum(map(len, index.values())), 'glossary_entries': len(glossary),
                'concept_domains': len(concepts),
                'source_only_research_senses':len(source_only),
                'research_status':'Unapproved proposals; variety unconfirmed' if research else 'No research annotations included',
                'concordance_format': 'headword -> zero-based indices into data/all-verses.json; one index per verse',
                'lift_examples': 'Up to three per entry; all occurrence verses are in the full concordance and HTML reference',
                'files': []}
    for path in sorted(destination.rglob('*')):
        if path.is_file() and path.name != 'MANIFEST.json':
            manifest['files'].append({'path': path.relative_to(destination).as_posix(), 'bytes': path.stat().st_size,
                                      'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    write_json(destination / 'MANIFEST.json', manifest)
    archive = destination.parent / ('zeme-dictionary-FULL-offline-review-'+version+'.zip')
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as output:
        for path in sorted(destination.rglob('*')):
            if path.is_file():
                output.write(path, (Path('Zeme-Full-Review') / path.relative_to(destination)).as_posix())
    with zipfile.ZipFile(archive) as check:
        if check.testzip() is not None:
            raise ValueError('Archive integrity test failed')
        for item in manifest['files']:
            if hashlib.sha256(check.read('Zeme-Full-Review/' + item['path'])).hexdigest() != item['sha256']:
                raise ValueError('Archive checksum mismatch')
    print(json.dumps({k: v for k, v in manifest.items() if k != 'files'}, indent=2))
    print(f'Archive: {archive} ({archive.stat().st_size:,} bytes)')
    return archive


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verses', type=Path, default=Path('.local/draft/verses.json'))
    parser.add_argument('--destination', type=Path, default=Path('build/full-review'))
    parser.add_argument('--apk', type=Path)
    parser.add_argument('--research',type=Path,help='Optional research annotations folder for version2 package')
    args = parser.parse_args()
    prepare(args.verses, args.destination, args.apk,args.research)
