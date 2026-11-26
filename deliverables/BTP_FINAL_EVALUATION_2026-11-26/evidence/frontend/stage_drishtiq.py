"""Apply explicit, fail-closed presentation changes only to the staged frontend."""
from pathlib import Path
import sys

stage = Path(sys.argv[1])

def edit(name, replacements):
    path = stage/name
    body = path.read_text()
    for old,new,count in replacements:
        if body.count(old)!=count:
            raise ValueError(f"Unexpected preimage for {name}: {old!r}")
        body = body.replace(old,new)
    path.write_text(body)

edit("index.html", [
    ('<html lang="en">','<html lang="en" data-drishtiq-offline="true">',1),
    ('NSE QuantLab: a private market-data, quantitative research and virtual paper-trading workspace. No real brokerage orders.',
     'DRISHTIQ. Data-driven NSE stock ranking, quantitative portfolio optimization, regime analysis and virtual paper trading.',1),
    ('QuantLab — Midnight Glass Terminal','DRISHTIQ — NSE Quantitative Research &amp; Virtual Portfolio Platform',1),
    ('<title>','<link rel="icon" type="image/svg+xml" href="/drishtiq.svg"/><title>',1),
])
public=stage/"public"
public.mkdir(exist_ok=True)
(public/"drishtiq.svg").write_text('''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#102239"/><path d="M4 16c7-10 17-10 24 0-7 10-17 10-24 0Z M16 13a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z" fill="none" stroke="#4ed6bc" stroke-width="2"/></svg>''')
edit("src/ui/AppShell.tsx", [
    ('M6 24V8l20 16V8M6 16l10-8 10 8','M3 16c7-10 19-10 26 0-7 10-19 10-26 0Z M16 13a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z',1),
    ('QuantLab<small>NSE research terminal','DRISHTIQ<small>NSE research &amp; portfolios',1),
    ('aria-label="QuantLab overview"','aria-label="DRISHTIQ overview"',2),
    ('QuantLab <span','DRISHTIQ <span',1),
    ('Local only · Virtual execution','Local only · Preview only',1),
    ('<span className="mq-session">{strategyPage?', '<span className="mq-session" data-offline-banner>Offline evaluation · {strategyPage?',1),
    ('<option value="SYNTHETIC_STREAM">Synthetic demo</option>','',1),
])
edit("src/QuantTerminal.tsx", [
    ('<option value="SYNTHETIC_STREAM">Synthetic stream — independent demo prices</option>','',1),
    ('function changeMode(next:Mode){if(pending', "function changeMode(next:Mode){if(next==='SYNTHETIC_STREAM')return;if(pending",1),
])
edit("src/useMarketStream.ts", [
    ("if(!visible||mode==='HISTORICAL_RESEARCH'||!key)", "if(document.documentElement.dataset.drishtiqOffline==='true'||!visible||mode==='HISTORICAL_RESEARCH'||!key)",1),
])
edit("src/ui/RankResearch.tsx", [
    ('export function RankResearch(){','''function HistoricalRankIC({models}:{models:Ranking[]}){
 const rows=models.flatMap(({model,mean_ic,interval:{low,high}})=>
  low!=null&&high!=null&&[mean_ic,low,high].every(Number.isFinite)?[{model,mean_ic,low,high}]:[]);
 if(!rows.length)return null;
 const min=Math.min(0,...rows.map(r=>Math.min(r.low,r.mean_ic)));
 const max=Math.max(0,...rows.map(r=>Math.max(r.high,r.mean_ic)));
 if(max===min)return null;
 const x=(value:number)=>106+480*(value-min)/(max-min);
 return <svg data-rank-ic-chart role="img" aria-label="Archived mean rank IC and reported 95% block intervals by model"
  viewBox={`0 0 600 ${rows.length*29+34}`} style={{width:'100%',maxWidth:660,color:'inherit'}}>
  <line x1={x(0)} x2={x(0)} y1={8} y2={rows.length*29} stroke="currentColor" strokeDasharray="3 3" opacity=".55"/>
  {rows.map((r,i)=>{const y=19+i*29;return <g key={r.model}>
   <title>{`${r.model}: mean ${n(r.mean_ic)}, block interval [${n(r.low)}, ${n(r.high)}]`}</title>
   <text x="2" y={y+4} fill="currentColor" fontSize="14">{r.model}</text>
   <line x1={x(r.low)} x2={x(r.high)} y1={y} y2={y} stroke="currentColor" opacity=".68" strokeWidth="2"/>
   <circle cx={x(r.mean_ic)} cy={y} r="5" fill="#098d83"/>
  </g>;})}
  <text x={x(0)} y={rows.length*29+18} textAnchor="middle" fill="currentColor" fontSize="14">Zero IC</text>
 </svg>;
}

export function RankResearch(){''',1),
    ('No fresh holdout claim.</p><div className','No fresh holdout claim.</p><HistoricalRankIC models={data.ranking}/><div className',1),
])
