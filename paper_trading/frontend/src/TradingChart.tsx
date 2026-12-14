import {memo,useEffect,useRef,useState} from 'react';
import {createChart,AreaSeries,CandlestickSeries,HistogramSeries,ColorType,type UTCTimestamp,type Time} from 'lightweight-charts';

export type ChartBar={date:string;open:number;high:number;low:number;close:number;volume:number|null};
export type DemoPoint={timestamp:string;price_paise:number;sequence:number};
function clockLabel(time:Time){return typeof time==='number'?new Date(time*1000).toLocaleTimeString('en-IN',{timeZone:'Asia/Kolkata',hour12:false}):typeof time==='string'?time:`${time.year}-${String(time.month).padStart(2,'0')}-${String(time.day).padStart(2,'0')}`}
export const TradingChart=memo(function TradingChart({bars=[],points=[],candles=false,demo=false,dark=false,authorized=false,intraday=false}:{bars?:ChartBar[];points?:DemoPoint[];candles?:boolean;demo?:boolean;dark?:boolean;authorized?:boolean;intraday?:boolean}){
 const host=useRef<HTMLDivElement>(null),[hover,setHover]=useState('Move across the chart to inspect a price');
 const chartRef=useRef<ReturnType<typeof createChart>|null>(null);
 const resetKey=`${demo}-${candles}-${dark}-${intraday}`;
 const savedRange=useRef<ReturnType<ReturnType<typeof createChart>['timeScale']> extends never?never:unknown>(null);
 const hasData=(demo?points.length:bars.length)>0;
 useEffect(()=>{
  if(!host.current||!hasData)return;
  const css=getComputedStyle(host.current),token=(name:string)=>css.getPropertyValue(name).trim();
  const chart=createChart(host.current,{height:310,autoSize:true,layout:{background:{type:ColorType.Solid,color:token('--mq-surface')},textColor:token('--mq-muted'),fontFamily:'Manrope Variable, system-ui, sans-serif',fontSize:12,attributionLogo:true},localization:{timeFormatter:clockLabel},grid:{vertLines:{visible:false},horzLines:{color:token('--mq-chart-grid')}},rightPriceScale:{borderVisible:false},timeScale:{borderVisible:false,timeVisible:demo||intraday,secondsVisible:demo,tickMarkFormatter:clockLabel},crosshair:{mode:0}});
  const series=candles&&!demo?chart.addSeries(CandlestickSeries,{upColor:token('--mq-chart-up'),downColor:token('--mq-chart-down'),wickUpColor:token('--mq-chart-up'),wickDownColor:token('--mq-chart-down'),borderVisible:false}):chart.addSeries(AreaSeries,{lineColor:token('--mq-chart-line'),topColor:token('--mq-chart-top'),bottomColor:token('--mq-chart-bottom'),lineWidth:2,priceLineVisible:false,crosshairMarkerRadius:4,priceFormat:{type:'price',precision:2,minMove:.01}});
  const volumes=!demo?chart.addSeries(HistogramSeries,{priceScaleId:'volume',priceFormat:{type:'volume'},color:token('--mq-chart-volume-up'),lastValueVisible:false,priceLineVisible:false}):null;
  volumes?.priceScale().applyOptions({scaleMargins:{top:.82,bottom:0}});
  chart.subscribeCrosshairMove(point=>{
   const value=point.seriesData.get(series) as {value?:number;open?:number;high?:number;low?:number;close?:number}|undefined;
   const timestamp=point.time ? clockLabel(point.time) : '';
   const format=(number:number)=>number.toLocaleString('en-IN',{maximumFractionDigits:2});
   if(value?.open!=null&&value.high!=null&&value.low!=null&&value.close!=null){
    setHover(`${timestamp} · O ${format(value.open)}  H ${format(value.high)}  L ${format(value.low)}  C ${format(value.close)}`);
    return;
   }
   const price=value?.value??value?.close;
   setHover(price==null?'Move across the chart to inspect a price':`${timestamp} · ₹${format(price)}`);
  });
  chartRef.current=chart;
  (host.current as HTMLDivElement&{update?:(b:ChartBar[],p:DemoPoint[])=>void}).update=(b,p)=>{
   const rows=demo?[...new Map(p.map(x=>[Math.floor(Date.parse(x.timestamp)/1000),x])).values()].sort((a,b)=>Date.parse(a.timestamp)-Date.parse(b.timestamp)).map(x=>({time:Math.floor(Date.parse(x.timestamp)/1000) as UTCTimestamp,value:x.price_paise/100})):
    b.map(x=>{const time=intraday?Math.floor(Date.parse(x.date)/1000) as UTCTimestamp:x.date.slice(0,10) as Time;return candles?{time,open:x.open,high:x.high,low:x.low,close:x.close}:{time,value:x.close}});
   series.setData(rows as Parameters<typeof series.setData>[0]);
   volumes?.setData(b.filter(x=>x.volume!=null).map(x=>({time:intraday?Math.floor(Date.parse(x.date)/1000) as UTCTimestamp:x.date.slice(0,10) as Time,value:x.volume!,color:x.close>=x.open?token('--mq-chart-volume-up'):token('--mq-chart-volume-down')})));
   if(!savedRange.current){chart.timeScale().fitContent();savedRange.current=true}
  };
  return()=>{chartRef.current=null;savedRange.current=null;chart.remove()};
 },[resetKey,hasData]);
 useEffect(()=>{(host.current as (HTMLDivElement&{update?:(b:ChartBar[],p:DemoPoint[])=>void})|null)?.update?.(bars,points)},[bars,points,resetKey,hasData]);
 return <div className="trading-chart"><div className="chart-tooltip" aria-live="off">{hover}</div><div ref={host} style={{height:hasData?310:0,minWidth:0}} role="img" aria-label={intraday?'Actual Upstox V3 intraday OHLC candles; updates from authenticated market feed':'Historical daily OHLC price chart; scroll to zoom and drag to pan'}/>{!(demo?points.length:bars.length)&&<p className="chart-empty">Waiting for {demo?(authorized?'actual provider observations':'synthetic ticks'):intraday?'actual Upstox candles':'qualified historical bars'}…</p>}<div className="chart-credit">{intraday?'Upstox V3 intraday candles · provider timestamps':demo?(authorized?'Upstox observed quotes · bounded memory buffer':'Synthetic animation · bounded session buffer'):'Historical daily bars · volume where recorded'} · <a href="https://www.tradingview.com/" target="_blank" rel="noreferrer">Charts by TradingView</a><button className="link-button" onClick={()=>chartRef.current?.timeScale().fitContent()}>Reset zoom</button></div></div>
});
