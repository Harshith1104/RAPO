import test from 'node:test';
import assert from 'node:assert/strict';
import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {createServer} from 'vite';
import {fileURLToPath} from 'node:url';
import {readFileSync} from 'node:fs';
const server=await createServer({configFile:false,root:fileURLToPath(new URL('..',import.meta.url)),server:{middlewareMode:true,hmr:false}});
const {LossComparison,ReadinessList,statusLabel}=await server.ssrLoadModule('/src/ui/StrategyTerminal.tsx');
test.after(()=>server.close());
test('readiness transitions visibly distinguish verified and pending evidence',()=>{
 const html=renderToStaticMarkup(React.createElement(ReadinessList,{items:[{name:'Frozen bundle',status:'RESOLVED_BY_IMPLEMENTATION',detail:'Loader checked'},{name:'Fresh mark',status:'BLOCKED_PENDING_EXTERNAL_SOURCE',detail:'Explicit source needed'}]}));
 assert.match(html,/st-verified/);assert.match(html,/Verified/);assert.match(html,/needs external source/);
 assert.equal(statusLabel('BLOCKED_PENDING_SESSION'),'needs session');
});
test('MSE precision exposes genuine recorded differences and identical variants',()=>{
 const evidence=JSON.parse(readFileSync(new URL('../../../outputs/rama_live_completion/v1/rama_x_metric_validation.json',import.meta.url)));
 const html=renderToStaticMarkup(React.createElement(LossComparison,{rows:evidence.rows}));
 assert.match(html,/2.125121423610e-4/);assert.match(html,/identical recorded daily losses/);
 assert.match(html,/720 equally weighted dates/);assert.match(html,/bp²/);
 const b4=evidence.rows.find(x=>x.model==='B4'),x4=evidence.rows.find(x=>x.model==='X4');
 assert.notEqual(b4.mse,x4.mse);assert.ok(x4.paired_delta_bp_squared>0);
});
test('new UI actions only request read-only readiness, never order submission',()=>{
 const src=readFileSync(new URL('../src/ui/StrategyTerminal.tsx',import.meta.url),'utf8');
 assert.match(src,/strategy-readiness\/check/);assert.match(src,/strategy-readiness\/preview/);
 assert.doesNotMatch(src,/request[^\n]*['"]orders/);assert.doesNotMatch(src,/setInterval/);
 assert.match(src,/selected_policy:null/);assert.match(src,/No policy|none selected/);
});
