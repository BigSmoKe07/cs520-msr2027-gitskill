"""Download and verify the RQ1 input tables using Python and curl."""

import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def download(item):
    destination = ROOT / 'data/raw' / Path(item['path']).relative_to('data')
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and destination.stat().st_size == item['size']:
        if sha256(destination) == item['sha256']:
            print(f"Verified existing: {destination.relative_to(ROOT)}", flush=True)
            return
    partial = destination.with_suffix('.parquet.part')
    url = f"https://huggingface.co/datasets/{MANIFEST['dataset']}/resolve/{MANIFEST['revision']}/{item['path']}?download=true"
    subprocess.run([
        'curl', '--fail', '--location', '--silent', '--show-error',
        '--retry', '5', '--continue-at', '-', '--output', str(partial), url,
    ], check=True)
    if partial.stat().st_size != item['size'] or sha256(partial) != item['sha256']:
        raise RuntimeError(f"Size or checksum mismatch: {partial}")
    partial.replace(destination)
    print(f"Downloaded and verified: {destination.relative_to(ROOT)}", flush=True)


if __name__ == '__main__':
    MANIFEST = json.loads((ROOT / 'data/download_manifest.json').read_text())
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(download, MANIFEST['files']))
    print('All 32 Parquet files are ready.', flush=True)
