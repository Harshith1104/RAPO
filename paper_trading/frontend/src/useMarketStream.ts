import {useEffect,useState} from 'react';
import type {Account} from './api';
import {streamSnapshot,type Mode,type StreamQuote} from './marketState';
import type {InstrumentStatus} from './instrumentStatus';

export function useMarketStream(mode:Mode,symbols:string[],onAccount:(a:Account)=>void){
 const [quotes,setQuotes]=useState<Record<string,StreamQuote>>({}),[status,setStatus]=useState('CONNECTING');
 const [visible,setVisible]=useState(!document.hidden);
 const [retry,setRetry]=useState(0);
 const [instrumentStatuses,setInstrumentStatuses]=useState<Record<string,InstrumentStatus>>({});
 const [provider,setProvider]=useState<{status:string;market_state:string;permissions:string;error?:string}|null>(null);
 useEffect(()=>{const visibility=()=>setVisible(!document.hidden);document.addEventListener('visibilitychange',visibility);return()=>document.removeEventListener('visibilitychange',visibility)},[]);
 const key=symbols.join(',');
 useEffect(()=>{
  setQuotes({});setInstrumentStatuses({});if(!visible||mode==='HISTORICAL_RESEARCH'||!key){setStatus(mode==='HISTORICAL_RESEARCH'?'HISTORICAL · READ ONLY':'PAUSED');return}
  let active=true,socket:WebSocket|undefined,timer:ReturnType<typeof setTimeout>|undefined,delay=1000;
  function open(){if(!active)return;setStatus('CONNECTING');socket=new WebSocket(`${location.protocol==='https:'?'wss':'ws'}://${location.host}/api/v2/stream`);
   socket.onopen=()=>{delay=1000;socket!.send(JSON.stringify({mode,symbols:key.split(',')}));setStatus('CONNECTED')};
   socket.onmessage=event=>{try{const frame=JSON.parse(event.data);if(!active||frame.mode!==mode)return;
    setQuotes(old=>streamSnapshot(mode,old,frame.quotes,frame.provider?.connection_generation));setProvider(frame.provider);
    setInstrumentStatuses(mode==='AUTHORIZED_LIVE'?frame.instrument_statuses??{}:{});
    if(frame.account?.initialized)onAccount(frame.account);
    setStatus(mode==='AUTHORIZED_LIVE'?frame.provider.status:'CONNECTED');
   }catch{setStatus('INVALID FRAME')}};
   socket.onclose=()=>{if(active){setStatus('DISCONNECTED · reconnecting');if(mode==='AUTHORIZED_LIVE')setQuotes(old=>Object.fromEntries(Object.entries(old).map(([s,q])=>[s,{...q,eligible_for_paper:false,connection_status:'DISCONNECTED'}])));timer=setTimeout(open,delay);delay=Math.min(delay*2,15000)}};
   socket.onerror=()=>socket?.close();
  }
  open();return()=>{active=false;clearTimeout(timer);socket?.close()};
 },[mode,key,visible,onAccount,retry]);
 return {quotes,status,provider,instrumentStatuses,reconnect:()=>setRetry(n=>n+1)};
}
