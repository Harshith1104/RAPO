"""Bound the real proof to two pilot stocks and a documented October calendar."""
from datetime import datetime,timezone
from .operator import OUT,DB,freeze
from .ledger import Ledger
from .data import DataChain
from research.nse_data_recovery.controls import json_new

def main():
    store=Ledger(DB);dates=['01','05','06','07','08','09','12','13','14','15','16','19','21','22','23','26','27','28','29','30']
    cal=dict(version='NSE_CM_OCT2026_BOUNDED_V1',source='https://nsearchives.nseindia.com/content/circulars/CMTR71775.pdf',
        scope='October2026 regular-session schedule only; Oct2/20 holidays; append exceptional closure/session notices before extending',
        sessions=[dict(session_date='2026-10-'+d,start='2026-10-'+d+'T09:15:00+05:30',end='2026-10-'+d+'T15:30:00+05:30',type='REGULAR') for d in dates],
        independently_observed_publication_at=None,calendar_complete_outside_scope=False)
    event=DataChain(store).register('CALENDAR',cal);json_new(OUT/'calendar.json',cal)
    json_new(OUT/'collection_protocol.json',dict(frozen_at=datetime.now(timezone.utc).isoformat(),pilot=['ICICIBANK','INFY'],candidate_population=40,
        selection='B4.4 internally clean window, unchanged current/historical key candidates; not profitability',
        requests='one official master, two daily snapshots per pilot, one actions response per pilot; max2 attempts on transient errors; stop401/403/429',
        price_basis='UNKNOWN until supported; no automatic adjustment',completion='two identical post-close+30min observations at least2seconds apart',
        passive_mode='OFF',source_published_at=None,predictions=0))
    e=freeze(store);json_new(OUT/'frozen_experiment_manifest.json',e)
    print('Prepared OFF research ledger, bounded calendar, saved Ridge/momentum specification. No predictions.')

if __name__=='__main__':main()
