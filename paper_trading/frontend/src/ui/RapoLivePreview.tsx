import {useState, type FormEvent} from 'react';
import {money, type Instrument} from '../api';

type Preview = {
  connection: string;
  quote: {price_paise: number; market_timestamp: string} | null;
  estimate: {modeled_price_paise: number; fee_paise: number; cash_delta_paise: number} | null;
  reasons: string[];
  strategy_reason: string;
};

export function RapoLivePreview({strategy, instruments, initiallyOpen = false}: {strategy: string; instruments: Instrument[]; initiallyOpen?: boolean}) {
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

  return <details className="rt-panel" open={initiallyOpen || undefined}>
    <summary>Upstox paper-order preview</summary>
    <p>Request an authenticated quote and check the purchase or sale. Portfolio qualification remains in effect.</p>
    <form onSubmit={run} onChange={() => {setPreview(undefined); setError('');}}>
      <fieldset disabled={busy}>
        <label>Instrument <select value={symbol} onChange={event => setSymbol(event.target.value)}>
          {instruments.map(row => <option key={row.symbol} value={row.symbol}>{row.symbol}</option>)}
        </select></label>{' '}
        <label>Side <select value={side} onChange={event => setSide(event.target.value)}>
          <option value="BUY">Buy</option><option value="SELL">Sell</option>
        </select></label>{' '}
        <label>Shares <input required type="number" min="1" max="100000" value={quantity}
          onChange={event => setQuantity(event.target.value)}/></label>{' '}
        <button className="q-secondary" disabled={!instruments.length}>
          {busy ? 'Checking quote…' : 'Check quote'}
        </button>
      </fieldset>
    </form>
    {error && <p role="alert">{error}</p>}
    {preview && <div role="status">
      <p>{preview.connection}{preview.quote && <> · {money(preview.quote.price_paise)} · {
        new Date(preview.quote.market_timestamp).toLocaleString('en-IN', {timeZone: 'Asia/Kolkata'})
      } IST</>}</p>
      {preview.estimate && <p>Modeled price {money(preview.estimate.modeled_price_paise)} ·
        Fee {money(preview.estimate.fee_paise)} · Cash change {money(preview.estimate.cash_delta_paise)}</p>}
      {preview.reasons.length > 0 && <ul>{preview.reasons.map(reason => <li key={reason}>{reason}</li>)}</ul>}
      <p>{preview.strategy_reason} This check recorded zero fills.</p>
    </div>}
  </details>;
}
