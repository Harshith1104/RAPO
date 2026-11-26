import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../src/ui/CurrentMarkowitz.tsx',import.meta.url),'utf8');
test('current qualification reads saved admitted Rank with separate blocked portfolios',()=>{
 for(const text of ['ADMITTED_SAVED_CURRENT_RANK','No optimizer fallback','NOT_ESTIMABLE','BLOCKED_NO_S2_TARGET','recorder OFF'])assert.ok(source.includes(text),text);
 assert.match(source,/fetch\('\/api\/v2\/live-markowitz'\)/);assert.doesNotMatch(source,/method:\s*['"]POST|\/execute|new WebSocket|setInterval|Math\.random/);
});
test('calibration and covariance cannot be hidden behind a current ranking',()=>{
 for(const text of ['Expected-return calibration','Covariance history admission','shortfall','synchronous_rows','600','current mean-map applicability'])assert.ok(source.includes(text),text);
});
test('actual workspace composition and all five panels preserved',()=>{
 const entry=readFileSync(new URL('../src/live-markowitz-main.tsx',import.meta.url),'utf8');assert.match(entry,/import '.\/b46-main'/);
 for(const text of ['Signal Monitor','HMM Regime','Portfolio Targets','Paper Trade Preview','Strategy Monitoring'])assert.ok(source.includes(text));
 assert.match(source,/createPortal/);assert.doesNotMatch(entry,/strategy-demo-main/);
});
