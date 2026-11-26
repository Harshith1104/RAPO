import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../src/ui/RamaResearch.tsx',import.meta.url),'utf8');
test('RAMA-X is a read-only evidence consumer, not an order converter',()=>{
 assert.match(source,/\/research\/rama-x/);
 assert.doesNotMatch(source,/\/orders|submitOrder|acknowledge_authorized|method:\s*['"]POST/);
});
test('research UI distinguishes unsupported financial metrics and historical regimes',()=>{
 assert.match(source,/Net return, Sharpe, drawdown and costs: not estimable/);
 assert.match(source,/Archived research, not a current market regime/);
 assert.match(source,/No candidate frozen, no shadow account created/);
});
test('comparison data remains sortable and uncertainty is explicitly exposed',()=>{
 assert.match(source,/aria-sort/);assert.match(source,/95% block interval/);assert.match(source,/Holm correction/);
});
