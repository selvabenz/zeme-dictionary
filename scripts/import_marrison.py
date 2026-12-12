"""Create a licensed source subset from downloaded Lexibank CLDF tables."""
import argparse
import csv
import hashlib
from pathlib import Path
import shutil
from scripts.build_dictionary import write_json


def main(source: Path) -> None:
    out = Path('vendor/marrison')
    out.mkdir(parents=True, exist_ok=True)
    def rows(filename):
        with (source/filename).open(encoding='utf-8',newline='') as f:
            return list(csv.DictReader(f))
    parameters = {r['ID']:r for r in rows('cldf-parameters.csv')}
    records = [{**r,'concept':parameters[r['Parameter_ID']]['Name']}
               for r in rows('cldf-forms.csv') if r['Language_ID'] in {'Mzieme','Zeme'}]
    write_json(out/'records.json', records)
    write_json(out/'languages.json',[r for r in rows('cldf-languages.csv') if r['ID'] in {'Mzieme','Zeme'}])
    write_json(out/'provenance.json', {'repository':'https://github.com/lexibank/marrisonnaga',
        'commit':'cb0c20a05d1729852162b50d3563f8640f87eaab', 'retrieved':'2026-12-12',
        'license':'CC-BY-4.0','transformation':'Filter language IDs exactly Mzieme and Zeme; join English concept label by Parameter_ID; preserve all original row fields.',
        'input_sha256':{name:hashlib.sha256((source/name).read_bytes()).hexdigest()
                        for name in ['cldf-forms.csv','cldf-languages.csv','cldf-parameters.csv']}})
    for name in ['LICENSE','NOTES.md','TRANSCRIPTION.md','FORMS.md']:
        shutil.copyfile(source/name,out/name)
    shutil.copyfile(source/'cldf-sources.bib',out/'sources.bib')
    print(f'Imported {len(records)} source rows')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=Path('.local/research'))
    main(parser.parse_args().source)
