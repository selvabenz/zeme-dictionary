import unittest
from scripts.enrich_dictionary import analyse, ipa_from_segments, STATUS


class ResearchTests(unittest.TestCase):
    def test_ambiguous_source_segments_are_not_resolved(self):
        self.assertEqual(ipa_from_segments('k e + n a'), 'kena')
        self.assertIsNone(ipa_from_segments('ch/tɕʰ a'))
        self.assertIsNone(ipa_from_segments(''))

    def test_source_matches_remain_proposals_and_varieties_are_separate(self):
        entries=[{'id':'test-id','headword':'foo','frequency':1}]
        records=[{'Language_ID':lang,'Value':'foo','ID':lang+'-record','concept':'to test',
                  'Segments':'f o','Comment':''} for lang in ['Mzieme','Zeme']]
        config={'quarantined_records':[],'numerals':[],'compounds':[],'alternative_forms':[]}
        annotations,extra=analyse(entries,records,config,{'GEN 1:1':'foo'})
        self.assertEqual(len(annotations[0]['source_matches']),1)
        self.assertEqual(annotations[0]['source_matches'][0]['source_iso'],'nme')
        self.assertEqual(annotations[0]['grammar_suggestions'][0]['pos'],'Verb')
        self.assertEqual(annotations[0]['grammar_suggestions'][0]['status'],STATUS)
        self.assertEqual(annotations[0]['recordings'],[])
        self.assertEqual(extra,[])

    def test_conflicting_records_and_known_homographs_do_not_get_ipa(self):
        entries=[{'id':'test-id','headword':'foo','frequency':1}]
        row={'Language_ID':'Mzieme','Value':'foo','ID':'conflict','concept':'to test','Segments':'f o','Comment':''}
        config={'quarantined_records':[{'record_id':'conflict'}],'numerals':[],'compounds':[],'alternative_forms':[]}
        ann,_=analyse(entries,[row],config,{})
        self.assertEqual(ann[0]['pronunciation_suggestions'],[])
        config['quarantined_records']=[]
        config['blocked_surface_matches']=[{'word':'foo','reason':'Proper name, not source verb'}]
        ann,_=analyse(entries,[row],config,{})
        self.assertEqual(ann[0]['grammar_suggestions'],[])
        self.assertEqual(ann[0]['source_matches'],[])
        self.assertTrue(ann[0]['matching_conflicts'])


if __name__=='__main__':
    unittest.main()
