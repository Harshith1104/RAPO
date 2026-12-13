import {RapoLivePreview} from './RapoLivePreview';
import type {Instrument} from '../api';
import {lazy, Suspense, useEffect, useMemo, useState} from 'react';
import {readApiResponse} from '../api';
import {Icon, StatusBadge} from './primitives';

const StudyNavChart = lazy(() => import('./StudyNavChart').then(module => ({default: module.StudyNavChart})));

type Money = string | number | null;
type Holding = {symbol: string; quantity: number; average_paise: number | null; mark_paise: number | null};
type Portfolio = {
  id: string; name: string; status: string; reason: string;
  configured_capital_inr: Money; initial_capital_inr: Money; cash: Money; nav: Money;
  holdings: Holding[]; activation: string | null; trade_count: number;
};
type Study = {portfolios: Portfolio[]; study_months: number; interim_review_month: number; cost_policy_status: string; recorder: string};
type History = {sessions: {
  session: string; observed_at: string; collector: string;
  portfolios: (Pick<Portfolio, 'id' | 'status' | 'cash' | 'nav'> & {trade_count: number | null})[];
}[]};
type Tab = 'Overview' | 'Strategy allocations' | 'Rebalance preview' | 'Daily history' | 'Evidence';
const studyTabs: Tab[] = ['Overview', 'Daily history', 'Evidence'];
const strategyTabs: Tab[] = ['Overview', 'Strategy allocations', 'Rebalance preview', 'Daily history', 'Evidence'];
const inr = new Intl.NumberFormat('en-IN', {style: 'currency', currency: 'INR'});
const amount = (value: Money) => value === null ? '—' : inr.format(Number(value));
const paise = (value: number | null) => amount(value === null ? null : value / 100);
const label = (value: string) => value.replaceAll('_', ' ').toLowerCase();
const names: Record<string, string> = {
  'RAPO-PAPER-S1': 'Frozen Ridge ranking',
  'RAPO-PAPER-S2': 'Calibrated returns and covariance',
  'RAPO-PAPER-S3': 'Causal regime-conditioned covariance',
};

type ArchivedTarget = {id: string; name: string; weights: {symbol: string; weight: number}[];
  cash_weight: number; equity_weight: number; risk_daily: number | null; information_through: string};
type StrategyArchive = {dates: string[]; default_date: string; source_label: string;
  snapshots: Record<string, Record<string, ArchivedTarget>>;
  research?: {
    rank: {model: string; mean_ic: number; dates: number; interval: {low: number | null; high: number | null}}[];
    risk: {model: string; gaussian_loss: number}[];
    rama_x_verdict: string;
  };
};
const decimal = (value: number | null) => value == null ? '—' : value.toFixed(4);

