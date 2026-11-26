import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../src/ui/CoverageResearch.tsx',import.meta.url),'utf8');
test('B4.6 uses only stored GET evidence',()=>{assert.match(source,/api<Evidence>\('\/research\/coverage'\)/);assert.doesNotMatch(source,/\/orders|method:\s*['"]POST|Math.random/)});
test('qualification filter and empty/error states are accessible',()=>{for(const s of ['Filter qualification by symbol','role="status"','role="alert"','No matching instrument','scope="row"'])assert.ok(source.includes(s))});
test('raw history is not advertised as alpha or approved recording',()=>{for(const s of ['not qualified','not adjustment-certified','data.preview.status','No qualified real-input preview','OFF / NOT ELIGIBLE','No brokerage order placement'])assert.ok(source.includes(s))});
