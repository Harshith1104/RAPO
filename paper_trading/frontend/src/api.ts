export type Instrument={symbol:string;isin:string;series:string;identity_as_of:string;source_name:string;quality:string};
export type Position={symbol:string;quantity:number;cost_paise:number;mark_paise:number|null;market_value_paise:number|null;unrealized_paise:number|null;mark_status:string};
export type Account={initialized:boolean;revision?:number;label?:string;epoch:number;initial_paise:number;cash_paise:number;reserved_paise:number;available_paise:number;fee_bps:number;positions:Position[];valuation_paise:number|null;current_market_value_paise?:number|null;valuation_status?:string;valuation_as_of?:string|null;missing_marks?:string[];realized_net_fees_paise:number|null;unrealized_paise:number|null;total_pnl_paise:number|null};
export type Quote={id:string;symbol:string;isin:string;source_type:string;source_name:string;market_timestamp:string;receive_timestamp:string;price_paise:number;freshness_seconds:number;eligible_for_demo:boolean;eligible_for_paper?:boolean;provider_timestamp?:string;market_state?:string;connection_status?:string;instrument_key?:string};
export type Order={id:string;epoch:number;symbol:string;side:string;quantity:number;status:string;reason:string|null;price_paise:number|null;fee_paise:number|null;quote_id:string;source_type:string;fill_assumption:string;created_at:string};
export type Ledger={orders:Order[];journal:{id:number;epoch:number;transaction_id:string;bucket:string;amount_paise:number;timestamp:string}[];order_events:{id:number;event:string;reserved_paise:number}[];resets:unknown[]};
export type Forecast={symbol:string;model:string;expected_return:number;mean_standard_error_IID_DIAGNOSTIC:number;observations:number;information_through:string;forecast_session:string;units:string};
export type Covariance={method:string;training_rows:number;condition_number:number;min_eigenvalue:number;information_through:string;decision_session:string};
export type Allocation={date:string;method:string;experimental:boolean;risk_model:string;weights:{symbol:string;weight:number}[];diagnostics:{status:string;volatility:number;effective_holdings:number;constraint_violation:number;cash:number;condition_number:number};sensitivity:string;order_conversion_enabled:boolean};
export type Envelope<T>={version:string;label:string;data:T;limitations:string[];provenance:Record<string,string>};
export class ApiError extends Error {code:string;status:number;constructor(message:string,code:string,status:number){super(message);this.code=code;this.status=status}}
export async function readApiResponse<T>(response:Response):Promise<T>{
 let result;
 try{result=await response.json()}catch{
  throw new ApiError(response.ok?'Local backend returned an invalid response. Reconnect before continuing.':`Local backend unavailable (HTTP ${response.status}). Start or reconnect the FastAPI service.`,'BACKEND_UNAVAILABLE',response.status);
 }
 if(result===null||typeof result!=='object')throw new ApiError('Local backend returned an invalid response. Reconnect before continuing.','INVALID_RESPONSE',response.status);
 if(!response.ok)throw new ApiError(result.error?.message??`Request failed (${response.status})`,result.error?.code??'REQUEST_FAILED',response.status);
 return result as T;
}
export async function api<T>(path:string,body?:unknown):Promise<T>{
 const response=await fetch(`/api/v1${path}`,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-B0-Local':'1'},body:JSON.stringify(body)});
 return readApiResponse<T>(response);
}
export const money=(p:number|null|undefined)=>p==null?'Unavailable':new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:2}).format(p/100);
export const pct=(v:number|undefined)=>v==null?'—':`${(v*100).toFixed(2)}%`;
