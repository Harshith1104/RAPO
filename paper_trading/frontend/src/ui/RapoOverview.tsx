import {lazy, Suspense, useEffect, useState, type ReactNode} from 'react';
import {money, type Account, type Instrument, type Ledger} from '../api';
import {rapoGet, type History} from '../rapoApi';
import type {ChartBar} from '../TradingChart';
import type {IntradayBar, LiveStatus, RapoLiveQuote} from '../useRapoLiveFeed';
import {calendarStatus, useCloseSnapshot} from './RapoClose';
import {companyNames, OrdersTable} from './MarketViews';
import {Icon} from './primitives';

const TradingChart = lazy(() => import('../TradingChart').then(module => ({default: module.TradingChart})));
const ranges = {'1M': 21, '3M': 63, '6M': 126, '1Y': 252, '5Y': 1260};
type Range = keyof typeof ranges;
const intradayRanges = {'1m':1,'5m':5,'15m':15,'30m':30} as const;
type ChartRange = Range | keyof typeof intradayRanges;
const compact = new Intl.NumberFormat('en-IN', {notation: 'compact', maximumFractionDigits: 2});
const date = (value?: string | null) => value
  ? new Intl.DateTimeFormat('en-IN', {dateStyle: 'medium', timeZone: 'UTC'}).format(new Date(value.slice(0, 10)))
  : '—';
const amount = (value: number | null | undefined) => value == null ? '—' : money(value);
const percent = (value: number) => `${value >= 0 ? '+' : ''}${value.toFixed(2)}%`;
const providerState: Record<string, string> = {
  AUTHENTICATION_REQUIRED: 'authentication required', TOKEN_EXPIRED: 'token expired or invalid',
  TOKEN_EXPIRED_OR_INVALID: 'token expired or invalid',
  ACCESS_DENIED: 'access denied', RATE_LIMITED: 'rate limited', API_UNAVAILABLE: 'API unavailable',
  PRIVATE_MARKET_DATA_DISABLED: 'private access disabled', BACKEND_AUTH_REQUIRED: 'RAPO authentication required',
  INVALID_PROVIDER_RESPONSE: 'invalid provider response', UPSTREAM_REQUEST_REJECTED: 'request rejected',
};

type Props = {
  instruments: Instrument[];
  watch: string[];
  account: Account | null;
  accountSource: string;
  activity: Ledger | null;
  dark: boolean;
  marketState: string;
  regime?: string;
  regimeDate?: string;
  navigate: (path: string) => void;
  openStock: (symbol: string) => void;
  liveQuotes: Record<string,RapoLiveQuote>;
  liveBars: IntradayBar[];
  liveStatus: LiveStatus;
  liveSeedSource: string;
  chartSymbol: string;
  setChartSymbol: (symbol:string) => void;
  chartInterval: 1|5|15|30;
  setChartInterval: (interval:1|5|15|30) => void;
};

function Card({title, children, icon, action, className = ''}: {
  title: string; children: ReactNode; icon?: string; action?: ReactNode; className?: string;
}) {
  return <section className={`rt-panel ${className}`}>
    <header className="rt-panel-heading"><h2>{icon && <Icon name={icon}/>} {title}</h2>{action}</header>
    {children}
  </section>;
}

function Link({to, go, children}: {to: string; go: Props['navigate']; children: ReactNode}) {
  return <a className="rt-link" href={to} onClick={event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    go(to);
  }}>{children}<Icon name="arrow"/></a>;
}

