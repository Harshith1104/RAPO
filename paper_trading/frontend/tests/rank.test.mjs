import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../src/ui/RankResearch.tsx',import.meta.url),'utf8');
test('RAMA-Rank is GET-only stored evidence without synthetic fallback',()=>{
 assert.match(source,/api<Evidence>\('\/research\/rama-rank'\)/);
 assert.doesNotMatch(source,/Math\.random|\/orders|method:\s*['"]POST/);
 assert.match(source,/No replacement data is shown/);
});
test('research labels separate score uncertainty and executable returns',()=>{
 for(const text of ['archived model scores','rank-error SD','not estimable','never converted to orders','Prospective observations'])assert.ok(source.includes(text));
});
test('historical selection and accessible sorting remain explicit',()=>{
 assert.match(source,/Historical decision date/);assert.match(source,/aria-sort/);assert.match(source,/scope="row"/);
 assert.match(source,/setSort/);assert.match(source,/setDate/);assert.match(source,/role="alert"/);
});
