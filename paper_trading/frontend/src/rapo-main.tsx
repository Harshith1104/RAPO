import {lazy, Suspense, useEffect, useLayoutEffect, useState} from 'react';
import {createRoot} from 'react-dom/client';
import '@fontsource-variable/manrope';
import './midnight.css';
import './rapo-terminal.css';
import type {Instrument} from './api';
import {rapoGet, type History} from './rapoApi';
import {useSavedPortfolio} from './useSavedPortfolio';
import {useRapoLiveFeed} from './useRapoLiveFeed';
import {deriveRapoValuation} from './rapoValuation';
import {AppShell} from './ui/AppShell';
import {companyNames, HoldingsTable, MarketCards, MarketTable, OrdersTable, PortfolioSummary} from './ui/MarketViews';
import {EmptyState, GlassPanel, StatusBadge, TransitionRegion} from './ui/primitives';
import {calendarStatus, ClosingPrice, ExchangeClosesProvider, PortfolioCloseReference, useCloseSnapshot} from './ui/RapoClose';
import {RapoOverview} from './ui/RapoOverview';
import {ArchivedAllocation, RapoStudy} from './ui/RapoStudy';

const TradingChart = lazy(() => import('./TradingChart').then(module => ({default: module.TradingChart})));
const mode = 'HISTORICAL_RESEARCH';
const chartRanges = {'1W': 5, '1M': 21, '3M': 63, '1Y': 252, 'ALL': 1733};

function readWatchlist(): string[] {
  try {
    const saved: unknown = JSON.parse(localStorage.getItem('rapo-watchlist') ?? '[]');
    return Array.isArray(saved) ? saved.filter((value): value is string => typeof value === 'string') : [];
  } catch {
    return [];
  }
}

function Stock({symbol, dark, watched, toggle}: {
  symbol: string; dark: boolean; watched: boolean; toggle: () => void;
}) {
  const [history, setHistory] = useState<History>();
  const [error, setError] = useState(false);
  const [range, setRange] = useState<keyof typeof chartRanges>('1Y');
  const [candles, setCandles] = useState(true);
  useEffect(() => {
    const controller = new AbortController();
    rapoGet<History>(`/history/${encodeURIComponent(symbol)}?limit=1733`, controller.signal)
      .then(setHistory).catch(() => {if (!controller.signal.aborted) setError(true);});
    return () => controller.abort();
  }, [symbol]);

  return <>
    <div className="q-title"><div><h1>{companyNames[symbol] ?? symbol}</h1><p>{symbol} · NSE EQ</p></div>
      <button className="q-secondary" aria-pressed={watched} onClick={toggle}>{watched ? 'Remove from watchlist' : 'Add to watchlist'}</button>
    </div>
    <GlassPanel>
      <div className="mq-section-header"><h2>Price history</h2><ClosingPrice symbol={symbol}/></div>
      <div className="rt-ranges" aria-label="Chart timeframe">
        {Object.keys(chartRanges).map(value => <button key={value} type="button" aria-pressed={range === value}
          onClick={() => setRange(value as keyof typeof chartRanges)}>{value}</button>)}
        <button type="button" onClick={() => setCandles(!candles)}>{candles ? 'Line' : 'Candles'}</button>
      </div>
      {history?.records.length ? <Suspense fallback={<p role="status">Loading chart…</p>}>
        <TradingChart key={range} bars={history.records.slice(-chartRanges[range])} candles={candles} dark={dark}/>
        <p className="q-muted">{history.source_name}</p>
      </Suspense> : <p role="status">{error ? 'Price history unavailable' : history ? 'Awaiting verified daily reports' : 'Loading exchange observations…'}</p>}
    </GlassPanel>
  </>;
}