export function ArchivedAllocation({portfolio, compare = false}: {portfolio?: Portfolio; compare?: boolean}) {
  const [archive, setArchive] = useState<StrategyArchive>();
  const [date, setDate] = useState('');
  const [strategy, setStrategy] = useState('S1');
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    fetch('/api/rapo/strategy-archive', {signal: controller.signal})
      .then(readApiResponse<StrategyArchive>)
      .then(data => {setArchive(data); setDate(data.default_date);})
      .catch(() => {if (!controller.signal.aborted) setFailed(true);});
    return () => controller.abort();
  }, []);
  const targets = archive?.snapshots[date];
  const target = targets?.[portfolio?.id.slice(-2) ?? strategy];
  const capital = portfolio?.configured_capital_inr;
  const pct = (v: number) => `${(v * 100).toFixed(2)}%`;
  const proposed = (v: number) => capital == null ? '—' : inr.format(Number(capital) * v);
  return <section aria-label="Historical target allocation" className="rt-archived-allocation">
    <h3>Historical target allocation</h3>
    <p className="rt-muted">Archived research weights.{portfolio && ' Illustrative values use the proposed capital.'}</p>
    {failed ? <p role="status">Private research archive unavailable or disabled.</p> : !archive ? <p role="status">Loading archived allocation…</p> : <>
      <label>Evaluation date <select value={date} onChange={e => setDate(e.target.value)}>
        {[...archive.dates].reverse().map(d => <option key={d} value={d}>{d}</option>)}
      </select></label>
      <p className="rt-muted">{archive.source_label}</p>
      {compare && targets && Object.keys(targets).length > 0 && <div className="q-table">
        <table><caption>Historical strategy comparison</caption><thead><tr>
          <th scope="col">Strategy</th><th scope="col">Equity target</th><th scope="col">Cash target</th>
          <th scope="col">Estimated daily volatility</th>
        </tr></thead><tbody>{Object.entries(targets).sort(([a], [b]) => a.localeCompare(b)).map(([id, row]) =>
          <tr key={id}><th scope="row">{id} · {row.name}</th><td>{pct(row.equity_weight)}</td>
            <td>{pct(row.cash_weight)}</td><td>{row.risk_daily == null ? '—' : pct(row.risk_daily)}</td></tr>
        )}</tbody></table>
      </div>}
      {!portfolio && targets && <label>Model <select value={strategy} onChange={event => setStrategy(event.target.value)}>
        {Object.entries(targets).sort(([a], [b]) => a.localeCompare(b)).map(([id, row]) =>
          <option key={id} value={id}>{id} · {row.name}</option>)}
      </select></label>}
      {target ? <>
        <p>Information through {target.information_through} · Equity {pct(target.equity_weight)} · Cash {pct(target.cash_weight)} · Estimated daily volatility {target.risk_daily == null ? '—' : pct(target.risk_daily)}</p>
        <div className="q-table"><table>{compare && <caption>{portfolio?.name ?? target.name} target constituents</caption>}
          <thead><tr><th>Stock</th><th>Target weight</th>{portfolio && <th>Illustrative target value</th>}</tr></thead><tbody>
          {target.weights.filter(w => w.weight > 1e-8).sort((a,b) => b.weight-a.weight).map(w => <tr key={w.symbol}><td>{w.symbol}</td><td>{compare ? <span className="rt-weight">
            <meter min={0} max={1} value={w.weight} aria-label={w.symbol + ' target weight'}/>
            <span>{pct(w.weight)}</span></span> : pct(w.weight)}</td>{portfolio && <td>{proposed(w.weight)}</td>}</tr>)}
          <tr><td>Cash reserve</td><td>{pct(target.cash_weight)}</td>{portfolio && <td>{proposed(target.cash_weight)}</td>}</tr>
        </tbody></table></div>
      </> : <p>No archived target for this date.</p>}
    </>}
    {!portfolio && archive?.research && <div className="rt-strategy-evidence">
      <section className="rt-panel">
        <h3>RAMA-Rank model evidence</h3>
        <p className="rt-muted">Rank IC measures agreement with realized stock order. An interval spanning zero leaves the direction uncertain.</p>
        <div className="q-table"><table><thead><tr><th>Model</th><th>Mean rank IC</th><th>95% block interval</th><th>Dates</th></tr></thead>
          <tbody>{archive.research.rank.map(row => <tr key={row.model}><th scope="row">{row.model}</th>
            <td>{decimal(row.mean_ic)}</td><td>{decimal(row.interval.low)} to {decimal(row.interval.high)}</td><td>{row.dates}</td>
          </tr>)}</tbody></table></div>
      </section>
      <section className="rt-panel">
        <h3>HMM and RAMA-X research</h3>
        <p className="rt-muted">Gaussian loss evaluates archived covariance forecasts. Lower values are better on the evaluated sample.</p>
        <div className="q-table"><table><thead><tr><th>Risk model</th><th>Mean Gaussian loss</th></tr></thead>
          <tbody>{archive.research.risk.map(row => <tr key={row.model}><th scope="row">{row.model}</th>
            <td>{decimal(row.gaussian_loss)}</td></tr>)}</tbody></table></div>
        <p className="rt-muted">{archive.research.rama_x_verdict}.</p>
      </section>
    </div>}
  </section>;
}

