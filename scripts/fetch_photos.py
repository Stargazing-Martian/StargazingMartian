"""Download mission photos from the NASA Image and Video Library.

Usage: python3 scripts/fetch_photos.py (Pillow; Linux, macOS and Windows)

Writes resized copies to assets/photos/ and a manifest to data/photos.json.
images-assets.nasa.gov sends no CORS headers, so the WebGL panorama viewer
cannot load the originals directly; we host resized copies ourselves.
NASA images are public domain; credits come from each image's metadata.
"""
import json, urllib.request
from PIL import Image
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHOTO_DIR = ROOT / 'assets' / 'photos'
MANIFEST = ROOT / 'data' / 'photos.json'
CACHE = ROOT / '.cache' / 'photos'

FLAT_WIDTH = 2000
THUMB_WIDTH = 480

# Flat photos only. Panorama choices and verified source URLs live in
# panorama_sources.json and are built separately without guessed FOV metadata.
PHOTOS = {
    'perseverance': [],
    'curiosity': [('PIA16077', 'flat')],
    'opportunity': [],
    'spirit': [],
    'pathfinder': [('PIA01409', 'flat')],
    'viking-1': [('PIA03165', 'flat'), ('PIA00567', 'flat'), ('PIA00563', 'flat')],
    'viking-2': [('PIA09509', 'flat'), ('PIA00573', 'flat'), ('PIA00568', 'flat')],
    'phoenix': [],
    'insight': [('PIA23203', 'flat'), ('PIA22871', 'flat')],
    'schiaparelli': [('PIA21132', 'flat')],
    'deep-space-2': [('KSC-98pc1648', 'flat', 'Deep Space 2 probes on Mars Polar Lander before launch (1998)')],
}


def get_json(url):
    with urllib.request.urlopen(url, timeout=60) as response:
        return json.load(response)


def resize(source, target, width):
    """Shrink to `width` (never enlarge) and save as JPEG."""
    with Image.open(source) as image:
        image.thumbnail((width, image.height), Image.Resampling.LANCZOS)
        image.convert('RGB').save(target, quality=90)
        return image.size



def main():
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for mission, photos in PHOTOS.items():
        manifest[mission] = []
        for nasa_id, kind, *title in photos:
            meta = get_json(f'https://images-assets.nasa.gov/image/{nasa_id}/metadata.json')
            original = CACHE / f'{nasa_id}.jpg'
            if not original.exists():
                print('downloading', nasa_id)
                urllib.request.urlretrieve(
                    f'https://images-assets.nasa.gov/image/{nasa_id}/{nasa_id}~orig.jpg', original)
            width, height = resize(original, PHOTO_DIR / f'{nasa_id}.jpg',
                                   FLAT_WIDTH)
            resize(original, PHOTO_DIR / f'{nasa_id}-thumb.jpg', THUMB_WIDTH)
            entry = {
                'id': nasa_id,
                'type': kind,
                'title': title[0] if title else meta.get('AVAIL:Title') or nasa_id,
                'credit': meta.get('AVAIL:SecondaryCreator') or meta.get('AVAIL:Photographer') or 'NASA',
                'src': f'assets/photos/{nasa_id}.jpg',
                'thumb': f'assets/photos/{nasa_id}-thumb.jpg',
                'source': f'https://images.nasa.gov/details/{nasa_id}',
            }
            manifest[mission].append(entry)
            print(f'{mission}: {nasa_id} {kind} {width}x{height}')
    from build_panoramas import main as build_panoramas
    build_panoramas(manifest)


if __name__ == '__main__':
    main()
