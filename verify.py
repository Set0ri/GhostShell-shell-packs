"""Verify the catalog and optionally the downloaded release assets."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parent
release = Path(sys.argv[1]) if len(sys.argv) > 1 else None
active = json.loads((root / 'registry.json').read_text())
retired = json.loads((root / 'archive/registry.json').read_text())
reviews = json.loads((root / 'review.json').read_text())
assert len(active['shells']) == active['count']
assert len(retired['shells']) == retired['count']
assert len({r['slug'] for r in reviews}) == len(reviews)
assert {r['slug'] for r in reviews if r['source'] == 'download'} == {r['slug'] for r in active['shells']}
seen = set()
checked = 0
for item in active['shells'] + retired['shells']:
    slug = item['slug']
    assert slug not in seen and slug.replace('_', '').isalnum(), slug
    seen.add(slug)
    assert item['zipFile'] == 'zips/' + slug + '.zip'
    assert item['downloadUrl'].endswith('/' + slug + '.zip')
    path = root / item['zipFile']
    if '/releases/download/' in item['downloadUrl']:
        if release is None:
            continue
        path = release / path.name
    assert path.stat().st_size == item['sizeBytes'], slug
    sha = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            sha.update(block)
    assert sha.hexdigest() == item['sha256'], slug
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None, slug
        assert json.loads(z.read('manifest.json'))['slug'] == slug
        if item in active['shells']:
            assert {'idle.gif', 'walk.gif', 'run.gif'} <= set(z.namelist()), slug
    checked += 1
print(f'Checked {checked} of {len(seen)} ZIPs including the archive.')
if not release:
    print('Pass the directory of downloaded release assets to include HD files.')
