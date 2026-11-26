import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {pct,money,escape} from '../src/paper-strategy-bridge.js';
test('display preserves missing values and paise units',()=>{
 assert.equal(pct(null),'Unavailable');assert.equal(money(12345),'₹123.45');assert.equal(pct(.09),'9.000%');
});
test('evidence text is escaped',()=>assert.equal(escape('<script>"&'),'&lt;script&gt;&quot;&amp;'));
test('addon has only explicit preview POST and no order/activation/timer loop',()=>{
 const source=readFileSync(new URL('../src/paper-strategy-bridge.js',import.meta.url),'utf8');
 assert(!/\/api\/v[12]\/orders|setInterval\(|setTimeout\(|new WebSocket/.test(source));
 assert(source.includes("get('/api/v2/paper-strategy-bridge/preview'"));
});
