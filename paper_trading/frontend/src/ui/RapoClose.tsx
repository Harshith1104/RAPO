import {createContext, useContext, useEffect, useState, type ReactNode} from 'react';
import {money, type Instrument} from '../api';
import {GlassPanel} from './primitives';

type CloseSnapshot = {
  session: string | null;
  latest_completed_session: string | null;
  prices: Record<string, number>;
  previous_closes?: Record<string, number>;
  market_phase?: string;
};
const ExchangeCloses = createContext<CloseSnapshot | undefined>(undefined);
const dateLabel = new Intl.DateTimeFormat('en-IN', {dateStyle: 'medium', timeZone: 'UTC'});

export function ExchangeClosesProvider({children}: {children: ReactNode}) {
  const [snapshot, setSnapshot] = useState<CloseSnapshot>();
  useEffect(() => {
    const controller = new AbortController();
    async function refresh() {
      try {
        const response = await fetch('/api/rapo/exchange-closes', {signal: controller.signal});
        if (!response.ok) throw Error('Closing price endpoint unavailable');
        setSnapshot(await response.json());
      } catch {
        if (!controller.signal.aborted) {
          setSnapshot(previous => previous ?? {session: null, latest_completed_session: null, prices: {}});
        }
      }
    }
    void refresh();
    const interval = window.setInterval(refresh, 300_000);
    return () => {controller.abort(); window.clearInterval(interval);};
  }, []);
  return <ExchangeCloses.Provider value={snapshot}>{children}</ExchangeCloses.Provider>;
}

export function useCloseSnapshot() {
  return useContext(ExchangeCloses);
}

export function calendarStatus(phase?: string) {
  const names: Record<string, string> = {
    PRE_OPEN: 'Before session · NSE calendar',
    SCHEDULED_SESSION: 'Scheduled session · NSE calendar',
    AWAITING_RECONCILIATION: 'Closing window · NSE calendar',
    POST_CLOSE: 'Market closed · NSE calendar',
    NON_SESSION: 'Non-trading day · NSE calendar',
  };
  return phase ? names[phase] : undefined;
}

export function ClosingPrice({symbol}: {symbol: string}) {
  const snapshot = useCloseSnapshot();
  const close = snapshot?.prices[symbol];
  if (!snapshot?.session || close == null) return <span className="q-muted">Unavailable</span>;
  const latest = snapshot.session === snapshot.latest_completed_session;
  return <>
    <strong>{money(close)}</strong>
    <small style={{display: 'block'}}>{latest ? 'Last NSE close' : 'Saved NSE close'} · {dateLabel.format(new Date(snapshot.session))}</small>
  </>;
}

export function PortfolioCloseReference({instruments, watch}: {instruments: Instrument[]; watch: string[]}) {
  const snapshot = useCloseSnapshot();
  const featured = watch.length ? watch : ['RELIANCE', 'HDFCBANK', 'ICICIBANK', 'INFY', 'TCS'];
  const rows = featured.filter(symbol => instruments.some(item => item.symbol === symbol)).slice(0, 5);
  return <GlassPanel>
    <h2>NSE closing prices</h2>
    <p>Market reference. Portfolio NAV requires a funded account and an eligible valuation.</p>
    {snapshot?.session && rows.length ? <div className="q-table"><table>
      <thead><tr><th>Stock</th><th>Closing price</th></tr></thead>
      <tbody>{rows.map(symbol => <tr key={symbol}>
        <th scope="row"><a className="q-stock-link" href={'/stocks/' + encodeURIComponent(symbol)}>{symbol}</a></th>
        <td><ClosingPrice symbol={symbol}/></td>
      </tr>)}</tbody>
    </table></div> : <p>{snapshot ? 'No verified closing prices available.' : 'Checking the NSE archive…'}</p>}
  </GlassPanel>;
}
