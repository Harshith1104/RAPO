import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../src/ui/ProspectiveResearch.tsx',import.meta.url),'utf8');
test('prospective view only reads stored evidence',()=>{assert.match(source,/api<Status>\('\/research\/prospective\/status'\)/);assert.match(source,/limit=10/);assert.doesNotMatch(source,/\/orders|method:\s*['"]POST|Math.random/)});
test('genuine evidence and historical research remain distinct',()=>{for(const s of ['No genuine future predictions','Historical exploratory','Not estimable','Financial P&amp;L: unavailable','Source publication times are unknown','this view cannot activate recording'])assert.ok(source.includes(s))});
test('scoped exclusion and recovery states stay accessible',()=>{for(const s of ['role="alert"','role="status"','aria-busy','scope="row"','No replacement observations','Instrument exclusions'])assert.ok(source.includes(s))});
