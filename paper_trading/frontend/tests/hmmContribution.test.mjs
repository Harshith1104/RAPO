import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../src/ui/HMMContribution.tsx',import.meta.url),'utf8');
test('contribution section reads sealed analysis without fitting or trades',()=>{
 assert.match(source,/fetch\(base/);assert.doesNotMatch(source,/method:\s*['"]POST|\/orders|upstox|Math\.random|WebSocket/);
 assert.match(source,/No fitting,orders or collection on page load/);
});
test('source labels and unsupported benefits remain explicit',()=>{
 for(const t of ['HISTORICAL EXPLORATORY','independent benefit not established','fully qualified historical PIT pairs','same matrix','not prediction accuracy','minimum-variance regularization anchor'])assert.ok(source.includes(t),t);
});
test('composition is compact and preserves five sealed views',()=>{
 assert.match(source,/createPortal/);assert.match(source,/Strategy comparison/);assert.match(source,/HMM regimes/);
 assert.match(source,/Full33-date table/);assert.match(source,/analysis_manifest_sha256/);
 const entry=readFileSync(new URL('../src/hmm-contribution-main.tsx',import.meta.url),'utf8');assert.match(entry,/import '.\/strategy-demo-main'/);
});