export function RapoStudy({openStock, instruments, liveStrategies = false}: {
  openStock: (symbol: string) => void; instruments?: Instrument[]; liveStrategies?: boolean;
}) {
  const [study, setStudy] = useState<Study>();
  const [history, setHistory] = useState<History>();
  const [selected, setSelected] = useState('');
  const [tab, setTab] = useState<Tab>('Overview');
  const [failed, setFailed] = useState(false);
  const [historyFailed, setHistoryFailed] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    const refresh = () => {
      fetch('/api/rapo/portfolios', {signal: controller.signal})
        .then(readApiResponse<Study>).then(data => {setStudy(data);setFailed(false);})
        .catch(() => {if (!controller.signal.aborted) setFailed(true);});
      fetch('/api/rapo/study-history', {signal: controller.signal})
        .then(readApiResponse<History>).then(data => {setHistory(data);setHistoryFailed(false);})
        .catch(() => {if (!controller.signal.aborted) setHistoryFailed(true);});
    };
    refresh();
    const timer = window.setInterval(refresh, 60_000);
    return () => {controller.abort();window.clearInterval(timer);};
  }, []);
  const portfolio = study?.portfolios.find(row => row.id === selected) ?? study?.portfolios[0];
  const activity = useMemo(() => history?.sessions.flatMap(row => row.portfolios.filter(value => value.id === portfolio?.id)
    .map(value => ({...value, session: row.session, collector: row.collector}))) ?? [], [history, portfolio?.id]);
  const activeRows = useMemo(() => portfolio?.activation
    ? activity.filter(row => row.session >= portfolio.activation!.slice(0, 10))
    : [], [activity, portfolio?.activation]);
  const navPoints = useMemo(() => activeRows.map(row => ({session: row.session, nav: row.nav === null ? null : Number(row.nav)})),
    [activeRows]);
  const observedNav = navPoints.flatMap(row => row.nav === null ? [] : [row.nav]);
  const latestNav = navPoints.at(-1)?.nav;
  const peakNav = observedNav.length ? Math.max(...observedNav) : null;
  const drawdown = latestNav != null && peakNav != null && peakNav > 0 ? (latestNav / peakNav - 1) * 100 : null;

  return <div className="rt-study">
    <header className="rt-page-header"><div><h1>{liveStrategies ? 'Live Strategies' : 'RAPO Portfolios'}</h1>
      <p>{liveStrategies ? 'Compare strategy targets and check paper orders.' : 'Six-month paper study · Asia/Kolkata'}</p></div>
      <span className="rt-date"><Icon name="shield"/>Paper only</span></header>
    {failed && <p role="alert">The study ledgers could not be verified.</p>}
    {!failed && !portfolio && <p role="status">Loading study ledgers…</p>}
    {study && portfolio && <>
      <section className="rt-strategies" aria-label="Study portfolios">
        {study.portfolios.map(row => <button className="rt-panel rt-strategy" key={row.id} type="button"
          aria-pressed={row.id === portfolio.id} onClick={() => setSelected(row.id)}>
          <span className="rt-strategy-top"><Icon name="strategy"/><span>{row.id}</span></span>
          <strong>{row.name}</strong><span className="rt-muted">{names[row.id]}</span>
          <span className="rt-strategy-bottom"><span>{amount(row.nav)} <small>NAV</small></span><StatusBadge tone="caution">{label(row.status)}</StatusBadge></span>
        </button>)}
      </section>
      <section className="rt-panel rt-study-detail">
        <header className="rt-panel-heading"><div><h2>{portfolio.name}</h2><p>{portfolio.reason}</p></div>
          <span className="rt-muted">{portfolio.activation ? `Started ${portfolio.activation}` : 'Activation pending'}</span></header>
        <div className="rt-ranges rt-study-tabs" aria-label="Portfolio views">
          {(liveStrategies ? strategyTabs : studyTabs).map(name =>
            <button key={name} type="button" aria-pressed={name===tab} onClick={() => setTab(name)}>{name}</button>)}
        </div>
        {tab === 'Overview' && <>
          {liveStrategies && instruments && <RapoLivePreview quotesOnly strategy={portfolio.id.slice(-2)} instruments={instruments}/>}
          <dl className="rt-study-metrics">
            <div><dt>Proposed capital</dt><dd>{amount(portfolio.configured_capital_inr)}</dd></div>
            <div><dt>Funded capital</dt><dd>{amount(portfolio.initial_capital_inr)}</dd></div>
            <div><dt>Cash</dt><dd>{amount(portfolio.cash)}</dd></div>
            <div><dt>NAV</dt><dd>{amount(portfolio.nav)}</dd></div>
            <div><dt>Holdings</dt><dd>{portfolio.holdings.length}</dd></div>
            <div><dt>Paper fills</dt><dd>{portfolio.trade_count}</dd></div>
          </dl>
          {!liveStrategies && <ArchivedAllocation portfolio={portfolio}/>}
          {!liveStrategies && instruments && <RapoLivePreview key={portfolio.id} strategy={portfolio.id.slice(-2)} instruments={instruments}/>}
          <h3>Holdings</h3>
          {portfolio.holdings.length ? <div className="q-table"><table><thead><tr><th>Stock</th><th>Shares</th>
            <th>Average cost</th><th>Verified mark</th></tr></thead>
            <tbody>{portfolio.holdings.map(row => <tr key={row.symbol}><td><button type="button" className="rt-link" onClick={() => openStock(row.symbol)}>{row.symbol}</button></td>
              <td>{row.quantity}</td><td>{paise(row.average_paise)}</td><td>{paise(row.mark_paise)}</td></tr>)}</tbody></table></div>
            : <p className="rt-muted">No holdings recorded.</p>}
          <h3>Performance</h3>
          {observedNav.length >= 2 ? <>
            <dl className="rt-study-metrics">
              <div><dt>Recorded NAV</dt><dd>{amount(latestNav ?? null)}</dd></div>
              <div><dt>Drawdown from recorded peak</dt><dd>{drawdown == null ? '—' : `${drawdown.toFixed(2)}%`}</dd></div>
              <div><dt>Benchmark</dt><dd>—</dd></div>
            </dl>
            <Suspense fallback={<p role="status">Loading recorded NAV chart…</p>}><StudyNavChart rows={navPoints}/></Suspense>
          </> : <p className="rt-muted">NAV history and drawdown need recorded valuations over an active study period.</p>}
          <p className="rt-muted">Daily P&amp;L and benchmark returns require qualified records.</p>
        </>}
        {tab === 'Strategy allocations' && <ArchivedAllocation portfolio={portfolio} compare/>}
        {tab === 'Rebalance preview' && <div className="rt-evidence">
          <h3>Decision readiness</h3>
          <dl className="rt-balance">
            <div><dt>Portfolio qualification</dt><dd>{label(portfolio.status)}</dd></div>
            <div><dt>Funded capital</dt><dd>{amount(portfolio.initial_capital_inr)}</dd></div>
            <div><dt>Cost and slippage policy</dt><dd>{label(study.cost_policy_status)}</dd></div>
          </dl>
          <p className="rt-muted">{portfolio.reason} Check an individual instrument to see its Upstox quote and modeled paper-order costs.</p>
          {instruments && <RapoLivePreview key={portfolio.id} strategy={portfolio.id.slice(-2)} instruments={instruments} initiallyOpen/>}
        </div>}
        {tab === 'Daily history' && <div>
          <h3>Recorded checkpoints</h3>
          {historyFailed ? <p role="alert">Daily checkpoints could not be loaded.</p> : !history
            ? <p role="status">Loading daily reports…</p> : !activity.length
            ? <p className="rt-muted">No daily checkpoints recorded for this portfolio.</p>
            : <div className="q-table"><table><thead><tr><th>Session (IST)</th><th>Status</th><th>Cash</th>
              <th>NAV</th><th>Fills</th><th>Collector</th></tr></thead>
              <tbody>{activity.slice().reverse().map(row => <tr key={row.session}><td>{row.session}</td><td>{label(row.status)}</td>
                <td>{amount(row.cash)}</td><td>{amount(row.nav)}</td><td>{row.trade_count ?? '—'}</td><td>{row.collector}</td></tr>)}</tbody>
            </table></div>}
          <h3>Execution history</h3><p className="rt-muted">{portfolio.trade_count} paper fills recorded.</p>
        </div>}
        {tab === 'Evidence' && <div className="rt-evidence">
          <h3>Qualification and controls</h3>
          <dl className="rt-balance"><div><dt>Model</dt><dd>{names[portfolio.id]}</dd></div>
            <div><dt>Capital proposal</dt><dd>{amount(portfolio.configured_capital_inr)}</dd></div>
            <div><dt>Cost and slippage policy</dt><dd>{label(study.cost_policy_status)}</dd></div>
            <div><dt>Prospective recorder</dt><dd>{study.recorder}</dd></div>
            <div><dt>Planned duration</dt><dd>{study.study_months} months · review at month {study.interim_review_month}</dd></div>
          </dl>
          <p className="rt-muted">{portfolio.reason} Risk review and operator approval are required for activation.</p>
          <div className="rt-research-links">{!liveStrategies && <a href="/live-strategies">Strategy qualification</a>}<a href="/quant">Historical regime evidence</a></div>
        </div>}
      </section>
      <section className="rt-panel">
        <header className="rt-panel-heading"><h2>Portfolio comparison</h2></header>
        <div className="q-table"><table><thead><tr><th>Portfolio</th><th>Funded capital</th><th>NAV</th><th>Paper fills</th><th>Status</th></tr></thead>
          <tbody>{study.portfolios.map(row => <tr key={row.id}><th scope="row">{row.name}</th>
            <td>{amount(row.initial_capital_inr)}</td><td>{amount(row.nav)}</td><td>{row.trade_count}</td><td>{label(row.status)}</td></tr>)}</tbody></table></div>
        <p className="rt-muted">— indicates unavailable. Zero fills is a recorded count.</p>
      </section>
    </>}
  </div>;
}
