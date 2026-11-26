import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const ui=readFileSync(new URL('../src/ui/LiveStrategies.tsx',import.meta.url),'utf8');
test('shadow view preserves source and execution boundaries',()=>{
 for(const text of ['SHADOW_ONLY','synthetic-stream prices never supply strategy inputs','NOT_ESTIMABLE','recorder OFF','candidate 9 inactive','No proposed BUY/SELL instructions'])assert.ok(ui.includes(text),text);
 assert.doesNotMatch(ui,/\/orders|\/execute|\/collect|new WebSocket|setInterval/);
});
test('only explicit evaluation posts, retries retain request id',()=>{
 assert.match(ui,/onClick=\{evaluate\}/);assert.match(ui,/retry\?\?crypto.randomUUID/);
 assert.match(ui,/request_id:key/);assert.match(ui,/Saved decisions retain their original timestamps/);
 assert.doesNotMatch(ui,/useEffect\(\(\)=>\{evaluate/);
});
test('all five required panels and unavailable quantities are explicit',()=>{
 for(const name of ['Signal Monitor','HMM Regime','Portfolio Targets','Paper Trade Preview','Strategy Monitoring'])assert.ok(ui.includes(name));
 for(const text of ['No qualified current HMM state','No qualified mean vector or covariance','BLOCKED_MISSING_FEATURE_HISTORY'])assert.ok(ui.includes(text));
});
test('entry composes actual terminal with existing navigation',()=>{
 const entry=readFileSync(new URL('../src/live-strategies-main.tsx',import.meta.url),'utf8');
 assert.match(entry,/import '.\/b46-main'/);assert.match(entry,/navigation.splice/);assert.match(ui,/createPortal/);
 assert.doesNotMatch(entry,/strategy-demo-main|hmm-contribution-main/);
});