export function RapoOverview(p: Props) {
  const snapshot = useCloseSnapshot();
  const [symbol, setSymbol] = useState(p.chartSymbol);
  const [range, setRange] = useState<ChartRange>('6M');
  const [history, setHistory] = useState<{symbol: string; bars: ChartBar[]; source: string}>();
  const [failed, setFailed] = useState('');
  useEffect(()=>{setSymbol(p.chartSymbol);},[p.chartSymbol]);
  useEffect(() => {
    let active = true;
    rapoGet<History>(`/history/${encodeURIComponent(symbol)}?limit=1260`)
      .then((data) => {if (active) setHistory({symbol, bars: data.records, source: data.source_name});})
      .catch(() => {if (active) setFailed(symbol);});
    return () => {active = false;};
  }, [symbol]);

  const intraday = range in intradayRanges;
  const interval = intraday ? intradayRanges[range as keyof typeof intradayRanges] : p.chartInterval;
  const bars = intraday ? p.liveBars.map(row=>({date:row.timestamp,open:row.open,high:row.high,low:row.low,close:row.close,volume:row.volume}))
    : history?.symbol === symbol ? history.bars : [];
  const lastBar = bars.at(-1);
  const savedPrice = snapshot?.prices[symbol];
  const liveQuote = p.liveQuotes[symbol];
  const indexQuote = p.liveQuotes['NIFTY 50'];
  const chartPrice = liveQuote?.price_paise ?? savedPrice;
  const before = snapshot?.previous_closes?.[symbol];
  const dailyChange = liveQuote ? liveQuote.change_percent : savedPrice != null && before && before > 0 ? (savedPrice / before - 1) * 100 : null;
  const invested = p.account?.initialized ? p.account.positions.reduce((total, row) => total + row.cost_paise, 0) : null;
  const nav = p.account?.valuation_paise;
  const cashShare = nav && p.account ? 100 * p.account.cash_paise / nav : null;
  const pnl = p.account?.unrealized_paise;
  const movers = Object.entries(snapshot?.previous_closes ?? {}).flatMap(([ticker, previous]) => {
    const close = snapshot?.prices[ticker];
    return close == null || previous <= 0 ? [] : [{ticker, change: (close / previous - 1) * 100, close}];
  }).sort((a,b) => Math.abs(b.change) - Math.abs(a.change));
  const watch = p.instruments.filter(row => p.watch.includes(row.symbol)).slice(0, 5);
  const closeLabel = snapshot?.session
    ? `${snapshot.session === snapshot.latest_completed_session ? 'NSE close' : 'Saved NSE close'} · ${date(snapshot.session)}`
    : 'Closing prices unavailable';
  const sourceStatus = p.marketState.toUpperCase().startsWith('UNKNOWN')
    ? calendarStatus(snapshot?.market_phase) ?? 'Session unconfirmed'
    : p.marketState.replaceAll('_', ' ').toLowerCase();
  const connectionLabel = p.liveStatus.connection === 'CONNECTED'
    ? `Upstox · ${p.liveStatus.market_state === 'OPEN' ? 'connected, market open' : p.liveStatus.market_state === 'CLOSED' ? 'connected, market closed' : 'connected, session unconfirmed'}`
    : `Upstox · ${providerState[p.liveStatus.connection] ?? p.liveStatus.connection.toLowerCase().replaceAll('_',' ')}`;
  const valuationTimestamp = p.account?.valuation_as_of
    ? new Date(p.account.valuation_as_of).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})+' IST' : null;

  return <div className="rt-overview">
    <header className="rt-page-header">
      <div><h1>Market overview</h1><p>NSE equities and the saved paper account</p></div>
      <span className="rt-date"><Icon name="signal"/>{snapshot?.session ? date(snapshot.session) : 'Awaiting exchange close'}</span>
    </header>
    <div className="rt-market-strip">
      <div><span className="rt-strip-icon"><Icon name="market"/></span><div><small>Market data</small><strong>{connectionLabel}</strong><span>{p.liveStatus.checked_at ? `Checked ${new Date(p.liveStatus.checked_at).toLocaleTimeString('en-IN', {timeZone: 'Asia/Kolkata'})} IST` : `${closeLabel} · ${sourceStatus}`}</span></div></div>
      <div><span className="rt-strip-icon"><Icon name="chart"/></span><div><small>NIFTY 50</small><strong>{indexQuote ? money(indexQuote.price_paise) : p.liveStatus.connection === 'CONNECTED' ? 'No index quote returned' : 'Waiting for Upstox status'}</strong><span>{indexQuote ? `${indexQuote.freshness === 'LIVE' ? 'Upstox live' : 'Last trade'} · ${new Date(indexQuote.last_trade_at).toLocaleString('en-IN', {timeZone: 'Asia/Kolkata'})} IST` : 'NSE index quote'}</span></div></div>
      <div><span className="rt-strip-icon"><Icon name="quant"/></span><div><small>Market regime</small><strong>{p.regime?.toLowerCase().replaceAll('_', ' ') ?? 'Historical HMM research'}</strong><span>{p.regimeDate ? `Research through ${date(p.regimeDate)}` : 'Live regime is not inferred from quote snapshots'}</span></div></div>
    </div>
    <section className="rt-portfolio-strip" aria-label="Current virtual portfolio valuation">
      <div><small>Virtual equity / NAV</small><strong>{amount(p.account?.valuation_paise)}</strong></div>
      <div><small>Available virtual cash</small><strong>{amount(p.account?.available_paise)}</strong></div>
      <div><small>Invested cost</small><strong>{amount(invested)}</strong></div>
      <div><small>Current market value</small><strong>{amount(p.account?.current_market_value_paise)}</strong></div>
      <div><small>Unrealized P&amp;L</small><strong className={pnl == null?'':pnl>=0?'positive':'negative'}>{pnl!=null&&pnl>0?'+':''}{amount(pnl)}</strong></div>
      <p>{p.account?.initialized
        ? p.account.valuation_status === 'INCOMPLETE_MARKS'
          ? `Valuation incomplete · quote unavailable or stale for ${(p.account.missing_marks??[]).join(', ') || 'one or more holdings'}.`
          : valuationTimestamp ? `${p.account.valuation_status?.replaceAll('_',' ') ?? 'Valued'} · marks as of ${valuationTimestamp}.`
            : 'Waiting for identity-checked market marks for every holding.'
        : 'Saved paper account is not initialized; no starting balance or holdings are assumed.'}</p>
    </section>
    <div className="rt-primary">
      <Card title="Equity chart" icon="market" className="rt-chart"
        action={<div className="rt-chart-actions"><label className="rt-symbol"><span className="sr-only">Chart instrument</span>
          <select value={symbol} onChange={event => {setFailed('');setSymbol(event.target.value);p.setChartSymbol(event.target.value);}}>
            {p.instruments.length ? p.instruments.map(item => <option key={item.symbol} value={item.symbol}>{item.symbol}</option>)
              : <option value={symbol}>{symbol}</option>}
          </select></label>
          <button type="button" className="rt-primary-action" onClick={() => p.openStock(symbol)}>Stock details <Icon name="arrow"/></button>
        </div>}>
        <div className="rt-chart-title">
          <div><div className="rt-company">{companyNames[symbol] ?? symbol} <span>· NSE EQ</span></div>
            <div className="rt-price-line"><div className="rt-price">{chartPrice == null ? '—' : liveQuote ? money(chartPrice) : amount(chartPrice)}</div>
              {dailyChange != null && <span title="Change from previous NSE close" className={`rt-change ${dailyChange >= 0 ? 'positive' : 'negative'}`}>{percent(dailyChange)}</span>}
            </div><small>{liveQuote ? `Upstox ${liveQuote.freshness === 'LIVE' ? 'live quote' : 'last trade'} · ${new Date(liveQuote.last_trade_at).toLocaleString('en-IN', {timeZone: 'Asia/Kolkata'})} IST` : `Historical/archive close · ${closeLabel} · ${p.liveStatus.connection}`}</small>
          </div>
          <div className="rt-ranges" aria-label="Chart timeframe">{(Object.keys(ranges) as Range[]).map(item =>
            <button key={item} type="button" aria-pressed={item === range} onClick={() => setRange(item)}>{item}</button>)}
            {(Object.keys(intradayRanges) as (keyof typeof intradayRanges)[]).map(item=><button key={item} type="button" aria-pressed={item===range}
              onClick={()=>{setRange(item);p.setChartInterval(intradayRanges[item]);}}>{item}</button>)}</div>
        </div>
        <div className="rt-ohlc" aria-label={intraday?'Last Upstox intraday OHLC and volume':'Last archived OHLC and volume'}>
          {([['O', lastBar?.open], ['H', lastBar?.high], ['L', lastBar?.low], ['C', lastBar?.close], ['VOL', lastBar?.volume]] as const)
            .map(([key,value]) => <span key={key}>{key} <b>{value == null ? '—' : key === 'VOL' ? compact.format(value) : money(value * 100)}</b></span>)}
          <span className="rt-archive-date">{intraday ? lastBar ? new Date(lastBar.date).toLocaleTimeString('en-IN',{timeZone:'Asia/Kolkata'})+' IST' : 'No Upstox candle yet' : `Archive · ${date(lastBar?.date)}`}</span>
        </div>
        {bars.length ? <Suspense fallback={<div className="rt-chart-empty">Loading chart…</div>}><TradingChart key={`${symbol}-${range}`} bars={intraday?bars as ChartBar[]:bars.slice(-ranges[range as Range]) as ChartBar[]} candles dark={p.dark} intraday={intraday} authorized={intraday}/></Suspense>
          : <div className="rt-chart-empty" role="status">{intraday
            ? p.liveStatus.market_state==='CLOSED'?'No actual Upstox intraday candles were returned for the last session.':`Waiting for actual Upstox ${interval}-minute candles…`
            : failed === symbol ? 'Price history unavailable' : history?.symbol === symbol ? 'Awaiting verified daily reports' : 'Loading exchange observations…'}</div>}
        <div className="rt-chart-foot"><small title={intraday?p.liveSeedSource:history?.source}>{intraday
          ? `${p.liveStatus.market_state==='CLOSED'?'Last actual Upstox intraday candles · market closed':'Upstox V3 intraday candles'} · ${interval}-minute · ${p.liveStatus.connection}`
          : 'Historical NSE archive'}</small></div>
      </Card>
      <div className="rt-primary-aside">
        <Card title="Paper portfolio balance" icon="wallet" action={<Link to="/portfolio" go={p.navigate}>Details</Link>}>
          <div className="rt-price rt-nav">{amount(nav)}</div>
          <small className="rt-muted">{p.accountSource}</small>
          <dl className="rt-balance"><div><dt>Available cash</dt><dd>{amount(p.account?.available_paise)}</dd></div>
            <div><dt>Invested cost</dt><dd>{amount(invested)}</dd></div>
            <div><dt>Current market value</dt><dd>{amount(p.account?.current_market_value_paise)}</dd></div>
            <div><dt>Unrealized P&amp;L</dt><dd className={pnl == null ? '' : pnl >= 0 ? 'positive' : 'negative'}>{pnl != null && pnl > 0 ? '+' : ''}{amount(pnl)}</dd></div></dl>
          <small className="rt-muted">{valuationTimestamp ? `Valuation as of ${valuationTimestamp}` : p.account?.valuation_status==='UNINITIALIZED'?'Account initialization is required':'Waiting for complete market marks'}</small>
        </Card>
        <Card title="Allocation" icon="quant" action={<span className="rt-muted">{p.account?.initialized ? `${p.account.positions.length} ${p.account.positions.length === 1 ? 'holding' : 'holdings'}` : '—'}</span>}>
          {cashShare == null ? <p className="rt-muted">Qualified portfolio value unavailable.</p> : <>
            <div className="rt-allocation">
              <div className="rt-ring" style={{background: `conic-gradient(var(--mq-accent) 0 ${cashShare}%, var(--rt-ring-equity) ${cashShare}% 100%)`}}
                role="img" aria-label={`Cash ${cashShare.toFixed(1)}%, equity ${(100-cashShare).toFixed(1)}%`}>
                <span><strong>{(100-cashShare).toFixed(1)}%</strong><small>Equity</small></span>
              </div>
              <div className="rt-allocation-key"><span><i/>Cash <b>{cashShare.toFixed(1)}%</b></span>
                <span><i/>Equity <b>{(100-cashShare).toFixed(1)}%</b></span></div>
            </div>
          </>}
          <div className="rt-holdings-list">{p.account?.positions.map(row => <button type="button" key={row.symbol} onClick={() => p.openStock(row.symbol)}>
            <span><strong>{row.symbol}</strong><small>{row.quantity} shares</small></span><strong>{amount(row.market_value_paise)}</strong>
          </button>)}</div>
        </Card>

      </div>
    </div>
    <div className="rt-secondary">
      <Card title="Watchlist" icon="star" action={<Link to="/watchlist" go={p.navigate}>View watchlist</Link>}>
        {watch.length ? watch.map(row => <button className="rt-symbol-row" type="button" key={row.symbol} onClick={() => p.openStock(row.symbol)}>
          <span>{row.symbol}</span><strong>{p.liveQuotes[row.symbol]?money(p.liveQuotes[row.symbol].price_paise):amount(snapshot?.prices[row.symbol])}</strong>
        </button>) : <p className="rt-muted">Star NSE stocks in Markets to see them here.</p>}
      </Card>
      <Card title="Top movers" icon="market" action={<small className="rt-muted">Matched closes</small>}>
        {movers.length ? movers.slice(0, 5).map(row => <button className="rt-symbol-row" type="button" key={row.ticker} onClick={() => p.openStock(row.ticker)}>
          <span>{row.ticker}</span><span>{amount(row.close)}</span><strong className={row.change >= 0 ? 'positive' : 'negative'}>{percent(row.change)}</strong>
        </button>) : <p className="rt-muted">Previous closes unavailable for comparison.</p>}
      </Card>
      <Card title="Strategy research" icon="strategy" action={<Link to="/rapo/portfolios" go={p.navigate}>Study</Link>}>
        <div className="rt-research-links">
          <Link to="/strategy" go={p.navigate}>Ranking and allocation evidence</Link>
          <Link to="/quant" go={p.navigate}>Regime and covariance analytics</Link>
          <Link to="/live-strategies" go={p.navigate}>Strategy readiness</Link>
        </div>
        <p className="rt-muted">Forward performance appears after qualification and recorded valuations.</p>
      </Card>
    </div>
    <Card title="Recent paper orders" icon="orders" action={<Link to="/orders" go={p.navigate}>Order history</Link>}>
      <OrdersTable activity={p.activity} compact/>
    </Card>
  </div>;
}
