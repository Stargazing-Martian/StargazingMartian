"""Catalogue completeness and pixel fidelity of published NASA panoramas."""
import json
import math
from pathlib import Path
import unittest
from PIL import Image, ImageChops
ROOT=Path(__file__).resolve().parents[1]
Image.MAX_IMAGE_PIXELS=300_000_000

class PanoramaTests(unittest.TestCase):
 def test_catalogue_and_every_published_tile_exist(self):
  photos=json.loads((ROOT/'data/photos.json').read_text())
  specs=json.loads((ROOT/'scripts/panorama_sources.json').read_text())
  for spec in specs:
   p=next(p for p in photos[spec['mission']] if p['type']=='pano')
   self.assertEqual(p['id'],spec['id']);self.assertNotIn('vaov',p)
   self.assertEqual((p['width'],p['height']),(spec['width'],spec['height']))
   self.assertEqual(p['levels'][-1]['extension'],'webp')
   for level in p['levels']:
    for y in range(math.ceil(level['height']/p['tileSize'])):
     for x in range(math.ceil(level['width']/p['tileSize'])):
      tile=ROOT/p['tileRoot']/str(level['level'])/f"{x}-{y}.{level['extension']}"
      self.assertTrue(tile.is_file(),str(tile));self.assertGreater(tile.stat().st_size,0)

 def test_native_crops_exactly_preserve_nasa_decoded_pixels(self):
  cache=ROOT/'.cache/panorama-review'
  if not cache.exists():self.skipTest('Original NASA downloads are an optional ignored build cache')
  specs=json.loads((ROOT/'scripts/panorama_sources.json').read_text())
  for spec in specs:
   source=cache/(spec['id']+('-full.jpg' if spec['id']=='PIA24626' else '.jpg'))
   if not source.exists():self.skipTest('Original NASA download absent')
   p=json.loads((ROOT/f"assets/panoramas/{spec['id']}/manifest.json").read_text())
   level=p['levels'][-1]
   with Image.open(source) as image:
    cols=math.ceil(image.width/512);rows=math.ceil(image.height/512)
    for x,y in [(0,0),(cols//2,rows//2),(cols-1,rows-1)]:
     with Image.open(ROOT/p['tileRoot']/str(level['level'])/f'{x}-{y}.webp') as tile:
      expected=image.crop((x*512,y*512,min(image.width,(x+1)*512),min(image.height,(y+1)*512))).convert('RGB')
      self.assertIsNone(ImageChops.difference(expected,tile.convert('RGB')).getbbox(),spec['id'])

if __name__=='__main__':unittest.main()
