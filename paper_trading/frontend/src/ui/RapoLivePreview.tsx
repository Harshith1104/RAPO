import {useState, type FormEvent} from 'react';
import {money, type Instrument} from '../api';

type Preview = {
  connection: string;
  quote: {price_paise: number; market_timestamp: string; eligible_at_request?: boolean; market_state?: string} | null;
  estimate: {modeled_price_paise: number; fee_paise: number; cash_delta_paise: number} | null;
  reasons: string[];
  strategy_reason: string;
};

export function RapoLivePreview({strategy, instruments, initiallyOpen = false, quotesOnly = false}: {strategy: string; instruments: Instrument[]; initiallyOpen?: boolean; quotesOnly?: boolean}) {
  const [symbol, setSymbol] = useState('RELIANCE');
  const [side, setSide] = useState('BUY');
  const [quantity, setQuantity] = useState('1');
  const [busy, setBusy] = useState(false);
  const [preview, setPreview] = useState<Preview>();
  const [error, setError] = useState('');

  async function run(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError('');
    setPreview(undefined);
    try {
      const response = await fetch('/api/rapo/live-paper-preview', {
        method: 'POST',
        headers: {'Content-Type': 'application/json', 'X-RAPO-Preview': '1'},
        body: JSON.stringify({strategy, symbol, side, quantity: Number(quantity)}),
      });
      if (response.status === 404) {
        setError('Private Upstox previews are disabled on this installation.');
      } else if (!response.ok) {
        setError('The quote preview is unavailable.');
      } else {
        setPreview(await response.json());
      }
    } catch {
      setError('The quote preview could not reach RAPO.');
    } finally {
      setBusy(false);
    }
  }

  const form = <>
    <p>{quotesOnly ? 'View the last traded price and exchange timestamp from Upstox.'
      : 'Request an authenticated quote and check the purchase or sale. Portfolio qualification remains in effect.'}</p>
    <form onSubmit={run} onChange={() => {setPreview(undefined); setError('');}}>
      <fieldset disabled={busy}>
        <label>Instrument <select value={symbol} onChange={event => setSymbol(event.target.value)}>
          {instruments.map(row => <option key={row.symbol} value={row.symbol}>{row.symbol}</option>)}
        </select></label>{' '}
        {!quotesOnly && <><label>Side <select value={side} onChange={event => setSide(event.target.value)}>
          <option value="BUY">Buy</option><option value="SELL">Sell</option>
        </select></label>{' '}
        <label>Shares <input required type="number" min="1" max="100000" value={quantity}
          onChange={event => setQuantity(event.target.value)}/></label>{' '}</>}
        <button className="q-secondary" disabled={!instruments.length}>
          {busy ? 'Checking quote…' : quotesOnly && preview ? 'Refresh quote' : 'Check quote'}
        </button>
      </fieldset>
    </form>
    {error && <p role="alert">{error}</p>}
    {preview && <div role="status">
      <p>{preview.connection}{preview.quote && <> · {money(preview.quote.price_paise)} · {
        new Date(preview.quote.market_timestamp).toLocaleString('en-IN', {timeZone: 'Asia/Kolkata'})
      } IST</>}</p>
      {quotesOnly && preview.quote && <p className="rt-muted">
        {preview.quote.eligible_at_request ? 'Fresh during the normal session when checked.'
          : 'Last reported trade. A fresh normal-session quote was unavailable.'}
      </p>}
      {!quotesOnly && preview.estimate && <p>Modeled price {money(preview.estimate.modeled_price_paise)} ·
        Fee {money(preview.estimate.fee_paise)} · Cash change {money(preview.estimate.cash_delta_paise)}</p>}
      {!quotesOnly && preview.reasons.length > 0 && <ul>{preview.reasons.map(reason => <li key={reason}>{reason}</li>)}</ul>}
      {!quotesOnly && <p>{preview.strategy_reason} This check recorded zero fills.</p>}
    </div>}
  </>;
  return quotesOnly
    ? <section className="rt-panel"><h3>Upstox market quote</h3>{form}</section>
    : <details className="rt-panel" open={initiallyOpen || undefined}><summary>Upstox paper-order preview</summary>{form}</details>;
}
