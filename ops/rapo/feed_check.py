"""Bounded market-data delivery diagnostic. Prints counts and identity, never prices or frames."""
import asyncio
import gzip
import hashlib
import io
import json
from datetime import datetime, timedelta, timezone

import httpx
from paper_trading.b3_config import load_settings, silence_upstream_logs
from paper_trading.b3_connectivity import MASTER_URL, PILOT, select_pilot
from paper_trading.b3_provider import PilotProvider


async def check():
    silence_upstream_logs()
    settings = load_settings()
    if not settings.enabled or settings.error:
        raise ValueError('Market data unavailable')
    async with httpx.AsyncClient(timeout=10) as client:
        async with client.stream('GET', MASTER_URL) as response:
            response.raise_for_status()
            compressed = bytearray()
            async for chunk in response.aiter_bytes():
                compressed.extend(chunk)
                if len(compressed) > 32_000_000:
                    raise ValueError('Instrument master exceeds configured bound')
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as file:
        raw = file.read(100_000_001)
    if len(raw) > 100_000_000:
        raise ValueError('Expanded master too large')
    mapping = select_pilot(json.loads(raw))
    if any(k != 'NSE_EQ|' + v['isin'] for k, v in mapping.items()):
        raise ValueError('Instrument identity conflict')
    checked = datetime.now(timezone.utc)
    provider = PilotProvider(PILOT, settings, mapping)
    provider.mapping_report = {s: {'mapping_expires_at': (checked + timedelta(days=1)).isoformat()} for s in PILOT}
    stop = asyncio.Event()
    task = asyncio.create_task(provider.run(stop=stop))
    try:
        for _ in range(40):
            await asyncio.sleep(0.5)
            if task.done() or provider.reconnects or sum(provider.eligible(q) for q in provider.latest.values()) == len(PILOT):
                break
        states = provider.symbol_statuses(PILOT)
        return dict(checked_at=datetime.now(timezone.utc).isoformat(), master_sha256=hashlib.sha256(compressed).hexdigest(),
                    master_source=MASTER_URL, observations=provider.observations, decoded_messages=provider.messages,
                    subscribed=sorted(provider.requested_keys), reconnects=provider.reconnects,
                    eligible_symbols=[s for s, r in states.items() if r['eligible_for_paper']],
                    instrument_states={s:r['state'] for s,r in states.items()})
    finally:
        stop.set()
        await asyncio.wait_for(task, 12)


if __name__ == '__main__':
    print(json.dumps(asyncio.run(asyncio.wait_for(check(), 55)), indent=2))
