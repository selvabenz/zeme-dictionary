import json
from pathlib import Path
from contextlib import contextmanager
import shutil
import unittest
import uuid
import xml.etree.ElementTree as ET

from scripts.build_dictionary import build, export_reviewed, glossary_entries, parse_book, words
from scripts.prepare_app import prepare
from scripts.prepare_concepts import concepts
from scripts.prepare_full_review import concordance

TEMP_ROOT = Path(__file__).resolve().parents[1] / '.local' / 'test-tmp'
TEMP_ROOT.mkdir(parents=True, exist_ok=True)

@contextmanager
def test_directory():
    # Default mkdir permissions work in Windows workspace sandboxes; tempfile's
    # private 0700 ACL can make its own directory inaccessible on this host.
    path = TEMP_ROOT / str(uuid.uuid4())
    path.mkdir()
    try:
        yield path
    finally:
        if not path.resolve().is_relative_to(TEMP_ROOT.resolve()):
            raise ValueError('Test cleanup escaped its workspace')
        shutil.rmtree(path)


class DictionaryTests(unittest.TestCase):
    def test_full_concordance_is_not_capped_and_deduplicates_within_verse(self):
        verses = [{'reference': f'GEN 1:{i}', 'text': 'Word word.' if i == 1 else 'Word.'}
                  for i in range(1, 6)]
        self.assertEqual(concordance([{'headword': 'word', 'frequency': 6}], verses),
                         {'word': [0, 1, 2, 3, 4]})

    def test_full_concordance_rejects_missing_words_or_wrong_counts(self):
        verse = [{'reference': 'GEN 1:1', 'text': 'One two.'}]
        with self.assertRaises(ValueError):
            concordance([{'headword': 'one', 'frequency': 1}], verse)
        with self.assertRaises(ValueError):
            concordance([{'headword': 'one', 'frequency': 2}, {'headword': 'two', 'frequency': 1}], verse)
        with self.assertRaises(ValueError):
            concordance([{'headword': 'one', 'frequency': 1}], verse + verse)

    def test_notes_headings_and_poetry(self):
        records, _ = parse_book(r'''\id GEN
\c 1
\s Heading
\p
\v 1 Visible \f + \fr 1:1 \ft hidden \f* text.
\q1 More \nd name\nd*.
\s Excluded
\p
\v 2 Second.\x - \xt Hidden\x*
''', 'test.sfm')
        self.assertEqual([r['text'] for r in records], ['Visible text. More name.', 'Second.'])
        self.assertEqual(records[1]['reference'], 'GEN 1:2')

    def test_unicode_is_not_anglicised(self):
        self.assertEqual(words("Süt su\u0308t la—ba Sam-kak can't n’ga"),
                         ['süt', 'süt', 'la', 'ba', 'sam-kak', "can't", "n'ga"])

    def test_unhandled_markup_and_unclosed_notes_fail(self):
        for text in [r'\id GEN \c 1 \v 1 A \unknown B', r'\id GEN \c 1 \v 1 A \f + note']:
            with self.assertRaises(ValueError):
                parse_book(text, 'bad.sfm')

    def test_glossary_language_is_not_assumed(self):
        rows = glossary_entries(r'\p \k Term\k* Explanation.\b \p \k Next\k* Other.', 'GLO.sfm')
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['source_explanation'], 'Explanation.')
        self.assertEqual(rows[0]['headword_language'], 'unconfirmed')

    def test_draft_and_approved_exports(self):
        with test_directory() as tmp:
            root = Path(tmp)
            (root / 'GEN.sfm').write_text('\\id GEN\n\\c 1\n\\v 1 Example example.\n', encoding='utf-8')
            out = root / 'draft'
            report = build(root, out)
            self.assertEqual(report['word_tokens'], 2)
            self.assertEqual(report['candidate_word_forms'], 1)
            tree = ET.parse(out / 'DRAFT-candidates.lift')
            self.assertFalse(tree.findall('.//definition'))
            self.assertEqual(tree.find('.//example').get('source'), 'GEN 1:1')
            self.assertEqual(tree.find('.//example/form/text').text, 'Example example.')
            entries = json.loads((out / 'candidates.json').read_text(encoding='utf-8'))
            reviewed = root / 'reviewed.json'
            reviewed.write_text(json.dumps(entries), encoding='utf-8')
            with self.assertRaises(ValueError):
                export_reviewed(reviewed, root / 'release')
            entries[0].update(status='approved', definitions={'en': 'Synthetic test only', 'hi': 'केवल परीक्षण'}, reviewer='Test fixture')
            reviewed.write_text(json.dumps(entries), encoding='utf-8')
            self.assertEqual(export_reviewed(reviewed, root / 'release'), 1)
            self.assertEqual(ET.parse(root / 'release/zeme-dictionary.lift').find('.//definition/form').get('lang'), 'en')
            self.assertEqual(len(ET.parse(root / 'release/zeme-dictionary.lift').findall('.//definition/form')), 2)
            preview = root / 'app/dictionary.json'
            self.assertEqual(prepare(out, preview)['stage'], 'draft')
            self.assertEqual(prepare(out, preview, reviewed)['stage'], 'reviewed')
            entries[0]['definitions']['hi'] = ''
            reviewed.write_text(json.dumps(entries), encoding='utf-8')
            with self.assertRaises(ValueError):
                prepare(out, preview, reviewed)

    def test_duplicate_references_fail(self):
        with test_directory() as tmp:
            root = Path(tmp)
            (root / 'GEN.sfm').write_text('\\id GEN\n\\c 1\n\\v 1 A\n\\v 1 B', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Duplicate verse'):
                build(root, root / 'out')

    def test_concept_prompts_require_upstream_hindi_approval(self):
        with test_directory() as root:
            source = root / 'concept.xlf'
            source.write_text('''<xliff xmlns:sil="software.sil.org"><group id="domain">
                <sil:guid>domain-id</sil:guid>
                <trans-unit id="domain_Name" approved="yes"><source>Sky</source><target state="final">आकाश</target></trans-unit>
                <trans-unit id="domain_Abbr"><source>1.1</source><target state="needs-translation">1.1</target></trans-unit>
                <group id="domain_Qs"><group id="question">
                <trans-unit id="question_Q"><source>What is above?</source><target state="needs-translation">What is above?</target></trans-unit>
                </group></group></group></xliff>''', encoding='utf-8')
            rows = concepts(source)
            self.assertEqual(rows[0]['name']['hi'], 'आकाश')
            self.assertIsNone(rows[0]['prompts'][0]['question']['hi'])
            self.assertEqual(rows[0]['zeme_matches'], [])


if __name__ == '__main__':
    unittest.main()
