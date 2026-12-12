"""Create a manageable first review batch and an offline FLEx concept package."""
import json
from pathlib import Path
import zipfile
from scripts.build_dictionary import lift, write_json


def prepare() -> None:
    bundle = json.loads(Path('data/draft/dictionary.json').read_text(encoding='utf-8'))
    first = sorted(bundle['entries'], key=lambda e: (-e['frequency'], e['headword']))[:100]
    out = Path('data/review')
    out.mkdir(exist_ok=True, parents=True)
    write_json(out / 'first-100-candidates.json', first)
    lift(first, out / 'first-100-candidates.lift', draft=True, verses=bundle['verses'])
    archive = Path('build/release/zeme-review-materials.zip')
    archive.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as package:
        for path in [out / 'first-100-candidates.json', out / 'first-100-candidates.lift',
                     out / 'flex-concepts-en-hi.json', Path('vendor/flex/SemanticDomains.hi-IN.xlf'),
                     Path('vendor/flex/LICENSE'), Path('vendor/flex/README.md')]:
            package.write(path, str(path))
    print(f'Prepared {len(first)} candidate entries and {archive}')


if __name__ == '__main__':
    prepare()
