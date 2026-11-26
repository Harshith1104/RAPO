"""Exclusive manual-intake reports from measured receipts; no network or model fit."""
import json
import re
from pathlib import Path

from paper_trading.b3_config import ROOT
from research.dividend_b47.checkpoint import SEALS, compare, metadata
from research.nse_data_recovery.controls import digest, json_new, write_new
from research.prospective_b45.ledger import Ledger, clock, sha
from research.prospective_b45.operator import DB
from .manual import BASE, OUT, PDF_URLS, read
from .report import table


def main():
    before = read(OUT / 'before.json')
    inventory = read(OUT / 'file_inventory_reviewed.json')
    docs = read(OUT / 'document_review.json')
    funnel = read(OUT / 'before_after_qualification_funnel.json')
    cohort = read(OUT / 'scope.json')['fixed_cohort']
    rows = read(OUT / 'sixteen_stock_eligibility_matrix.json')
    source_checks = read(OUT / 'source_verification_requests.json')
    assert all(r['full_inference_eligibility'] is False for r in rows)
    assert funnel['authenticated_pdf_files'] == 4 and funnel['new_manual_files'] == 15
    relevant = [r for r in inventory if r['relevant_manual_evidence']]
    dates_by_pdf = {
        'SE Disclosure of Record Date BB.pdf': ['2026-06-18', '2026-06-24'],
        'SE with LoF.pdf': ['2026-06-29', '2026-07-01', '2026-07-07', '2026-07-14'],
        'Newspaper Publication  Completion of dispatch of Letter of Offer.pdf': ['2026-06-29', '2026-06-30'],
        'Newspaper Advertisement - Post Buyback.pdf': ['2026-07-14', '2026-07-15', '2026-07-16'],
    }
    titles = {
        'SE Disclosure of Record Date BB.pdf': 'Record Date for the buyback of equity shares of Bajaj Auto Limited',
        'SE with LoF.pdf': 'Letter of Offer in relation to the buyback of fully paid-up equity shares of Bajaj Auto Limited',
        'Newspaper Publication  Completion of dispatch of Letter of Offer.pdf': 'Newspaper Advertisement: completion of dispatch of Letter of Offer',
        'Newspaper Advertisement - Post Buyback.pdf': 'Post Buyback Public Advertisement',
    }
    for r in inventory:
        n = r['filename']
        if n in PDF_URLS:
            r.update(content_title=titles[n], organization='Bajaj Auto Limited', relevant_dates=dates_by_pdf[n])
        elif n.endswith('.gz') and n in docs:
            r['covered_securities'] = sorted({v['TckrSymb'] for v in docs[n]['rows']})
        elif n in {'EQUITY_L.csv', 'namechange.csv', 'symbolchange.csv'}:
            r['date_scope'] = 'Snapshot/update date not established by contents alone; effective-change dates retained in document_review.json'
    json_new(OUT / 'file_inventory_final.json', inventory)

    # These four facts are independently source-bound now. Ex-date is separately
    # supported by the sealed official NSE extraction, never the record letter.
    buyback = dict(
        schema_version='B48_MANUAL_BUYBACK_RECONCILIATION_V2', symbol='BAJAJ-AUTO',
        issuer='Bajaj Auto Limited', isin='INE917I01010',
        announcement_board_date='2026-05-06', shareholder_approval_date='2026-06-18',
        public_announcement_document_date='2026-06-19', public_announcement_publication='2026-06-22',
        standalone_public_announcement_file_present=False,
        announcement_dates_source='Cross-references in authenticated supplied Letter of Offer; not a separately downloaded public announcement',
        record_date='2026-06-24', ex_date='2026-06-24',
        ex_date_source='Sealed B4.8 official NSE action-table extraction; additionally same date in unbound local CSV. NOT inferred from record-date PDF.',
        maximum_shares=4694000, offer_price_inr=12000, face_value_inr=10,
        maximum_consideration_inr_excluding_transaction_costs=56328000000,
        method='PROPORTIONATE_TENDER_OFFER', opens='2026-07-01', closes='2026-07-07',
        settlement_reported='2026-07-14', actual_shares_bought_back_reported=4694000,
        valid_bid_count_reported=423045, valid_shares_tendered_reported=22136834,
        newspaper_advertisement_date='2026-07-15', newspaper_publication_date='2026-07-16',
        completion_scope='Post-advertisement reports buyback acceptance/settlement; extinguishment dates July21/23 are scheduled in that document, NOT independently established completed extinguishment',
        entitlement_ratios=dict(reserved_small_shareholders='17 for every 61 on record date',
                                other_eligible_shareholders='17 for every 525 on record date'),
        participation_scope='Holder-specific entitlement/acceptance subject to tender terms; no personal participation, guaranteed acceptance or proceeds inferred',
        isin_page='Supplied LoF section6.3; actual source document contains INE917I01010',
        source_files=[dict(filename=n, sha256=digest(ROOT/n), official_url=u,
                          independent_current_byte_match=True) for n,u in PDF_URLS.items()],
        visual_review='Post Buyback PDF page5 rendered and inspected because newspaper custom-font extraction is unreliable; page image retained',
        event_mask_sessions=['2026-06-24', '2026-06-25'], original_mask_semantics_preserved=True,
        original_B48_provider_omission_retained=True, model_training_changed=False,
        own_shareholder_participation_assumed=False, buyback_cash_added=False, price_rescaled=False, pnl=None)
    json_new(OUT / 'bajaj_buyback_reconciliation.json', buyback)
    image_path = Path('/tmp/b48-intake-pdf.qqMwUS/post-5.png')
    if image_path.is_file():
        write_new(OUT / 'document_pages/post_buyback_page5.png', image_path.read_bytes())

    needed_names = [
        'BhavCopy_NSE_CM_0_0_0_20260116_F_0000.csv.zip',
        'BhavCopy_NSE_CM_0_0_0_20261019_F_0000.csv (1).zip',
        'BhavCopy_NSE_CM_0_0_0_20261023_F_0000.csv.zip',
        'NSE_CM_security_16012026.csv.gz', 'NSE_CM_security_19102026.csv.gz', 'NSE_CM_security_23102026.csv.gz',
        'EQUITY_L.csv', 'namechange.csv', 'symbolchange.csv',
        'CF-CA-equities-16-01-2026-to-23-10-2026.csv']
    missing = [dict(
        priority='REQUIRED NOW', document_name='Source-binding and export-scope receipt bundle for already-present NSE files',
        exact_existing_files=[dict(filename=n, sha256=digest(ROOT/n)) for n in needed_names],
        relevant_stocks=cohort, date_range=['2026-01-16','2026-10-23'],
        why='Bind supplied bytes to official download records and establish that the1856-row actions export used equities, full custom interval and no restrictive company/purpose filter.',
        equivalent_official_payload_already_present=True, equivalent_receipt_present=False,
        do_not_redownload_payloads=True,
        official_source_pages=['https://www.nseindia.com/all-reports#cr_equity_archives',
                               'https://www.nseindia.com/static/market-data/securities-available-for-trading',
                               'https://www.nseindia.com/companies-listing/corporate-filings-actions'],
        verified_direct_download_url=None,
        how='Save redacted browser download-details evidence showing the actual official HTTPS source and local filename, plus unmodified-file attestation/hash; save the action-export filter/range context. If original download times are unavailable, leave them unknown. An independently fetched official exact-byte match is an alternative source binding; original publication times are not demanded for a new prospective preview.',
        privacy='No credentials, cookies, access tokens, or unredacted HAR files.',
        browser_export_required='Receipt/filter context only; not another market-data export',
        genuinely_obtainable='User already obtained the payloads. Browser source/filter evidence may remain available; not asserted until supplied. Direct NSE byte recheck timed out and was stopped.'), dict(
        priority='CONDITIONAL', document_name='Scoped Upstox historical-candle raw/adjusted semantics confirmation, if basis remains unresolved after receipt review',
        relevant_stocks=cohort, date_range=['2026-01-16','2026-10-23'],
        why='Current three-date raw-unit matches are encouraging but do not alone certify the full interval. Resolve source treatment of cash dividends, splits/bonuses, rights/demergers and any share-unit restatements without guessed adjustment factors.',
        equivalent_official_payload_already_present=False,
        existing_evidence='48 exact cohort OHLC/ISIN anchor records and17 coherent local action records; old training basis audited separately',
        official_source_pages=['https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/'],
        verified_direct_download_url=None, manual_browser_export_required=False,
        genuinely_obtainable='No public raw-adjustment guarantee or specific downloadable document verified. A scoped provider clarification may be necessary; no fictional PDF filename is proposed.',
        condition='First authenticate the already-present NSE evidence and re-review its combined scoped support under the unchanged basis gate. Obtain this additional clarification only if that review still cannot support the interval. No new190-session panel or automatic certification from3 anchors.')]
    json_new(OUT / 'exact_missing_evidence_checklist.json', missing)
    json_new(OUT / 'manual_policy_review.json', dict(
        schema_version='B48_MANUAL_REVIEW_V2', recorded_at=clock().isoformat(),
        status='REVIEWED_EVIDENCE_PROJECTION_BLOCKED', source_byte_verified_pdfs=4,
        official_source_pages_verified=['https://www.bajajauto.com/investors/share-buyback-2026',
                                       'https://www.nseindia.com/all-reports',
                                       'https://www.nseindia.com/companies-listing/corporate-filings-actions',
                                       'https://www.nseindia.com/static/market-data/securities-available-for-trading'],
        inference_processing_version='B48_EVENT_SCREENED_PROSPECTIVE_V1',
        inference_protocol_status='PREPARED_NOT_APPROVED_INPUT_GATES_FAILED',
        old_protocol_not_silently_amended=True, independent_certification_not_upgraded=True,
        publication_rule='All consumed bytes must be obtained/validated before new inference; do not require original historical publication timestamps or backdate predictions',
        export_bounds_not_coverage_proof=True, no_lifetime_certificate_required=True,
        original_download_timestamps_not_invented=True, no_credentials_read=True,
        no_provider_calls=True, no_recorder_activation=True, no_account_writes=True,
        no_virtual_strategy_or_broker_orders=True))

    spec = read(ROOT/'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json')['payload']
    model_file = ROOT/'outputs/b4_3/v2/models/ridge_2023.json'
    model_matches = all(digest(Path(p)) == h for p,h in spec['code_hashes'].items())
    assert model_matches and digest(model_file) == spec['original_artifact_sha256'] and sha(spec['artifact']) == spec['artifact_hash']
    assert all(digest(ROOT/p) == h for p,h in read(BASE/'protocol_draft.json')['code_hashes'].items())
    json_new(OUT/'frozen_model_check.json', dict(
        model_file_sha256=digest(model_file), artifact_hash=sha(spec['artifact']),
        all_original_frozen_code_matches=True, B48_processing_code_matches=True,
        coefficients_preprocessing_feature_order_unchanged=True,
        minimum_stocks=15, no_fit=True, no_retune=True, no_real_inference=True,
        intake_source_hashes={str(p.relative_to(ROOT)):digest(p) for p in [Path(__file__),Path(__file__).with_name('manual.py'),ROOT/'tests/test_manual_evidence_b48.py']}))
    ledger_events = Ledger.readonly(DB).events()
    assert ledger_events[-1]['record_hash'] == '4541d37982d2e8771160c277fb43f3300015a61abc8b7d57d3533b226090774b'
    assert [e for e in ledger_events if e['kind']=='MODE'][-1]['payload']['mode'] == 'OFF'
    assert not any(e['kind'] in {'PREDICTION','SCORE'} for e in ledger_events)
    preserve = dict(checkpoint=compare(before['files']), original_downloaded_and_root_candidates=compare(before['root_candidates']),
                    runtime=compare(before['runtime']), B48_v1_seal=compare(read(BASE/'completion_receipt.json')['sha256']),
                    older_seals={name:compare(read(ROOT/path)[key]) for name,path,key in SEALS},
                    env_metadata_unchanged=metadata()==before['env_metadata'], secrets_not_read_or_printed=True,
                    genuine_ledger_head=ledger_events[-1]['record_hash'],
                    pre_b0=compare(read(ROOT/'outputs/b0/v1/protected_before.json')['files']))
    assert all(not preserve[k]['mismatches'] for k in ['checkpoint','original_downloaded_and_root_candidates','runtime','B48_v1_seal'])
    assert preserve['env_metadata_unchanged'] and preserve['pre_b0']['mismatches'] == ['.gitignore']
    json_new(OUT/'preservation_receipt.json', preserve)
    py=(OUT/'python_full.log').read_text(); m=re.findall(r'(\d+) failed, (\d+) passed.*?in ([\d.]+)s',py)[-1]
    assert m[:2]==('1','872') and re.findall(r'^FAILED (\S+)',py,re.M)==['paper_trading/tests/test_b0.py::test_every_pre_b0_file_preserved']
    assert '30 passed' in (OUT/'python_targeted.log').read_text()
    assert 'pass 87' in (OUT/'frontend_tests.log').read_text()
    assert 'built in' in (OUT/'build.log').read_text() and 'tsc --noEmit' in (OUT/'build.log').read_text()
    assert len(re.findall(r'^\s*\d+/5 Test.*?Passed',(OUT/'cpp.log').read_text(),re.M))==5
    qa=dict(python=dict(passed=872,failed=1,seconds=float(m[2]),new_cases=30,
                        known_failure='pre-B0 .gitignore hash exception; secret ignore retained; no test weakened'),
            frontend=dict(passed=87,failed=0,typescript='PASSED',build='PASSED_WITH_EXISTING_DEPENDENCY_WARNINGS'),
            cpp=dict(release_passed=5,failed=0),
            firefox=dict(rerun=False,reason='No backend API, UI or serving code changed. Original B4.8 Firefox receipts preserved; no new browser verification claimed.'),
            scope='New offline parsers and separate evidence projection only; no original matching, gates, models, APIs or UI changed',
            prior_intake_attempts=dict(source_verification='First launch preceded inventory availability and failed before any request; later bounded run completed; both logs retained',
                                       inventory='Initial checkpoint-path detection included old October19ZIP as new. Final inventory corrects to15 using old provenance record; originals unchanged.'))
    json_new(OUT/'regression_receipt.json',qa)

    def save(name, body):
        write_new(OUT/name,(body.strip()+'\n').encode())

    inventory_table=[[r['filename'],r['classification'],r['size_bytes'],r['integrity'] if 'integrity' in r else 'opens',
                      'verified current issuer bytes' if r['independent_source_origin'] else 'user-attributed; unbound',r['new_manual_download']] for r in relevant]
    save('B4_8_MANUAL_FILE_INVENTORY.md',f'''# B4.8 manual intake — file inventory (v2)

**32 top-level candidate files;15 newly supplied relevant evidence files;16 relevant originals including the pre-existing October19ZIP.** The remaining16 candidates are old research/catalogue/registry/code-archive files, not new manual sources. No recursive private/account/token search, no renaming or moving originals, no evidence folder requested.

{table(['Original filename','Content category','Bytes','Read/integrity','Source status','Newly supplied'],inventory_table)}

Four relevant ZIPs open and pass CRC/schema/date checks, representing3 unique sessions (the old/new October19copies share the same hash). Four PDFs open and match independently retrieved official issuer bytes. Five CSVs and3 GZ files parse; GZ CRC checks pass.0 damaged/unreadable relevant files. Twelve relevant files have unverified source origin (11 new); original manual download timestamps/receipts remain unknown for all16. These statements are different: the4 PDF origins are independently authenticated **now**, without inventing their original download times.

[Final inventory](file_inventory_final.json) records absolute paths, size/type/SHA256, content titles, issuer/date/symbol scope, filesystem timestamps and separate provenance fields. [SHA manifest](file_sha256_manifest.json) binds all32 root candidates. [Compact content review](document_review.json) retains headers, global record counts and relevant securities; raw public-source originals are preserved at root. The dated security files use filename-asof labels; encoded raw fields are not misread as Unix1970 dates to invent a contradiction.

The initial path-only inventory incorrectly tagged the old October19ZIP as new because it was not keyed by that path in the old checkpoint. It is explicitly corrected in the final reviewed inventory, using Stage2.5B/B4.8 provenance. No existing source or archive was rewritten. Source checks used4 normal issuer GETs and2 timed-out NSE GETs; remaining NSE attempts stopped, not retried.''')

    event_rows=[[e['symbol'],e['ex_date'],e['event_type'],e['amount']] for e in read(OUT/'corporate_action_reconciliation.json')['events'] if e['symbol'] in cohort]
    save('B4_8_MANUAL_EVIDENCE_RECONCILIATION.md',f'''# B4.8 manual intake — evidence reconciliation (v2)

## Bhavcopies and price evidence

All3 requested sessions are PRESENT. ZIP members/dates: January16,October19,October23,2026; actual UDiFF headers,CM/NSE/STK/F1/EQ records and ISINs checked with the existing Stage2.5B parser plus all40 target validations. January16 has3,276 rows,October19has3,668,October23has3,730. Four ZIPs are intact; the newOctober19ZIP is byte-identical to the old hash `f0a2e9bf7cb185bb112704355772d2954d662abee3d7295414aabc26d6ecfbde`.

For unique sessions:40/40 January16,40/40 October19,36/36 available October23 provider OHLC values match exactly;116 matched observations,0 price/ISIN conflicts. Four immutable-universe exclusions lack a stored October23 provider bar; absence is not a price discrepancy. All16 priority stocks have3 exact OHLC/ISIN anchors (48 observations). [Full receipt](bhavcopy_validation_receipt.json). The archive origins are user-attributed, not independently byte-bound: normal NSE checks timed out twice; no source receipt was manufactured. No entire price series or return capability was upgraded.

## Identity and action files

Security master row counts33,799/38,121/38,181 for the three named snapshots. All40 target EQ keys/ISINs agree at all3 content anchors and with bhavcopies/current equity list. Related symbol/name changes for the16 are old1999–2011 events; none of these supplied change rows is inside January16..October23. This is a scoped content finding, not a lifetime identity certificate. Current equity list alone was not used to prove the interval. Source-asof provenance remains unbound for the NSE files.

The broad action export has1,856 rows,1,453 symbols and actual parsed boundsJanuary16..October23; it is not accepted merely because of its filename. Its61 expanded target-stock events contain all60 previously known in-window events, plus **WIPRO BuyBack June5** absent from the prior register. No SUNPHARMA ex-date conflict exists: the prior provider already has February5. No original action mask is removed; union masking is numerical diagnostic only. WIPRO valid returns drop185→183; all40 still exceed126 and current finite-vector count remains33.

All17 known priority-cohort events agree:

{table(['Stock','Ex-date','Event','INR/share where applicable'],event_rows)}

Source/export filter context is missing. Observed min/max dates, many rows and agreement of known events do not independently prove an unfiltered complete export or full coverage of every structural reorganization. CSV record dates are kept distinct from ex-dates; combined TCS entitlements are separate amounts on one mask date. Announcement dates absent from CSV remain null except separately labelled provider reports. No dividend cash, guessed share factor or total return is substituted.

## Bajaj Auto: independently authenticated improvement

All4 supplied PDFs match actual bytes retrieved from links on the [issuer's2026 buyback page](https://www.bajajauto.com/investors/share-buyback-2026). Original file hashes/URLs/GET times are in [source checks](source_verification_requests.json). Their contents establish recordJune24,maximum4,694,000 shares,INR12,000 offer,INR56,328,000,000 maximum excluding transaction costs,proportionate tender route; LoF June29,openingJuly1,closingJuly7,settlement reportedJuly14. LoF section6.3 states ISININE917I01010. Entitlement ratios17/61 reserved and17/525 general are subject to terms, not guaranteed fills or assumed shareholder participation.

The July16 post-buyback document reports4,694,000 shares bought back,423,045 valid bids and22,136,834 valid shares tendered; its English newspaper page5 was visually inspected because custom-font extraction is unreliable. July21/23 extinguishment dates are scheduled there, **not independently verified actual extinguishment**. No proceeds or P&L calculated. A standalone public-announcement PDF and later extinguishment PDF are not required downloads for this feature mask: equivalent relevant offer terms are already in the supplied documents.

The record-date letter alone does not establish an ex-date. The June24 ex-date remains supported by the sealed B4.8 official NSE action extraction and corroborated by both new local CSVs; original June24/25 exclusions are retained. [Buyback reconciliation](bajaj_buyback_reconciliation.json) separates every source and date. Bajaj Auto is not forced into inference; at most a new authenticated midwindow identity point is established.''')

    matrix_rows=[[r['symbol'],r['identity_content_coherent'],r['three_price_anchors_content_match'],r['known_action_content_matches'],r['valid_masked_returns'],r['frozen_features_valid'],r['full_inference_eligibility']] for r in rows]
    save('B4_8_NEW_QUALIFICATION_RESULTS.md',f'''# B4.8 manual intake — qualification results (v2)

**0→0 fully qualified; inference ABSTAIN, null scores.** A successful document intake is not an inference success. The fixed16 readiness cohort was retained without returns, IC, model score or profitability selection; all40 remain in the [full matrix](forty_stock_eligibility_matrix.json).

{table(['Stock','3 identity contents coherent','3 price anchors match','Known action content','Valid /189','Finite numerical vector','Fully eligible'],matrix_rows)}

Independent stages:40 raw/calendar/masked histories;40 three-master content matches;36 currentOctober23 bars;33 finite diagnostic frozen vectors. The16 all have finite vectors and3 matched local price anchors. Full-window independently source-bound identity0,accepted adjustment-basis intervals0,source/query-supported complete action coverage0. Current cutoff is **observed** for36 but not fully source/semantic-qualified. Null earliest valid inference timestamp is retained.

The existing B4.8 typed identity/basis gate and exact `screen_symbol`/`inputs` functions were reused, not rebuilt or loosened. The new projection reports content coherence separately from certification. Three sampled closes and a current master are not converted to an entire-series capability. Scoped identity need not require lifetime absence proof. Fresh old lookback observations may legitimately precede a future preview without an original publication clock; no retrospective prediction is backdated.

The frozen36 excludes BAJFINANCE,DRREDDY,KOTAKBANK,NESTLEIND; HCLTECH,TCS,TECHM still fail recent exact numerical masks. Changed WIPRO June5/next-session diagnostic masks do not alter the fixed16 or current33-vector count. No model coefficients,features,regularization or preprocessing were changed. The B48 processing version remains prepared,not formally approved. No real model preview or repeated real scores exist to certify; recorder remainsOFF,predictions0,outcomes0.

Exact per-stage flags and all blockers: [sixteen-stock matrix](sixteen_stock_eligibility_matrix.json),[before/after funnel](before_after_qualification_funnel.json),[abstention receipt](inference_receipt.json). No UI/API projection was replaced or served; the old B4.8 display/seal remains truthful and unchanged.''')

    missing_rows=[[i+1,e['document_name'],e['priority'],e['genuinely_obtainable']] for i,e in enumerate(missing)]
    save('B4_8_EXACT_REMAINING_DOWNLOADS.md',f'''# B4.8 manual intake — exact remaining evidence (v2)

**Do not download the three bhavcopies,three security masters,five CSVs or four Bajaj PDFs again. They are present and readable.** No new market-data payload is REQUIRED NOW. The remaining immediate item is source/export context for existing bytes, not another folder or differently named PDF.

{table(['Item','Missing evidence','Priority','Availability actually established'],missing_rows)}

## 1. Required now: source-binding and action-export-scope receipts

For the10 exact existing files and hashes listed in [the machine checklist](exact_missing_evidence_checklist.json), retain redacted official download/source details or an independent official exact-byte match, and the action-export filters:Equities,January16–October23,2026,all companies/purposes relevant to the scope. Useful source pages are [NSE All Reports](https://www.nseindia.com/all-reports#cr_equity_archives),[security/name/symbol lists](https://www.nseindia.com/static/market-data/securities-available-for-trading),[corporate actions](https://www.nseindia.com/companies-listing/corporate-filings-actions). Their existence and export controls were inspected; byte accessibility for these exact NSE payloads was NOT established by this run. Direct archive URLs are therefore not invented or labelled verified downloads.

Original download timestamps may remain unknown: filesystem creation/mtime and PDF generation dates are not replacements. A later independent official byte match is acceptable source evidence and does not require recovering an old publication clock. Do not send credentials,cookies,tokens or unredacted network logs. Browser source/filter evidence may be available, but no claim is made that a missing receipt definitely exists.

The extra Bajaj-specific CSV is useful corroboration but duplicates relevant rows in the broad export; no separate replacement download is required. The October19old/newZIPs share a hash: one supported source binding may cover those identical bytes. All4 PDFs already have independent origin verification; no further Bajaj offer PDF is necessary for the current mask.

## 2. Conditional only: scoped raw/adjusted source semantics

First authenticate and review the existing three price anchors with the scoped identity/actions evidence. If that combined review still cannot support the consumed January16..October23raw-price-return basis, obtain an official Upstox clarification/export documenting the applicable adjustment convention for the fixed16. [The inspected V3 candle documentation](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/) defines OHLC fields but did not establish a scoped universal raw/dividend-adjustment guarantee. No specific public PDF or direct download URL was verified; do not search for a fictional filename.

This conditional clarification is not a demand for all190 official daily archives,lifetime company-history certification,or paid/order-book data. Further action-adjacent observations would be conditional on a concrete unresolved transition, not an automatic large-panel download. Keep the unchanged basis gate until an explicitly reviewed interval conclusion is supported.''')

    save('B4_8_MANUAL_EVIDENCE_FINAL_VERDICT.md',f'''# B4.8 manual intake — final verdict (v2)

**MANUAL INTAKE COMPLETE; REAL INFERENCE ABSTAIN; RECORDER OFF.** All requested current daily archives and dated masters were found at root; source/coverage confidence was not inferred from filenames. Four issuer PDFs are independently byte-authenticated. No original download was moved,renamed,modified or deleted. No new model,provider panel,backtest,optimization,P&L,recording or trade.

## FILE INVENTORY

- Total candidate files discovered:32 (top-level only).
- Newly downloaded evidence files identified:15;16 relevant files including the preserved oldOctober19ZIP.
- Verified ZIP files:4 content/integrity;3 unique sessions;0 independently source-authenticated archives.
- Verified PDFs:4 readable and independently exact-byte-matched to official issuer URLs.
- Verified CSV/GZ files:5 CSV+3 GZ content/integrity;source-origin binding remains unresolved.
- Unreadable or damaged files:0.
- Files with unknown download provenance:12 relevant files have unverified origin (11new);all16 original manual download times/receipts remain unknown. Four PDF origins independently verified now.

## EVIDENCE PROGRESS

- Previous fully qualified stocks:0.
- Newly fully qualified stocks:0.
- Identity evidence resolved:all16 fixed-cohort three-date local contents agree;authenticated Bajaj midwindow ISIN now available;0 complete independently source-bound intervals.
- Corporate-action issues resolved:authenticated Bajaj offer/record/settlement terms;all17 known cohort events agree with supplied CSV;WIPRO buyback newly identified in the wider40-stock content comparison. Full source/filter-bound coverage remains unsupported.
- Price-basis issues resolved:48/48 cohort and116/116 available overall sampled OHLC/ISIN observations match;0 observed sample conflicts;0 accepted full adjustment-basis intervals.
- Remaining hard blockers:NSE source/export-scope binding and reviewed scoped price/identity/action support;original processing approval remains pending. No archive payload is missing.

## NEXT DOWNLOADS

1. **Required now — source/export-context receipts only**, for the already-present10 NSE payloads identified by filename/hash in [the exact checklist](exact_missing_evidence_checklist.json). Do not redownload the payloads.
2. **Conditional — official scoped Upstox adjustment clarification**, only if the authenticated combined interval evidence still cannot establish source-basis compatibility. No verified public download filename/URL exists in this audit; no fabricated recommendation.

## RAMA-RANK STATUS

- Frozen Ridge model unchanged:yes,file and artifact hashes match.
- Minimum stock requirement:15.
- Actual qualified stocks:0.
- Real inference:ABSTAIN,null scores.
- Passive recorder:OFF.
- Genuine predictions:0.
- Genuine outcomes:0.
- Trading:DISABLED for research;no orders or account mutation.

## Executed validation and preservation

**872 Python passed;1 known failure** (`test_every_pre_b0_file_preserved`,pre-B0 `.gitignore` exception preserving secret-ignore protection),in{qa['python']['seconds']}s.30 new parser/intake tests pass.87 frontend tests,TypeScript/production build and5 C++ Release targets pass;existing dependency warnings remain. No UI/API code changed,so Firefox was not rerun or newly claimed;old acceptance receipts remain sealed.

All{preserve['checkpoint']['total']} checkpointed paths,all32 root-candidate originals andall{preserve['runtime']['total']} pre-existing runtime files match. All333 B4.8 v1 seal hashes and older seals match. `.env` metadata unchanged;contents not read. Genuine ledger head remains `{preserve['genuine_ledger_head']}`. [Regression](regression_receipt.json),[preservation](preservation_receipt.json),[model](frozen_model_check.json).

Original and new processing versions were not silently merged. This is a separately reviewed **evidence projection**,not approval of the inference protocol. Its exact content/status changes are in [the40-stock matrix](forty_stock_eligibility_matrix.json) and[source matrix](source_provenance_matrix.json). Initial pre-inventory source-check launch failed before network access and was rerun after preparation;both logs retained. Initial path-based inventory tagging of the oldOctober19file is corrected in[file_inventory_final.json](file_inventory_final.json),without overwriting prior records.

Reproduce parser/regression checks with `.venv/bin/python -m pytest tests/test_manual_evidence_b48.py -q` or the full `pytest -q`;frontend `npm test`/`npm run build -- --config vite.b48.config.ts`;C++ `ctest --test-dir hft_engine/build-release --output-on-failure`. Exclusive evidence writers must use a fresh output version,never overwrite this one. **STOP after manual evidence intake and qualification.**''')

    # Retire only our unsealed full-market *derived* JSON expansion, after the
    # compact classified review and untouched-original hashes exist. Original
    # received files, initial inventories, source receipts and old seals remain.
    oversized = OUT/'document_content_classification.json'
    if oversized.is_file() and oversized.stat().st_size > 100_000_000:
        json_new(OUT/'derived_dump_retirement.json',dict(
            removed_file=str(oversized.relative_to(ROOT)), sha256=digest(oversized),
            bytes=oversized.stat().st_size, reason='Unsealed redundant full-market JSON expansion; compact target review retained',
            replacement='outputs/b4_8/manual_intake_v2/document_review.json', replacement_sha256=digest(OUT/'document_review.json'),
            original_downloads_removed=False, protected_artifacts_removed=False,
            recoverable='Reconstructable from untouched root compressed/CSV originals using the parser'))
        oversized.unlink()
    paths=[p for p in OUT.rglob('*') if p.is_file()]
    paths += [Path(__file__), Path(__file__).with_name('manual.py'),ROOT/'tests/test_manual_evidence_b48.py']
    bound={str(p.relative_to(ROOT)):digest(p) for p in paths}
    receipt=dict(schema_version='B48_MANUAL_COMPLETION_V2',recorded_at=clock().isoformat(),
                 status='INTAKE_COMPLETE_REAL_INFERENCE_BLOCKED',fully_qualified=0,recorder='OFF',
                 genuine_predictions=0,genuine_outcomes=0,original_model_unchanged=True,
                 no_fit=True,no_real_inference=True,no_prediction_commitment=True,no_provider_requests=True,
                 no_account_mutation=True,no_orders=True,source_origin_verified_pdfs=4,
                 qa=qa,preservation=preserve,sha256=bound)
    json_new(OUT/'completion_receipt.json',receipt)
    verified=compare(bound);assert not verified['mismatches']
    print(json.dumps(dict(output=str(OUT.relative_to(ROOT)),seal=verified,qualified=0,inference='ABSTAIN',
                          new_manual_files=15,original_files_unchanged=True,python_passed=872,
                          python_known_failure=1,frontend_passed=87,cpp_passed=5),indent=2))


if __name__=='__main__':
    main()
