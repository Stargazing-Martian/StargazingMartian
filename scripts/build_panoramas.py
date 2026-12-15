"""Build native-resolution 360-degree NASA mosaics for static hosting.

python3 scripts/build_panoramas.py (requires Pillow)
Native tiles are lossless WebP crops of the NASA JPEG's decoded pixels.
Smaller JPEG pyramid levels are previews only; no native pixels are dropped.
No reprojection, horizon/FOV guessing, synthetic sky, recoloring or gap fill.
"""
import hashlib
import json
import math
from pathlib import Path
import urllib.request
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'scripts/panorama_sources.json'
CACHE = ROOT / '.cache/panorama-review'
OUT = ROOT / 'assets/panoramas'
TILE = 512
# Known, dimension-checked NASA mosaics; retain a finite decoder limit.
Image.MAX_IMAGE_PIXELS = 300_000_000


def build(spec):
    CACHE.mkdir(parents=True, exist_ok=True)
    source = CACHE / (spec['id'] + ('-full.jpg' if spec['id'] == 'PIA24626' else '.jpg'))
    if not source.exists():
        urllib.request.urlretrieve(spec['imageUrl'], source)
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    previous = OUT / spec['id'] / 'manifest.json'
    if previous.exists() and json.loads(previous.read_text()).get('sourceSha256') != digest:
        raise ValueError(f"{spec['id']}: source changed; rebuild its generated asset directory before publishing")
    with Image.open(source) as image:
        if image.size != (spec['width'], spec['height']):
            raise ValueError(f"{spec['id']}: wrong source dimensions {image.size}; refusing a preview or different variant")
        target = OUT / spec['id']
        target.mkdir(parents=True, exist_ok=True)
        widths = [image.width]
        while widths[-1] > 2048:
            widths.append(math.ceil(widths[-1] / 2))
        levels = []
        for level, width in enumerate(reversed(widths)):
            height = round(image.height * width / image.width)
            native = width == image.width
            ext = 'webp' if native else 'jpg'
            folder = target / str(level)
            folder.mkdir(exist_ok=True)
            complete = all((folder / f'{x}-{y}.{ext}').is_file()
                           for y in range(math.ceil(height / TILE)) for x in range(math.ceil(width / TILE)))
            if complete:
                levels.append({'level': level, 'width': width, 'height': height, 'extension': ext})
                continue
            scaled = image if native else image.resize((width, height), Image.Resampling.LANCZOS)
            for y in range(math.ceil(height / TILE)):
                for x in range(math.ceil(width / TILE)):
                    file = folder / f'{x}-{y}.{ext}'
                    if not file.exists():
                        tile = scaled.crop((x*TILE, y*TILE, min(width,(x+1)*TILE), min(height,(y+1)*TILE)))
                        tile.save(file, **({'lossless': True, 'quality': 100, 'method': 4} if native else {'quality': 90, 'subsampling': 0}))
            if not native:
                scaled.close()
            levels.append({'level': level, 'width': width, 'height': height, 'extension': ext})
        if not (target / 'preview.jpg').exists() or not (target / 'thumb.jpg').exists():
            preview = image.copy()
            preview.thumbnail((2048, 2048), Image.Resampling.LANCZOS)
            preview.save(target / 'preview.jpg', quality=90)
            preview.thumbnail((480, 480), Image.Resampling.LANCZOS)
            preview.save(target / 'thumb.jpg', quality=90)
    result = {**spec, 'type': 'pano', 'haov': 360, 'projection': 'published-mosaic',
              'viewer': 'tiled-mosaic', 'tileSize': TILE, 'levels': levels,
              'tileRoot': target.relative_to(ROOT).as_posix(),
              'src': (target / 'preview.jpg').relative_to(ROOT).as_posix(),
              'thumb': (target / 'thumb.jpg').relative_to(ROOT).as_posix(),
              'sourceSha256': digest,
              'nativeTiles': 'lossless WebP crops of decoded NASA JPEG; unchanged source projection and gaps'}
    (target / 'manifest.json').write_text(json.dumps(result, indent=2) + '\n')
    print(spec['mission'], spec['id'], spec['width'], 'x', spec['height'], flush=True)
    return result


def main(photos=None):
    manifest = ROOT / 'data/photos.json'
    if photos is None:
        photos = json.loads(manifest.read_text())
    # Keep flat photos and replace the entire old pano selection. Commit the
    # catalogue only after every source has built successfully.
    for mission, entries in photos.items():
        photos[mission] = [p for p in entries if p['type'] != 'pano']
    for spec in json.loads(SOURCES.read_text()):
        entry = build(spec)
        photos[spec['mission']].insert(0, entry)
    manifest.write_text(json.dumps(photos, ensure_ascii=False, indent=1) + '\n')


if __name__ == '__main__':
    main()
