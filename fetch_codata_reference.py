"""Explicit acquisition of original CODATA bytes; never runs on import."""
from pathlib import Path
from urllib.request import Request, urlopen
from codata_catalog import SOURCE, parse_catalog
from resource_catalog import CODATA2022_CANDIDATE_SHA256

def acquire(destination: Path):
    request = Request(SOURCE, headers={'User-Agent': 'LASERSTONE/1.0 scientific reference acquisition', 'Accept': 'text/plain'})
    with urlopen(request, timeout=30) as response:
        if response.geturl() != SOURCE:
            raise ValueError('Unexpected reference redirect')
        raw = response.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024:
        raise ValueError("Unexpected reference size")
    records, digest = parse_catalog(raw)
    if digest != CODATA2022_CANDIDATE_SHA256:
        raise ValueError('Reference differs from recorded CODATA-2022 candidate; review required')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("xb") as stream:
        stream.write(raw)
    print(f"Validated {len(records)} records; SHA256={digest}")
    return digest

if __name__ == "__main__":
    acquire(Path(__file__).resolve().parent / "reference_data" / "codata2022_original.txt")
