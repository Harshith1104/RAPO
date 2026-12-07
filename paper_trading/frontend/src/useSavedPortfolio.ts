import {useCallback, useEffect, useState} from 'react';
import {readApiResponse, type Account, type Ledger} from './api';

type SavedPortfolio = {
  account: Account | null;
  fees_paise: number | null;
  orders: Ledger['orders'];
  valuation_session: string | null;
  archive_status?: string;
};
const sessionFormatter = new Intl.DateTimeFormat('en-IN', {dateStyle: 'medium', timeZone: 'UTC'});

export function useSavedPortfolio(enabled: boolean) {
  const [snapshot, setSnapshot] = useState<SavedPortfolio>();
  const [status, setStatus] = useState<'loading' | 'loaded' | 'failed'>('loading');

  const refresh = useCallback(async (signal?: AbortSignal) => {
    const res = await fetch('/api/rapo/saved-portfolio', {signal});
    setSnapshot(await readApiResponse<SavedPortfolio>(res));
    setStatus('loaded');
  }, []);

  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    const update = () => refresh(controller.signal)
      .catch(() => {if (!controller.signal.aborted) setStatus('failed');});
    void update();
    const timer = window.setInterval(update, 300_000);
    return () => {controller.abort(); window.clearInterval(timer);};
  }, [enabled, refresh]);

  const date = snapshot?.valuation_session
    ? 'NSE close · ' + sessionFormatter.format(new Date(snapshot.valuation_session))
    : undefined;
  const activity = snapshot ? {orders: snapshot.orders, journal: [], order_events: [], resets: []} : null;
  const source = snapshot?.archive_status === 'HISTORICAL_READ_ONLY' ? 'Historical paper account · read-only · no current valuation'
    : date ?? (snapshot?.account ? 'Saved cash and holdings'
    : status === 'loading' ? 'Loading saved paper account…'
      : status === 'failed' ? 'Saved paper account could not be loaded' : 'Saved paper account is unfunded');

  return {account: snapshot?.account ?? null, fees: snapshot?.fees_paise ?? null, activity, date, source, refresh};
}
