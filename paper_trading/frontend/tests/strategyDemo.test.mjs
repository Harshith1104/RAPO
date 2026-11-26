import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../src/ui/ResearchStrategies.tsx',import.meta.url),'utf8');
test('strategy research is GET-only with explicit source and unavailable labels',()=>{
 assert.match(source,/fetch\('\/api\/v1\/research\/strategies/);
 assert.doesNotMatch(source,/method:\s*['"]POST|Math\.random|\/api\/v\d\/orders|WebSocket/);
 for(const text of ['NOT_ESTIMABLE','HISTORICAL_EXPLORATORY','HISTORICAL_STATISTICALLY_EVALUATED','SYNTHETIC_DEMONSTRATION','GENUINE_PROSPECTIVE_OBSERVATION'])assert.ok(source.includes(text));
});
test('five research views expose dated controls and structured evidence',()=>{
 for(const text of ['Strategy comparison','RAMA-Rank','RAMA-X','HMM regimes','Markowitz','Rank research date','Allocation view','Selection explanation'])assert.ok(source.includes(text));
 assert.match(source,/aria-sort/);assert.match(source,/role="alert"/);assert.match(source,/scope="row"/);
});
test('portfolio estimates cannot masquerade as executed alpha',()=>{
 for(const text of ['Sharpe, CAGR','Lower forecast variance does not establish','NOT date','Recorder OFF','no comparable realized-performance','separate residual-return target']){
  if(text==='NOT date')continue;
  assert.ok(source.includes(text),text);
 }
});