function StrategyLab() {
  return <div className="rt-study">
    <header className="rt-page-header"><div><h1>Strategy Lab</h1>
      <p>Compare archived model allocations and research results.</p></div>
      <StatusBadge tone="research">Historical research</StatusBadge>
    </header>
    <GlassPanel><h2>Research and qualification</h2>
      <p>Archived targets are available for comparison. Current strategy decisions require qualified inputs and operator approval.</p>
      <ArchivedAllocation compare/>
      <a className="rt-link" href="/live-strategies">View live strategy readiness</a>
    </GlassPanel>
  </div>;
}

function QuantLab() {
  return <>
    <div className="q-title"><div><h1>Quant Lab</h1><p>RAPO study qualification and portfolio evidence</p></div>
      <StatusBadge tone="caution">Standby</StatusBadge></div>
    <GlassPanel><h2>Historical research</h2><p>The archived forecasts, covariance diagnostics and HMM series require a source approved for publication.</p></GlassPanel>
    <RapoStudy openStock={symbol => {location.href = '/stocks/' + encodeURIComponent(symbol);}}/>
  </>;
}

function Terminal() {
  const [route, setRoute] = useState(location.pathname);
  const [dark, setDark] = useState(() => localStorage.getItem('qlab-theme') !== 'light');
  const [query, setQuery] = useState('');
  const [watch, setWatch] = useState(readWatchlist);
  const [instruments, setInstruments] = useState<Instrument[]>([]);
  const [failed, setFailed] = useState(false);
  const [opaque, setOpaque] = useState(() => localStorage.getItem('rapo-opaque') === 'true');
  const [refreshFailed, setRefreshFailed] = useState(false);
  const [chartSymbol, setChartSymbol] = useState('RELIANCE');
  const [chartInterval, setChartInterval] = useState<1|5|15|30>(1);
  const close = useCloseSnapshot();
  const saved = useSavedPortfolio(['/', '/portfolio', '/orders'].includes(route));
  const knownSymbols = new Set(instruments.map(item=>item.symbol));
  const liveWatch = watch.filter(symbol=>knownSymbols.has(symbol));
  const liveHoldings = saved.account?.positions.map(row=>row.symbol).filter(symbol=>knownSymbols.has(symbol))??[];
  const liveFeed = useRapoLiveFeed({enabled:['/', '/portfolio', '/orders'].includes(route),chartSymbol,interval:chartInterval,
    watch:liveWatch,holdings:liveHoldings});
  const currentAccount = deriveRapoValuation(saved.account,liveFeed.quotes,liveFeed.status.market_state);
  const stock = route.match(/^\/stocks\/([A-Z0-9-]+)$/)?.[1];
  const market = route === '/markets' || route === '/watchlist';

  useEffect(() => {
    const controller = new AbortController();
    rapoGet<Instrument[]>('/instruments', controller.signal).then(setInstruments)
      .catch(() => {if (!controller.signal.aborted) setFailed(true);});
    const onBack = () => setRoute(location.pathname);
    window.addEventListener('popstate', onBack);
    return () => {
      controller.abort();
      window.removeEventListener('popstate', onBack);
    };
  }, []);
  useLayoutEffect(() => {
    const theme = dark ? 'dark' : 'light';
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme;
    document.documentElement.dataset.transparency = opaque ? 'reduced' : 'normal';
    localStorage.setItem('qlab-theme', theme);
    localStorage.setItem('rapo-opaque', String(opaque));
  }, [dark, opaque]);
  useEffect(() => {localStorage.setItem('rapo-watchlist', JSON.stringify(watch));}, [watch]);

  function navigate(path: string) {
    if (path === location.pathname) return;
    history.pushState({}, '', path);
    setRoute(path);
    window.scrollTo({top: 0, behavior: 'instant'});
  }
  function openStock(symbol: string) {
    setQuery('');
    navigate('/stocks/' + encodeURIComponent(symbol));
  }
  function toggle(symbol: string) {
    setWatch(list => list.includes(symbol) ? list.filter(item => item !== symbol) : [...list, symbol]);
  }
  async function refresh() {
    setRefreshFailed(false);
    try {
      await saved.refresh();
    } catch {
      setRefreshFailed(true);
    }
  }

  const marketProps = {instruments, quotes: {}, watch, mode, choose: openStock, toggle,
    busy: false, exchangeClose: true, query, onlyWatch: route === '/watchlist'} as const;
  const phase = calendarStatus(close?.market_phase) ?? 'Session unconfirmed';
  return <AppShell rapo route={route} navigate={navigate} dark={dark} setDark={setDark} query={query}
    setQuery={setQuery} mode={mode} changeMode={() => {}} locked account={currentAccount}
    connection={close?.session ? 'Close available' : 'Awaiting close'} marketState={phase} sourceLabel="NSE close reference · Paper only">
    {failed && <p role="alert">The study instrument list could not be loaded.</p>}
    {refreshFailed && <p role="alert">The paper account could not be refreshed.</p>}
    <TransitionRegion identity={route} className="mq-page">
      {route === '/' && <RapoOverview instruments={instruments} watch={watch} account={currentAccount}
        accountSource={saved.source} activity={saved.activity} dark={dark} marketState={phase}
        navigate={navigate} openStock={openStock} liveQuotes={liveFeed.quotes}
        liveBars={liveFeed.bars} liveStatus={liveFeed.status} liveSeedSource={liveFeed.seedSource}
        chartSymbol={chartSymbol} setChartSymbol={setChartSymbol} chartInterval={chartInterval} setChartInterval={setChartInterval}/>}
      {market && <>
        <div className="q-title"><div><h1>{route === '/markets' ? 'Markets' : 'Watchlist'}</h1><p>NSE equity closing references</p></div></div>
        <MarketCards {...marketProps}/>
        <GlassPanel><MarketTable {...marketProps}/></GlassPanel>
      </>}
      {stock && (instruments.length && !instruments.some(item => item.symbol === stock)
        ? <EmptyState title="Instrument unavailable">Choose an instrument from Markets.</EmptyState>
        : <Stock key={stock} symbol={stock} dark={dark} watched={watch.includes(stock)} toggle={() => toggle(stock)}/>)}
      {route === '/portfolio' && <>
        <div className="q-title"><div><h1>Portfolio</h1><p>{saved.source}</p></div></div>
        <div className="rt-study-link"><a className="rt-link" href="/rapo/portfolios">RAPO strategy portfolios</a></div>
        <PortfolioCloseReference instruments={instruments} watch={watch}/>
        <PortfolioSummary account={currentAccount} mode={mode} fees={saved.fees}/>
        <HoldingsTable account={currentAccount} choose={openStock}/>
        <GlassPanel><h2>Recent virtual instructions</h2><OrdersTable activity={saved.activity} compact/></GlassPanel>
      </>}
      {route === '/orders' && <GlassPanel><div className="mq-section-header"><h1>Order history</h1>
        <button className="q-secondary" onClick={refresh}>Refresh activity</button></div><OrdersTable activity={saved.activity}/></GlassPanel>}
      {route === '/rapo/portfolios' && <RapoStudy openStock={openStock} instruments={instruments}/>}
      {route === '/live-strategies' && <RapoStudy liveStrategies openStock={openStock} instruments={instruments}/>}
      {route === '/strategy' && <StrategyLab/>}
      {route === '/quant' && <QuantLab/>}
      {route === '/settings' && <GlassPanel><h1>Settings</h1>
        <h2>Appearance &amp; accessibility</h2>
        <button className="q-secondary" onClick={() => setDark(!dark)}>Switch to {dark ? 'light' : 'dark'} theme</button>
        <label className="q-check"><input type="checkbox" checked={opaque} onChange={event => setOpaque(event.target.checked)}/> Prefer opaque surfaces</label>
        <h2>Study environment</h2><p>Paper only · Collector off · Asia/Kolkata</p>
        <p>Watchlist and appearance preferences are saved in this browser.</p>
      </GlassPanel>}
    </TransitionRegion>
  </AppShell>;
}

createRoot(document.getElementById('root')!).render(<ExchangeClosesProvider><Terminal/></ExchangeClosesProvider>);
