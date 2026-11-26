import test from 'node:test';
import assert from 'node:assert/strict';
import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {createServer} from 'vite';
import {fileURLToPath} from 'node:url';
const server=await createServer({configFile:false,root:fileURLToPath(new URL('..',import.meta.url)),server:{middlewareMode:true,hmr:false}});
const {AllocationDonut,Guards,percent,admittedPortfolio}=await server.ssrLoadModule('/src/ui/StrategyTerminal.tsx');
test.after(()=>server.close());
test('actual allocation SVG matches 100% artifact and retains cash',()=>{
 const weights=Object.fromEntries(Array.from({length:10},(_,i)=>['STOCK'+i,.09]));weights.CASH=.1;
 const html=renderToStaticMarkup(React.createElement(AllocationDonut,{weights,title:'S1 saved target'}));
 assert.match(html,/weights total 100.00%/);assert.match(html,/10.00%/);assert.match(html,/STOCK9/);
 assert.equal((html.match(/aria-pressed=/g)||[]).length,11);
});
test('missing metrics remain unavailable',()=>{assert.equal(percent(null),'Unavailable');assert.equal(percent(.1),'10.00%')});
test('guard panel explains outside holding without suggesting liquidation',()=>{
 const html=renderToStaticMarkup(React.createElement(Guards,{codes:['HOLDINGS_IDENTITY_OR_LONG_ONLY','EXECUTION_AUTHORITY_DISABLED']}));
 assert.match(html,/Review APOLLOHOSP account handling/);assert.match(html,/no automatic sale or reset/);
 assert.match(html,/Execution permission disabled/);
});
test('qualified NAV and marks are removed after quote expiry',()=>{
 const a={valuation_valid_until:'2026-11-02T04:00:30Z',valuation_qualified:true,valuation_paise:100,equity_paise:50,positions:[{mark_paise:5,market_value_paise:50,unrealized_paise:20,current_weight:.5}]};
 assert.equal(admittedPortfolio(a,Date.parse('2026-11-02T04:00:00Z')),a);
 const stale=admittedPortfolio(a,Date.parse('2026-11-02T04:00:30Z'));
 assert.equal(stale.valuation_paise,null);assert.equal(stale.positions[0].mark_paise,null);assert.equal(stale.positions[0].current_weight,null);
 assert.equal(a.valuation_paise,100);
});
