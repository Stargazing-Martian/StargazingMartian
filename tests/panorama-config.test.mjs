import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {panoramaTileSource} from '../src/ui/panorama-config.js';
const sources=JSON.parse(await readFile(new URL('../scripts/panorama_sources.json',import.meta.url)));
test('six missions replace every previous pano ID with a documented NASA full-circle mosaic',()=>{
 const old=new Set(['PIA24264','PIA26369','PIA24422','PIA20332','PIA16029','PIA11754','PIA16122','PIA11746','PIA16440','PIA00662','PIA13804']);
 assert.equal(new Set(sources.map(p=>p.mission)).size,6);
 for(const p of sources){assert.ok(!old.has(p.id));assert.ok(new URL(p.source).hostname.endsWith('nasa.gov'));assert.ok(p.capture);assert.ok(p.processing);assert.ok(p.width>=6000);}
});
test('static tiled sources preserve native resolution and the GitHub Pages prefix',()=>{
 const p={viewer:'tiled-mosaic',haov:360,width:29163,height:7891,tileSize:512,tileRoot:'assets/panoramas/PIA24626',levels:[{level:0,width:1823,height:493,extension:'jpg'},{level:1,width:29163,height:7891,extension:'webp'}]};
 const s=panoramaTileSource(p,'https://stargazing-martian.github.io/StargazingMartian/');
 assert.equal(s.width,29163);assert.equal(s.height,7891);
 assert.equal(s.getLevelScale(1),1);
 assert.equal(s.getTileUrl(1,56,15),'https://stargazing-martian.github.io/StargazingMartian/assets/panoramas/PIA24626/1/56-15.webp');
 assert.throws(()=>panoramaTileSource({...p,levels:p.levels.slice(0,1)},'https://example.com/'),/Native-resolution/);
 assert.throws(()=>panoramaTileSource({...p,haov:180},'https://example.com/'),/Unsupported/);
});
