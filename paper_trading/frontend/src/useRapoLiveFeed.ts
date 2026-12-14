import {useCallback, useEffect, useMemo, useRef, useState} from 'react';

export type RapoLiveQuote={symbol:string;price:number;price_paise:number;change_percent:number|null;last_trade_at:string;provider_timestamp:string;instrument_key:string;freshness:'LIVE'|'LAST_TRADE';age_seconds:number;market_state:string;source?:string};
export type IntradayBar={timestamp:string;open:number;high:number;low:number;close:number;volume:number|null};
export type LiveStatus={connection:string;exchange_status:string|null;market_state:string;feed_age_seconds:number|null;reconnects:number;mode:string;checked_at?:string;message?:string};
type Snapshot={status:string;message?:string;checked_at?:string;market_state?:string;exchange_status?:string|null;seed_source?:string;quotes:Record<string,Omit<RapoLiveQuote,'symbol'|'source'|'market_state'> & {market_state?:string}>;omitted_symbols?:string[]};

const emptyStatus:LiveStatus={connection:'CONNECTING',exchange_status:null,market_state:'UNKNOWN',feed_age_seconds:null,reconnects:0,mode:'live'};

function useLatestQuotes(previous:Record<string,RapoLiveQuote>, incoming:Record<string,RapoLiveQuote>) {
  const next={...previous};
  for (const [symbol,quote] of Object.entries(incoming)) {
    const stamp=Date.parse(quote.last_trade_at),old=next[symbol];
    if (!Number.isFinite(stamp)||stamp>Date.now()+2000||!Number.isSafeInteger(quote.price_paise)||quote.price_paise<=0) continue;
    if (!old||stamp>=Date.parse(old.last_trade_at)) next[symbol]=quote;
  }
  return next;
}

export function useRapoLiveFeed({enabled,chartSymbol,interval,watch,holdings}:{enabled:boolean;chartSymbol:string;interval:1|5|15|30;watch:string[];holdings:string[]}) {
  const [quotes,setQuotes]=useState<Record<string,RapoLiveQuote>>({});
  const [bars,setBars]=useState<IntradayBar[]>([]);
  const [seedSource,setSeedSource]=useState('');
  const [status,setStatus]=useState<LiveStatus>(emptyStatus);
  const socketRef=useRef<WebSocket|null>(null);
  const request=useMemo(()=>({type:'subscribe',chart_symbol:chartSymbol,interval,
    symbols:[...new Set([...holdings,...watch,chartSymbol,'NIFTY 50'])]}),[chartSymbol,interval,watch.join(','),holdings.join(',')]);
  const requestRef=useRef(request);
  requestRef.current=request;

  const applySnapshot=useCallback((data:Snapshot)=>{
    const next:Record<string,RapoLiveQuote>={};
    for (const [symbol,row] of Object.entries(data.quotes??{})) next[symbol]={...row,symbol,source:'UPSTOX_V3',market_state:row.market_state??data.market_state??'UNKNOWN'};
    setQuotes(previous=>useLatestQuotes(previous,next));
    setStatus(previous=>({...previous,connection:data.status==='CONNECTED'?'CONNECTED':data.status,
      market_state:data.market_state??previous.market_state,exchange_status:data.exchange_status??previous.exchange_status,
      checked_at:data.checked_at,message:data.message,mode:'live'}));
    if(data.seed_source)setSeedSource(data.seed_source);
  },[]);

  useEffect(()=>{
    if (!enabled) return;
    let disposed=false,retry=0,timer=0;
    const connect=()=>{
      if(disposed)return;
      const scheme=location.protocol==='https:'?'wss:':'ws:';
      const ws=new WebSocket(`${scheme}//${location.host}/api/rapo/live-feed`);
      let openedAt=0;
      socketRef.current=ws;
      ws.onopen=()=>{openedAt=Date.now();setStatus(previous=>({...previous,connection:'CONNECTED',mode:'live'}));ws.send(JSON.stringify(requestRef.current));};
      ws.onmessage=event=>{
        let data:Record<string,unknown>;
        try{data=JSON.parse(event.data) as Record<string,unknown>}catch{return;}
        if(data.type==='status'&&data.status&&typeof data.status==='object'){
          setStatus(previous=>({...previous,...data.status as LiveStatus}));return;
        }
        if(data.type==='snapshot'){
          const state=data.status as LiveStatus|undefined;
          if(state)setStatus(previous=>({...previous,...state}));
          const quoteRows=(data.quotes??{}) as Record<string,RapoLiveQuote>;
          setQuotes(previous=>useLatestQuotes(previous,quoteRows));
          if(typeof data.seed_source==='string'&&data.seed_source)setSeedSource(data.seed_source);
          const symbols=data.chart_symbol===chartSymbol;
          if(symbols&&Array.isArray(data.candles))setBars(data.candles as IntradayBar[]);
          return;
        }
        if(data.type==='seed'&&data.symbol===chartSymbol){
          setSeedSource(String(data.source??''));if(Array.isArray(data.candles))setBars(data.candles as IntradayBar[]);return;
        }
        if(data.type==='tick'&&data.quote&&typeof data.quote==='object'){
          const quote=data.quote as RapoLiveQuote;
          setQuotes(previous=>useLatestQuotes(previous,{[quote.symbol]:quote}));
          if(quote.symbol===chartSymbol&&Array.isArray(data.candles))setBars(data.candles as IntradayBar[]);
        }
      };
      ws.onclose=()=>{
        if(socketRef.current===ws)socketRef.current=null;
        if(disposed)return;
        setStatus(previous=>({...previous,connection:'DISCONNECTED'}));
        if(openedAt&&Date.now()-openedAt>30000)retry=0;
        const wait=Math.min(1000*2**Math.min(retry++,5),30000);
        timer=window.setTimeout(connect,wait);
      };
      ws.onerror=()=>ws.close();
    };
    connect();
    return()=>{disposed=true;window.clearTimeout(timer);socketRef.current?.close();socketRef.current=null;};
  },[enabled]);

  useEffect(()=>{
    const socket=socketRef.current;
    if(socket?.readyState===WebSocket.OPEN)socket.send(JSON.stringify(request));
  },[request]);

  useEffect(()=>{
    if(!enabled)return;
    const controller=new AbortController();
    const symbols=[...new Set([...holdings,...watch,chartSymbol])];
    const params=new URLSearchParams();symbols.forEach(symbol=>params.append('symbols',symbol));
    let active=true;
    const poll=()=>fetch(`/api/rapo/market-snapshot?${params}`,{signal:controller.signal,cache:'no-store'})
      .then(response=>response.ok?response.json():Promise.reject(new Error(`RAPO_API_${response.status}`)))
      .then((data:Snapshot)=>{if(active)applySnapshot(data);})
      .catch(()=>{if(active)setStatus(previous=>({...previous,connection:previous.connection==='CONNECTED'?previous.connection:'API_UNAVAILABLE'}));});
    void poll();const timer=window.setInterval(poll,30000);
    return()=>{active=false;controller.abort();window.clearInterval(timer);};
  },[enabled,chartSymbol,watch.join(','),holdings.join(','),applySnapshot]);

  useEffect(()=>{
    const timer=window.setInterval(()=>setStatus(previous=>({...previous})),5000);
    return()=>window.clearInterval(timer);
  },[]);

  useEffect(()=>{if(!enabled)setStatus({...emptyStatus,connection:'DISABLED'});},[enabled]);

  return {quotes,bars,seedSource,status};
}
