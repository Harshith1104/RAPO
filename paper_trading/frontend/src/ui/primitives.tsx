import {useEffect,useRef,type ReactNode} from 'react';
import {AnimatePresence,MotionConfig,motion,useAnimate,useReducedMotion} from 'motion/react';
import {money,type Quote} from '../api';

export function Icon({name,className=''}:{name:string;className?:string}){
 const paths:Record<string,ReactNode>={
  grid:<><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></>,
  market:<><path d="M3 17l5-6 4 3 8-10M15 4h5v5M3 21h18"/></>,
  star:<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-3-5.6 3 1.1-6.2L3 9.6l6.2-.9Z"/>,
  wallet:<><path d="M20 8V5a2 2 0 0 0-2-2L5 6a2 2 0 0 0 0 4h15v10H5a2 2 0 0 1-2-2V8"/><path d="M20 12h-5v4h5"/></>,
  orders:<><path d="M6 3h12v18l-3-2-3 2-3-2-3 2ZM9 7h6M9 11h6M9 15h3"/></>,
  quant:<><path d="M4 19V9m5 10V5m6 14v-7m5 7V3M2 21h20"/></>,
  strategy:<><circle cx="12" cy="4" r="2"/><circle cx="5" cy="19" r="2"/><circle cx="19" cy="19" r="2"/><path d="M12 6v5M5 17v-6h14v6"/></>,
  settings:<><path d="m9 3-1 3-3 1 1 3-2 2 2 2-1 3 3 1 1 3h6l1-3 3-1-1-3 2-2-2-2 1-3-3-1-1-3Z"/><circle cx="12" cy="12" r="3"/></>,
  search:<><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></>,
  sun:<><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/></>,
  moon:<path d="M20 15A8.5 8.5 0 0 1 9 4a8.5 8.5 0 1 0 11 11Z"/>,
  arrow:<path d="M5 12h14m-5-5 5 5-5 5"/>,
  chevron:<path d="m9 5 7 7-7 7"/>,
  close:<path d="m6 6 12 12M6 18 18 6"/>,
  shield:<><path d="m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6Z"/><path d="m8 12 3 3 5-6"/></>,
  check:<path d="m5 12 4 4L19 6"/>,
  info:<><circle cx="12" cy="12" r="9"/><path d="M12 11v6m0-10v1"/></>,
  signal:<><path d="M3 16v4m6-9v9m6-14v14m6-19v19"/></>,
  lock:<><rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V6a4 4 0 0 1 8 0v4M12 14v3"/></>,
  menu:<path d="M4 6h16M4 12h16M4 18h16"/>,
  chart:<path d="M3 3v18h18M6 15l4-5 4 3 6-7"/>,
 };
 return <svg aria-hidden="true" className={'mq-icon '+className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round">{paths[name]??paths.info}</svg>;
}
export const MotionProvider=({children}:{children:ReactNode})=><MotionConfig reducedMotion="user" transition={{duration:.2,ease:[.16,1,.3,1]}}>{children}</MotionConfig>;
export function GlassPanel({children,className='',label}:{children:ReactNode;className?:string;label?:string}){
 return <section aria-label={label} className={'q-panel '+className}>{children}</section>;
}
export function StatusBadge({children,tone='neutral'}:{children:ReactNode;tone?:'neutral'|'positive'|'negative'|'research'|'caution'}){
 return <span className={'q-pill '+tone}>{children}</span>;
}
export function EmptyState({title,children,action}:{title:string;children:ReactNode;action?:ReactNode}){
 return <div className="mq-empty"><span className="mq-empty-icon"><Icon name="chart"/></span><h3>{title}</h3><p>{children}</p>{action}</div>;
}
export function SkeletonLoader({label='Loading qualified data…'}:{label?:string}){
 return <div className="mq-skeleton" role="status" aria-busy="true"><span/><span/><span/><p>{label}</p></div>;
}
export function LivePrice({quote}:{quote?:Quote}){
 return <strong className="q-price" translate="no" data-quote-id={quote?.id} data-price-paise={quote?.price_paise} data-isin={quote?.isin} data-source={quote?.source_type} data-market-timestamp={quote?.market_timestamp} data-eligible-for-paper={quote?.eligible_for_paper===true}>{quote?money(quote.price_paise):'Unavailable'}</strong>;
}
export function TransitionRegion({children,identity,className=''}:{children:ReactNode;identity:string;className?:string}){
 // This wrapper stays mounted. Only its transform/opacity respond to routing;
 // it never replaces the quote store or recreates a chart on a price tick.
 const reduced=useReducedMotion(),[scope,animate]=useAnimate();
 useEffect(()=>{
  const animation=animate(scope.current,{opacity:[.75,1],y:reduced?[0,0]:[5,0]},{duration:reduced?.1:.2,ease:'easeOut'});
  return()=>animation.stop();
 },[identity,reduced,animate,scope]);
 return <div ref={scope} className={className} data-page={identity}>{children}</div>;
}
export function AccessibleDialog({children,labelledBy,onCancel,locked=false,className=''}:{children:ReactNode;labelledBy:string;onCancel:()=>void;locked?:boolean;className?:string}){
 const ref=useRef<HTMLDialogElement>(null),reduced=useReducedMotion();
 useEffect(()=>{
  const previous=document.activeElement as HTMLElement|null;
  const dialog=ref.current;dialog?.showModal();
  const first=dialog?.querySelector<HTMLElement>('[data-initial-focus],button:not(:disabled),input:not(:disabled)');first?.focus();
  return()=>{
   dialog?.close();
   const target=previous?.isConnected&&previous!==document.body?previous:document.querySelector<HTMLElement>('.mq-trade-dock .q-primary')??document.querySelector<HTMLElement>('#main-content');
   target?.focus();
  };
 },[]);
 return <dialog ref={ref} role="dialog" aria-modal="true" aria-labelledby={labelledBy} className={'mq-dialog '+className} onKeyDown={e=>{
  if(e.key!=='Tab'||e.ctrlKey||e.metaKey||e.altKey)return;
  const elements=[...e.currentTarget.querySelectorAll<HTMLElement>('button:not(:disabled),a[href],input:not(:disabled),select:not(:disabled),textarea:not(:disabled),summary,[tabindex="0"]')].filter(el=>el.getClientRects().length>0);
  const first=elements[0],last=elements.at(-1);
  if(e.shiftKey&&document.activeElement===first){e.preventDefault();last?.focus()}
  else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first?.focus()}
 }} onCancel={e=>{e.preventDefault();if(!locked)onCancel()}}>
  <motion.section initial={{opacity:0,y:reduced?0:16}} animate={{opacity:1,y:0}} exit={{opacity:0,y:reduced?0:8}} transition={{duration:reduced?.12:.25}}>{children}</motion.section>
 </dialog>;
}
export function ToastNotification({message,error=false,onClose}:{message:string;error?:boolean;onClose:()=>void}){
 const close=useRef(onClose);
 useEffect(()=>{close.current=onClose},[onClose]);
 useEffect(()=>{if(!message||error)return;const timer=setTimeout(()=>close.current(),5500);return()=>clearTimeout(timer)},[message,error]);
 return <AnimatePresence>{message&&<motion.div key={message} initial={{opacity:0,y:8}} animate={{opacity:1,y:0}} exit={{opacity:0}} className={'mq-toast '+(error?'q-error':'q-success')} role={error?'alert':'status'}>
  <Icon name={error?'info':'check'}/><span>{message}</span><button aria-label={error?'Dismiss error':'Dismiss confirmation'} onClick={onClose}><Icon name="close"/></button>
 </motion.div>}</AnimatePresence>;
}
