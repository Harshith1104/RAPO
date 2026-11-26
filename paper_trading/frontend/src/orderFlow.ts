import type {Account,Quote} from './api';

/** UI guidance only. The server remains authoritative for every check/fill. */
export function orderFlow(input:{
 account:Account|null; quote:Quote|null; symbol:string; isin?:string;
 side:string; quantity:number; acknowledged:boolean; busy:boolean;
 pending:boolean; now:number; authorized?:boolean;
}) {
 const {account,quote,symbol,isin,side,quantity,acknowledged,busy,pending,now}=input;
 const authorized=input.authorized===true;
 const reasons:string[]=[];
 const validQuantity=Number.isInteger(quantity)&&quantity>=1&&quantity<=1_000_000;
 const validPrice=!!quote&&Number.isSafeInteger(quote.price_paise)&&quote.price_paise>0;
 const matchingQuote=!!quote&&quote.symbol===symbol&&quote.isin===isin;
 const notional=validQuantity&&validPrice&&matchingQuote?quote!.price_paise*quantity:null;
 const fees=notional!==null&&account?.initialized?Math.ceil(notional*account.fee_bps/10000):null;
 const cashRequired=notional!==null&&fees!==null?(side==='BUY'?notional+fees:notional-fees):null;
 const age=quote?(now-Date.parse(quote.market_timestamp))/1000:Infinity;
 const receivedAge=quote?(now-Date.parse(quote.receive_timestamp))/1000:Infinity;
 if(busy)reasons.push('A request is in progress. Please wait.');
 if(!account?.initialized)reasons.push('Initialize a virtual INR account on Overview before trading.');
 if(pending){
  // Never refresh/reprice an uncertain order. An expired quote may belong to
  // an already committed fill; retry ONLY the frozen idempotent instruction.
  return {notional,fees,cashRequired,age,canSubmit:!busy&&!!account?.initialized,
   reasons:[...reasons,'An earlier order response is uncertain. Retry only that same idempotent instruction.']};
 }
 if(!validQuantity)reasons.push('Enter a whole-share quantity between 1 and 1,000,000.');
 if(authorized){
  if(!quote)reasons.push(`Waiting for an authenticated Upstox quote for ${symbol}; no synthetic fallback.`);
  else if(!matchingQuote)reasons.push('Provider instrument identity does not match.');
  else if(!validPrice||quote.source_type!=='LIVE_OR_DELAYED_AUTHORIZED'||!quote.eligible_for_paper)
   reasons.push(`Upstox reference is not eligible: ${quote.market_state??'unknown market status'}; stale, auction and disconnected quotes cannot fill.`);
  else if(!Number.isFinite(age)||!Number.isFinite(receivedAge)||age<0||receivedAge<0||age>30||receivedAge>30)
   reasons.push('Provider trade or receipt timestamp expired; wait for a genuine update.');
 }else if(!quote)reasons.push(`Generate a fresh synthetic quote for ${symbol} before submitting an order.`);
 else if(!matchingQuote)reasons.push('Quote does not match the selected instrument. Generate a fresh synthetic quote.');
 else if(!validPrice||quote.source_type!=='DEMO_SYNTHETIC'||!quote.eligible_for_demo)
  reasons.push('This quote is not eligible for synthetic trading. Generate a fresh synthetic quote.');
 else if(!Number.isFinite(age)||!Number.isFinite(receivedAge)||age<0||receivedAge<0)
  reasons.push('Quote timing is invalid. Generate a fresh synthetic quote.');
 else if(age>30||receivedAge>30)
  reasons.push('The synthetic quote has expired. Generate a fresh synthetic quote.');
 if(!acknowledged)reasons.push(authorized?'Confirm the LTP-based virtual-fill contract; it is not exchange execution.':'Tick the acknowledgment checkbox to confirm the synthetic-fill assumption.');
 if(account?.initialized&&cashRequired!==null){
  if(side==='BUY'&&cashRequired>account.available_paise)reasons.push('Insufficient available cash, including fees. Reduce quantity.');
  if(side==='SELL'&&quantity>(account.positions.find(p=>p.symbol===symbol)?.quantity??0))
   reasons.push(`Insufficient ${symbol} holdings. Reduce the sell quantity; naked short selling is disabled.`);
 }
 if(side!=='BUY'&&side!=='SELL')reasons.push('Choose BUY or SELL.');
 return {notional,fees,cashRequired,age,canSubmit:reasons.length===0,reasons};
}
