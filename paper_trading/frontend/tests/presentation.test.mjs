import test from 'node:test';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {createServer} from 'vite';
import {orderFlow} from '../src/orderFlow.ts';

// Exercise the real TSX components, not a duplicate renderer or source-text test.
const server=await createServer({configFile:false,root:fileURLToPath(new URL('..',import.meta.url)),server:{middlewareMode:true,hmr:false}});
const {OrderTicket,OrderConfirmation}=await server.ssrLoadModule('/src/ui/OrderViews.tsx');
const {HMMResearch,AllocationResearch,ForecastResearch,CovarianceResearch}=await server.ssrLoadModule('/src/ui/ResearchViews.tsx');
const {LivePrice}=await server.ssrLoadModule('/src/ui/primitives.tsx');
const {MarketTable}=await server.ssrLoadModule('/src/ui/MarketViews.tsx');
test.after(()=>server.close());
const html=(component,props)=>renderToStaticMarkup(React.createElement(component,props));
const now=Date.now();
const quote={id:'issued-server-reference',symbol:'RELIANCE',isin:'INE002A01018',price_paise:12345,market_timestamp:new Date(now).toISOString(),receive_timestamp:new Date(now).toISOString(),source_type:'DEMO_SYNTHETIC',eligible_for_demo:true,sequence:1};
const account={initialized:true,epoch:1,cash_paise:1_000_000,available_paise:1_000_000,fee_bps:10,positions:[]};
function props(patch={}){
 const p={symbol:'RELIANCE',mode:'SYNTHETIC_STREAM',quote,account,side:'BUY',quantity:5,ack:false,busy:false,locked:false,fresh:true,now,onSide(){},onQuantity(){},onAck(){},onReview(){},onRefresh(){},...patch};
 p.flow=orderFlow({account:p.account,quote:p.quote??null,symbol:p.symbol,isin:quote.isin,side:p.side,quantity:p.quantity,acknowledged:p.ack,busy:p.busy,pending:p.locked,now,authorized:p.mode==='AUTHORIZED_LIVE'});
 return p;
}
test('actual ticket renders integer-paise fees and explicit synthetic provenance',()=>{
 const result=html(OrderTicket,props());
 assert.match(result,/₹617\.25/);assert.match(result,/₹0\.62/);assert.match(result,/₹617\.87/);
 assert.match(result,/synthetic demo conditions/);assert.match(result,/aria-describedby="order-guidance"/);
 assert.match(result,/<button[^>]*disabled=""[^>]*>Review BUY/);
});
test('acknowledgment enables review, never a direct execution control',()=>{
 const result=html(OrderTicket,props({ack:true}));
 assert.match(result,/<button class="q-primary q-submit buy">Review BUY/);
 assert.doesNotMatch(result,/Place (virtual|synthetic) BUY/);
});
test('missing price is unavailable instead of a zero-price offer',()=>{
 const result=html(OrderTicket,props({quote:undefined,fresh:false}));
 assert.match(result,/Unavailable/);assert.match(result,/Waiting for a valid reference/);
 assert.match(result,/<button[^>]*disabled=""[^>]*>Review BUY/);
});
test('historical research ticket cannot grant execution permission',()=>{
 const result=html(OrderTicket,props({mode:'HISTORICAL_RESEARCH',ack:true}));
 assert.match(result,/Historical data is read-only/);
 assert.match(result,/<button[^>]*disabled=""[^>]*>Review BUY/);
});
test('sell ticket shows net proceeds and insufficient holdings explanation',()=>{
 const result=html(OrderTicket,props({side:'SELL',ack:true}));
 assert.match(result,/Net proceeds/);assert.match(result,/₹616\.63/);
 assert.match(result,/holdings/i);assert.match(result,/<button[^>]*disabled=""[^>]*>Review SELL/);
});
test('LivePrice displays exactly the received value without tweening',()=>{
 assert.match(html(LivePrice,{quote}),/₹123\.45/);
 assert.match(html(LivePrice,{}),/Unavailable/);
});
test('pending confirmation retains native modal semantics and locks cancellation',()=>{
 const result=html(OrderConfirmation,{review:{quote,quantity:5,side:'BUY',epoch:1},mode:'SYNTHETIC_STREAM',reviewAck:true,busy:true,pending:true,changed:false,expired:false,fresh:true,error:'',feesBps:10,onAck(){},onUpdate(){},onCancel(){},onPlace(){}});
 assert.match(result,/<dialog[^>]*aria-modal="true"[^>]*aria-labelledby="review-title"/);
 assert.match(result,/data-initial-focus="true" disabled="">Cancel/);
 assert.match(result,/same idempotent instruction/);
 assert.match(result,/No real brokerage order/);
});
test('HMM renderer preserves exact historical probabilities and negative gate',()=>{
 const model={model:'saved-v1',states:2,state_semantics:'Training-only variance ordering',parameters:[],records:[{information_through:'2023-12-28',forecast_session:'2023-12-29',filtered_0:.3,filtered_1:.7,entropy:.61}]};
 const result=html(HMMResearch,{hmm:{data:{models:[model],reason:'Incremental value not established.'}}});
 assert.match(result,/2-state Gaussian HMM/);assert.match(result,/30\.00%/);assert.match(result,/70\.00%/);
 assert.match(result,/Forward signal: ABSTAIN/);assert.match(result,/Not current live-market signals/);
 assert.match(result,/Training-only variance ordering/);
});
test('allocation preview remains theoretical and has no execution button',()=>{
 const result=html(AllocationResearch,{method:'minimum_variance',onMethod(){},allocation:{data:{date:'2023-12-29',sensitivity:'Sensitive to input estimation',diagnostics:{volatility:.01,cash:.1,effective_holdings:10,status:'optimal',constraint_violation:0},weights:[{symbol:'RELIANCE',weight:.09}]},provenance:{version:'v1'}}});
 assert.match(result,/Theoretical targets, not executable/);assert.match(result,/9\.00%/);
 assert.doesNotMatch(result,/<button/);assert.match(result,/not a promotion/);
});
test('saved forecasts and covariance keep daily units and source timestamps',()=>{
 assert.match(html(ForecastResearch,{forecasts:[{model:'historical_mean',expected_return:.001,mean_standard_error_IID_DIAGNOSTIC:.002,information_through:'2023-12-28'}]}),/2023-12-28/);
 assert.match(html(CovarianceResearch,{covariance:[{method:'sample',training_rows:126,condition_number:100,min_eigenvalue:1e-5}]}),/Daily squared-decimal-return units/);
});
test('stock navigation is a real link and unmatched search instruments stay absent',()=>{
 const result=html(MarketTable,{instruments:[{symbol:'ADANIPORTS'},{symbol:'RELIANCE'}],quotes:{},watch:[],mode:'AUTHORIZED_LIVE',query:'RELIANCE',choose(){},toggle(){},busy:false});
 assert.match(result,/href="\/stocks\/RELIANCE"/);assert.doesNotMatch(result,/ADANIPORTS/);
 assert.match(result,/No qualified quote/);assert.match(result,/Unavailable/);
});
