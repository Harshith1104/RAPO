"""Complete field-level comparisons, dated source notes and concise reports."""
from integrate import *


def main():
    now = datetime.now(timezone.utc).isoformat()
    official = pd.read_csv(DATA/'official_source_rows_128.csv',keep_default_na=False).to_dict('records')
    bykey = {(r['symbol'],r['session']):r for r in official}
    pilot = read(ORIGINAL/SPEC)['pilot']
    inventory = read(OUT/'existing_panel_inventory.json')
    comparisons = []
    content_keys = set()
    for item in inventory:
        p = ORIGINAL/item['panel']; d = pd.read_parquet(p)
        fields = {str(c).lower():c for c in d.columns if str(c).lower() in ('open','high','low','close','volume')}
        if len(fields) != 5: continue
        dates = pd.to_datetime(d.date).dt.strftime('%Y-%m-%d') if 'date' in d else pd.Index(pd.to_datetime(d.index)).strftime('%Y-%m-%d')
        for i,day in enumerate(dates):
            if day not in GAPS: continue
            row = d.iloc[i]; s = row.get('symbol',p.stem.removesuffix('_NS'))
            if s not in pilot: continue
            values = {f:row[c] for f,c in fields.items()}
            if any(pd.isna(v) for v in values.values()): continue
            source = bykey[(s,day)]; content_keys.add((s,day))
            differences = {f:Decimal(str(values[f]))-Decimal(str(source[f])) for f in values}
            changed = [f for f,v in differences.items() if v != 0]
            # Diagnostic only. Exact differences remain stored and never rounded away.
            material = [f for f,v in differences.items() if abs(v) > (Decimal('0') if f == 'volume' else Decimal('0.0001'))]
            comparisons.append(dict(panel=item['panel'],panel_sha256=item['sha256'],symbol=s,session=day,
                original_field_mapping=json.dumps(fields,sort_keys=True),
                existing_values=json.dumps({f:str(v) for f,v in values.items()},sort_keys=True),
                official_values=json.dumps({f:str(source[f]) for f in values},sort_keys=True),
                exact_difference_fields=';'.join(changed),beyond_0_0001_price_precision_fields=';'.join(material),
                volume_difference=str(differences['volume']),
                existing_close_over_official=str(Decimal(str(values['close']))/Decimal(str(source['close']))),
                existing_volume_over_official=str(Decimal(str(values['volume']))/Decimal(str(source['volume']))),
                classification='EXACT_OHLCV_MATCH' if not changed else 'PRECISION_DIFFERENCE_ONLY' if not material else 'VALUE_OR_BASIS_CONFLICT',
                resolution='KEEP_ORIGINAL_AND_NSE_VALUES; NO_ADJUSTMENT_OR_SUBSTITUTION'))
    table(OUT/'panel_field_reconciliation.csv',comparisons)
    provider = pd.read_csv(ORIGINAL/PROVIDER).to_dict('records')
    provider_keys = {(r['symbol'],r['session']) for r in provider}
    previous_keys = content_keys | provider_keys
    summary = dict(panels_inspected=len(inventory),ohlcv_comparisons=len(comparisons),
        classification_counts=dict(Counter(r['classification'] for r in comparisons)),
        prior_vendor_gap_content_positions=len(content_keys),prior_provider_gap_content_positions=len(provider_keys),
        prior_any_source_gap_content_positions=len(previous_keys),
        recovered_nse_positions=128,new_vs_prior_provider_positions=128-len(provider_keys),
        new_vs_all_existing_payload_positions=128-len(previous_keys),
        scope='All 128 are newly recovered original-source-panel gaps. 110 is relative only to the previous 18 provider positions, not to every existing vendor panel.',
        supersedes_for_field_comparison='existing_panel_gap_comparisons.csv is a broad overlap index including quality flags and uppercase unmapped fields. Use panel_field_reconciliation.csv for actual OHLCV comparison.',
        inventories_unchanged=True)
    save(OUT/'panel_reconciliation_summary.json',summary)
    docs = [
        dict(id='BRITANNIA_SPLIT',url='https://nsearchives.nseindia.com/content/circulars/CMPT39438.pdf',document_date='2018-11-20',
             fact='NSE Clearing announces 2-to-1 split, ex-date 2018-11-29, record date 2018-11-30; old ISIN INE216A01022. New ISIN value not specified. Old-ISIN early-pay-in persists over the ex/record dates.',
             limitation='New code INE216A01030 is observed in source rows; this notice alone does not name it or certify all history.'),
        dict(id='HDFCBANK_SPLIT',url='https://nsearchives.nseindia.com/content/circulars/CMPT42091.pdf',document_date='2019-09-09',
             fact='NSE Clearing announces 2-to-1 split, ex-date 2019-09-19, record date 2019-09-20; old ISIN INE040A01026.',limitation='Positive split fact, not complete action history.'),
        dict(id='HDFCBANK_IDENTITY',url='https://www.msei.in/SX-Content/Circulars/2019/September/Circular-8106.pdf',document_date='2019-09-11',
             fact='MSE listing notice names old INE040A01026 and new INE040A01034; new code effective for trades from ex-date 2019-09-19, record date 2019-09-20.',limitation='Other-exchange primary identity corroboration; not a complete NSE dated security master.'),
        dict(id='EICHERMOT_SPLIT',url='https://archives.nseindia.com/content/circulars/CMPT45406.pdf',document_date='2020-08-20',
             fact='NSE Clearing announces 10-to-1 split, ex-date 2020-08-24, record date 2020-08-25; old ISIN INE066A01013.',limitation='Positive split fact only; NSE listing CML45409 could not be fetched.'),
        dict(id='EICHERMOT_IDENTITY',url='https://www.msei.in/SX-Content/Circulars/2020/August/Circular-9380.pdf',document_date='2020-08-21',
             fact='MSE listing notice explicitly names INE066A01013 to INE066A01021 and states new identity applies to trades from ex-date 2020-08-24; record date 2020-08-25.',limitation='Other-exchange primary corroboration, not complete action/availability scope.'),
        dict(id='TATASTEEL_SPLIT_IDENTITY',url='https://archives.nseindia.com/content/circulars/CML53019.pdf',document_date='2022-07-20',
             fact='NSE listing notice names new INE081A01020, split from Rs10 to Re1, record-date identity change 2022-07-29 and applicability to trades from ex-date 2022-07-28.',limitation='Old code INE081A01012 independently observed in supplied raw rows; this notice names only the new code.'),
        dict(id='HDFCBANK_2025_BONUS',url='https://www.hdfcbank.com/content/bbp/repositories/723fb80a-2dde-42a3-9793-7ae1be57c87f/?path=%2FFooter%2FAbout+Us%2FOther+stakeholders%27+Information%2F2025%2Faug%2F28%2FSE-Disclosure-Allotment-Aug-28-2025.pdf',document_date='2025-08-28',
             fact='Issuer confirms allotment of one bonus share per existing share, record date 2025-08-27. This is outside the AX2 research period.',
             limitation='The six provider discrepancies are numerically consistent with a later 1:1 bonus adjustment. Causation and provider adjustment policy remain unproved; no factors are applied.'),
        dict(id='NSE_DATA_DICTIONARY',url='https://archives.nseindia.com/content/press/Data_details_CM.pdf',document_date=None,
             fact='NSE distinguishes official close from last traded price; traded quantity counts shares and turnover is rupee value. Symbol/series/ISIN masters are separate records.',
             limitation='General historical specification uses an older layout; not proof of historical release vintage or complete unit continuity of these files.'),
    ]
    for d in docs:
        d.update(inspected_at=now,retrieval_method='web tool primary-source text inspection',original_pdf_bytes_saved=False,
                 evidence_kind='STRUCTURED_PARAPHRASE; NOT_ORIGINAL_PDF',historical_dissemination_timestamp_verified=False,
                 historical_ohlcv_availability_qualified=False)
    save(OUT/'primary_source_identity_notes.json',dict(inspected_at=now,documents=docs,full_action_scope_certified=False))
    table(OUT/'frozen_gate_reassessment.csv',[
        dict(gate='Source-content recovery',status='PASS',evidence='8 valid ZIPs; 128 unique EQ pilot rows; 0 original content gaps',scope='Staged-file content, not remotely authenticated origin'),
        dict(gate='Source URL and actual download provenance',status='UNVERIFIED',evidence='8 web routes inaccessible; direct HTTPS DNS failure; no original download receipts',scope='No invented retrieval dates, HTTP success or publication times'),
        dict(gate='Historical availability/version',status='FAIL',evidence='No contemporary observation/version or supported conservative historical availability bound',scope='Frozen qualified_observation remains false for every row'),
        dict(gate='Correction completeness',status='FAIL',evidence='150 positive retrospective action facts; complete coverage/absence not established',scope='Known facts retained; 63 action-ISIN conflicts recorded'),
        dict(gate='Identity continuity',status='PARTIAL_EVIDENCE_FAIL',evidence='All 128 gap ISIN checksums and adjacent identities agree; 5 split transitions investigated',scope='Positive identity facts do not certify an adequate complete chronological interval'),
        dict(gate='Volume units',status='PARTIAL_EVIDENCE_FAIL',evidence='Positive integer NSE quantities; share-volume dictionary; six exact 2x HDFCBANK provider quantity conflicts',scope='No complete 21-slot unit/action qualification; split ex-date boundary can precede raw ISIN change'),
        dict(gate='Session/report completion',status='FAIL',evidence='Date confirms genuine trading; complete historical release/availability scope absent',scope='No invented historical completion/publication timestamp'),
        dict(gate='Matched chronological B2/V1 experiment',status='NOT_RUN',evidence='Mandatory evidence gates fail; 0 fits; 0 predictions',scope='Frozen Ridge and all chronology/eligibility thresholds unchanged'),
    ])
    report = f'''# AX2 official special-session recovery — isolated v2

**Decision: source-content recovery completed; historical B2/V1 experiment remains blocked.**

Eight staged ZIPs pass CRC, exact internal filename/header/trading-date checks and contain all 16 fixed EQ pilot names exactly once. All 128 pilot OHLC records are positive and internally consistent; quantities/trade counts are positive integers and ISIN checksums pass. ZIP/CSV/row SHA-256 values and exact decimal source strings are retained. The original gap manifest and all seven annual source files reconcile exactly.

The separate [27,728-row fact panel](../../../research_data/rama_x_ax2_official_recovery/v2/source_recovery_fact_panel_27728.csv) contains 27,600 unchanged original observations plus 128 recovered rows. It is explicitly inadmissible for analytical use. No original panel, return series, seal or report was replaced. Inspection occurred on 2026-10-28; original download dates and historical publication times are unknown. Expected URLs are listed individually in `archive_manifest.json`, but neither direct HTTPS nor the web tool could retrieve matching archive bytes. **Remote NSE origin and actual original retrieval dates remain unverified.** Today's inspection/copy, filesystem dates and ZIP dates are never used as publication evidence.

Of the previous 18 pilot provider positions, 12 INFY/ICICIBANK rows match exact OHLCV; six HDFCBANK rows conflict in price and volume, despite matching instrument identity. Provider quantity is exactly twice NSE quantity and prices approximately half. Both source versions remain recorded. The 2025 issuer bonus announcement makes a later adjustment plausible, not established. No rescaling was applied.

Across {summary['panels_inspected']} existing daily panels, field-aware comparison produced {summary['ohlcv_comparisons']} OHLCV observations: {json.dumps(summary['classification_counts'],sort_keys=True)}. Existing vendor panels cover {summary['prior_vendor_gap_content_positions']} distinct gap keys, and vendor/provider union covers {summary['prior_any_source_gap_content_positions']}. Thus **110** newly recovered positions is relative to the prior 18 provider positions; **{summary['new_vs_all_existing_payload_positions']}** had no prior payload in the inspected panel/provider union. All **128** newly recover the original annual-source gaps. Adjusted/reference values never substitute for as-traded source values. Exact differences and precision-only differences are separately retained in `panel_field_reconciliation.csv`.

| Security | Split ex-date | Record/observed identity date | Old → new ISIN | Shares per old |
|---|---|---|---|---:|
| BRITANNIA | 2018-11-29 | 2018-11-30 | INE216A01022 → INE216A01030 | 2 |
| HDFCBANK | 2019-09-19 | 2019-09-20 | INE040A01026 → INE040A01034 | 2 |
| EICHERMOT | 2020-08-24 | 2020-08-25 | INE066A01013 → INE066A01021 | 10 |
| TATASTEEL | 2022-07-28 | 2022-07-29 | INE081A01012 → INE081A01020 | 10 |

NSE Clearing confirms BRITANNIA's split and old code; the new code is observed in source rows, not named in that notice. [BRITANNIA notice](https://nsearchives.nseindia.com/content/circulars/CMPT39438.pdf). HDFCBANK's split is supported by [NSE Clearing](https://nsearchives.nseindia.com/content/circulars/CMPT42091.pdf), with both codes in the [dated MSE listing notice](https://www.msei.in/SX-Content/Circulars/2019/September/Circular-8106.pdf). EICHERMOT is supported by [NSE Clearing](https://archives.nseindia.com/content/circulars/CMPT45406.pdf) and a [dated MSE identity notice](https://www.msei.in/SX-Content/Circulars/2020/August/Circular-9380.pdf). [NSE's TATASTEEL listing notice](https://archives.nseindia.com/content/circulars/CML53019.pdf) names the new code and applies it to trades from ex-date. Source rows report the old ISIN on ex-date and the new ISIN on record date: ISIN equality alone is unsafe for units. JSWSTEEL's fifth observed transition is also retained. Unit segments break on both documented ex-dates and reported identity changes; no cross-unit returns or volume features are constructed.

The action table contains 150 positive facts, including 63 action-ISIN disagreements with dated quote identities. Those facts are retained; stale action identifiers are not promoted into security masters. Complete action coverage and verified absence remain unknown.

The unchanged frozen qualification functions were executed for every row: **0/27,728 qualified historical observations; 0/16 qualified pilot securities**. `frozen_gate_reassessment.csv` distinguishes content, transport provenance, publication/version, correction completeness, identity, share-unit continuity and completion. The general [NSE data dictionary](https://archives.nseindia.com/content/press/Data_details_CM.pdf) supports scalar share quantity and rupee turnover, not full historical panel compatibility.

**Smallest exact blocker:** no contemporaneous source version or independently supported conservative availability upper bound for an adequately long fixed16 chronological training/evaluation interval. Complete dated action/identity/unit and report-completion support must accompany that interval. The eight source-content recoveries do not supply this evidence. Full 2017–2023 repurchase or an original-download timestamp for every bar is not required. Existing 190-close warmup, 126 training dates, ≥15 matched labels/date, 21 compatible volume slots, 20 consecutive outcome intervals and frozen 2021–2023 folds remain unchanged.

**Scientific decision:** do not train. B2 fits 0; V1 fits 0; OOS predictions 0; incremental IC/uncertainty/net results unavailable. No AX2 alpha claim. Frozen Ridge unchanged; genuine ledger unchanged; recorder OFF; protocol unapproved; genuine signals/outcomes 0; no trading.

Artifacts are isolated in `/home/hxax/Downloads/rama-free-probe`; the original BTP project is read-only. `preservation_receipt.json` records final hashes and ledger/control verification; `completion_receipt.json` binds the finished artifacts. Verification details are in `validation_receipt.json`.
'''
    with (OUT/'RECOVERY_QUALIFICATION_REPORT.md').open('x') as f: f.write(report)
    print(json.dumps(summary,indent=2))


if __name__ == '__main__': main()
