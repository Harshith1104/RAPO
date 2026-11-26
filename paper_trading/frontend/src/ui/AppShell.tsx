import {useEffect,useState,type ReactNode} from 'react';
import {motion,AnimatePresence} from 'motion/react';
import {money,type Account} from '../api';
import type {Mode} from '../marketState';
import {Icon,MotionProvider,AccessibleDialog} from './primitives';

export const navigation=[
 {path:'/',label:'Overview',icon:'grid'}, {path:'/markets',label:'Markets',icon:'market'},
 {path:'/watchlist',label:'Watchlist',icon:'star'}, {path:'/portfolio',label:'Portfolio',icon:'wallet'},
 {path:'/orders',label:'Orders',icon:'orders'}, {path:'/quant',label:'Quant Lab',icon:'quant'},
 {path:'/strategy',label:'Strategy Lab',icon:'strategy'}, {path:'/live-strategies',label:'Live Strategies',icon:'strategy'}, {path:'/settings',label:'Settings',icon:'settings'},
];
export function Brand(){return <><span className="q-logo" aria-hidden="true"><svg viewBox="0 0 32 32"><path d="M6 24V8l20 16V8M6 16l10-8 10 8"/></svg></span><span className="mq-brand-text">QuantLab<small>NSE research terminal</small></span></>}
type Props={route:string;navigate:(path:string)=>void;children:ReactNode;dark:boolean;setDark:(value:boolean)=>void;query:string;setQuery:(value:string)=>void;mode:Mode;changeMode:(mode:Mode)=>void;locked:boolean;account:Account|null;connection:string;marketState:string;sourceLabel:string};
export function AppShell(p:Props){
 const [compact,setCompact]=useState(false),[menu,setMenu]=useState(false);
 const strategyPage=p.route==='/live-strategies';
 const active=p.route.startsWith('/stocks/')?'/markets':p.route;
 useEffect(()=>{
  const shortcut=(e:KeyboardEvent)=>{if(e.key==='/'&&!(e.target instanceof HTMLInputElement)&&!(e.target instanceof HTMLTextAreaElement)){e.preventDefault();document.querySelector<HTMLInputElement>('#global-stock-search')?.focus()}};
  window.addEventListener('keydown',shortcut);return()=>window.removeEventListener('keydown',shortcut);
 },[]);
 function go(path:string){setMenu(false);p.navigate(path)}
 const nav=(mobile=false)=><nav aria-label={mobile?'Mobile navigation':'Main navigation'} className={mobile?'mq-mobile-links':'mq-sidebar-links'}>{navigation.map((n,i)=><a href={n.path} key={n.path} aria-current={active===n.path?'page':undefined} title={compact?n.label:undefined} className={(active===n.path?'active ':'')+(i===5?'mq-nav-research ':'')} onClick={e=>{if(e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;e.preventDefault();go(n.path)}}>
  {active===n.path&&<motion.span layoutId={mobile?'mobile-active':'sidebar-active'} className="mq-nav-active" transition={{type:'spring',stiffness:450,damping:38}}/>}<Icon name={n.icon}/><span>{n.label}</span>{n.path==='/quant'&&<small>Research</small>}
 </a>)}</nav>;
 return <MotionProvider><div className={`qlab midnight-shell ${strategyPage?'strategy-shell':''} ${p.dark?'dark':'light'} ${compact?'compact-sidebar':''}`}>
  <a className="mq-skip" href="#main-content">Skip to content</a>
  <aside className="q-sidebar"><a className="q-brand" href="/" onClick={e=>{e.preventDefault();go('/')}} aria-label="QuantLab overview"><Brand/></a>
   <p className="mq-nav-label">Workspace</p>{nav()}<div className="mq-sidebar-bottom"><div className="mq-private"><Icon name="shield"/><div>Private workspace<small>Paper trading. No real money.</small></div></div><button className="mq-collapse" aria-label={compact?'Expand navigation':'Collapse navigation'} aria-expanded={!compact} onClick={()=>setCompact(!compact)}><Icon name="menu"/><span>Collapse navigation</span></button></div>
  </aside>
  <div className="q-workspace"><header className="q-topbar"><a className="mq-mobile-brand" href="/" onClick={e=>{e.preventDefault();go('/')}} aria-label="QuantLab overview"><Brand/></a>
   <div className="q-global-search"><Icon name="search"/><input id="global-stock-search" aria-label="Search NSE stocks" autoComplete="off" spellCheck={false} placeholder="Search NSE stocks…" value={p.query} onChange={e=>{p.setQuery(e.target.value);if(p.route!=='/markets')go('/markets')}} onKeyDown={e=>{if(e.key==='Escape')p.setQuery('')}}/><kbd>/</kbd></div>
   <div className="mq-top-status"><span className={'mq-dot '+(p.connection==='CONNECTED'?'positive':'caution')}/><span>{strategyPage?'Preview only':p.connection==='CONNECTED'?'Connected':p.connection}<small>{strategyPage?'Authorized account':p.mode==='SYNTHETIC_STREAM'?'Synthetic stream':'Upstox V3'}</small></span></div>
   <div className="mq-top-equity"><small>{strategyPage?'Authorized NAV':'Virtual equity'}</small><strong>{money(p.account?.valuation_paise)}</strong></div>
   <button className="q-theme mq-icon-button" aria-label="Toggle light or dark theme" onClick={()=>p.setDark(!p.dark)}><Icon name={p.dark?'sun':'moon'}/></button><span className="q-user" title="Local workstation">Q</span>
  </header>
  <div className={'q-source '+(p.mode==='SYNTHETIC_STREAM'&&!strategyPage?'synthetic':'')} role="status"><span className="mq-source-copy"><span className="q-dot"/><strong>{strategyPage?'Strategy evidence · AUTHORIZED_LIVE':p.sourceLabel}</strong><span className="mq-session">{strategyPage?'Frozen targets · execution disabled':p.marketState}</span></span><label className="mq-mode-label">{strategyPage&&<span style={{fontSize:10,marginRight:8}}>Other pages only</span>}<span className="sr-only">Market display mode for other pages</span><select aria-label="Market data environment" value={p.mode} disabled={p.locked} onChange={e=>p.changeMode(e.target.value as Mode)}><option value="SYNTHETIC_STREAM">Synthetic demo</option><option value="AUTHORIZED_LIVE">Upstox-quote paper</option><option value="HISTORICAL_RESEARCH">Historical research</option></select></label></div>
  <main id="main-content" className="q-main" tabIndex={-1}>{p.children}</main>
  <footer className="q-footer"><span>QuantLab <span className="mq-footer-sep">/</span> An independent research workspace</span><span><Icon name="lock"/>Local only · Virtual execution · Asia/Kolkata</span></footer>
  </div>
  <nav className="mq-bottom-nav" aria-label="Quick mobile navigation">{navigation.filter(n=>['/','/markets','/portfolio','/orders'].includes(n.path)).map(n=><a key={n.path} href={n.path} aria-current={active===n.path?'page':undefined} onClick={e=>{e.preventDefault();go(n.path)}}><Icon name={n.icon}/><span>{n.label}</span></a>)}<button aria-label="More navigation" onClick={()=>setMenu(true)}><Icon name="menu"/><span>More</span></button></nav>
  <AnimatePresence>{menu&&<AccessibleDialog labelledBy="menu-title" className="mq-menu-sheet" onCancel={()=>setMenu(false)}><div className="mq-row"><h2 id="menu-title">Your workspace</h2><button aria-label="Close navigation" onClick={()=>setMenu(false)}><Icon name="close"/></button></div>{nav(true)}</AccessibleDialog>}</AnimatePresence>
 </div></MotionProvider>;
}
