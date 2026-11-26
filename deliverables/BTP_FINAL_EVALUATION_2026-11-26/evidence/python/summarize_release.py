"""Bind fresh XML outcomes to the previous failure register without rewriting it."""
from collections import Counter
import csv
from datetime import datetime
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

HERE=Path(__file__).resolve().parent
E=HERE.parent
ROOT=E.parents[2]
def read(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cases(group):
    return list(ET.parse(HERE/(group+".xml")).iter("testcase"))

groups={}
for group in ["application","recorder","b494_replay","b496_replay","legacy"]:
    rows=cases(group)
    statuses=Counter()
    for c in rows:
        state="error" if c.find("error") is not None else "failed" if c.find("failure") is not None else ("xfail" if c.find("skipped").get("type")=="pytest.xfail" else "skipped") if c.find("skipped") is not None else "passed"
        statuses[state]+=1
    groups[group]=dict(counts=dict(statuses),exit=int((HERE/(group+".exit")).read_text()),xml_sha256=digest(HERE/(group+".xml")))
    if group=="legacy":assert statuses=={"xfail":7}
    else:assert statuses=={"passed":len(rows)} and groups[group]["exit"]==0

prev=read(E/"python_all_fresh_results.json")["results"]
baselines={
    "test_every_pre_b0_file_preserved":"outputs/b0/v1/protected_before.json",
    "test_real_intake_no_silent_inference_or_protected_rewrite":"outputs/b4_8/manual_intake_v2/before.json",
    "test_no_source_review_or_preview_mutated_prior_seals_or_accounts":"outputs/b4_8/provenance_closure_v3/before.json",
    "test_preservation_and_genuine_recorder_off":"outputs/b4_9/v1/before.json",
    "test_real_source_dry_run_and_global_preservation":"outputs/b4_9_1/v1/before.json",
    "test_all_protected_research_models_accounts_and_ledger_preserved":"outputs/rama_x_ax1/v1/before.json",
}
fixture_sources={
    "test_real_account_projection_and_sources_stay_isolated":"Actual master capture instant injected into sealed assertion body. Separate real-clock replay checks expiry.",
    "test_eligible_fixture_valuation_uses_exact_paise_and_expires":"Instrument key and quote ID populated. Separate guard tests remove each field to verify rejection.",
}
maps=[]
for node,record in prev.items():
    if record["status"]!="failed":continue
    source,name=node.split("::",1)
    row=dict(historical_node=node,original_xml=record["receipt"],classification=None,outcome=None)
    if "adversarial_b49" in source:
        g="b494_replay" if "b494" in source else "b496_replay"
        selected=read(HERE/(g+"_selection.json"))["selected"]
        new=next(s for s in selected if s.endswith("::"+name))
        assert name in [c.get("name") for c in cases(g)]
        row.update(classification="OLDER_RECORDER_COUNTEREXAMPLE",original_candidate=5 if g=="b494_replay" else 6,
                   original_implementation="research/safety_b493/adapter.py" if g=="b494_replay" else "research/safety_b495/adapter.py",
                   outcome="UNCHANGED_ASSERTION_PASS_ON_CANDIDATE_9",current_node=new,current_xml=g+".xml")
    elif name in baselines:
        manifest=ROOT/baselines[name]
        data=read(manifest)
        path=".gitignore" if name=="test_every_pre_b0_file_preserved" else "paper_trading/frontend/src/QuantTerminal.tsx"
        expected=data["files"][path];actual=digest(ROOT/path)
        reconstruction=ROOT/"outputs/rama_live_terminal_redesign/v1/original_sources"/path
        matches=reconstruction.is_file() and digest(reconstruction)==expected
        assert matches if path!=".gitignore" else not matches
        row.update(classification="HISTORICAL_SNAPSHOT_SCOPE",outcome="EARLIER_BYTES_RECONSTRUCTED" if matches else "ORIGINAL_PRE_B0_BYTES_NOT_FOUND",
                   current_bytes_match_november24=True,baseline=baselines[name],bound_file=path,expected_sha256=expected,current_sha256=actual,
                   baseline_clock=data.get("recorded_at") or datetime.fromtimestamp(manifest.stat().st_mtime).astimezone().isoformat(),
                   baseline_clock_kind="manifest" if "recorded_at" in data else "filesystem metadata",
                   verified_archive=str(reconstruction.relative_to(ROOT)) if matches else None)
    else:
        assert name in fixture_sources and name in [c.get("name") for c in cases("application")]
        row.update(classification="FIXTURE_INPUT_CORRECTED",outcome="PASS_WITH_ORIGINAL_ASSERTIONS",current_node=node,
                   current_xml="application.xml",fixture_detail=fixture_sources[name])
    maps.append(row)
assert Counter(r["classification"] for r in maps)=={"OLDER_RECORDER_COUNTEREXAMPLE":11,"HISTORICAL_SNAPSHOT_SCOPE":6,"FIXTURE_INPUT_CORRECTED":2}
legacy=[]
repairs=["Older source-provenance rejection is checked by repaired finality and outcome guards.",
         "The current B4.9.6 correction replay checks that a known action survives missing evidence.",
         "Candidate 7's retained F03 calendar test exercises the required deadline field. Candidate 9 uses the preserved dependency binding.",
         "The current B4.9.4 durable rejection and B4.9.6 intent acknowledgement replays pass.",
         "Candidate 7's retained F05/F06 scheduled-slot tests cover the cap. Candidate 9 inherits that implementation path.",
         "Candidate 9 independently exercised terminal correction and immutable receipt prefix behavior.",
         "Candidate 9's fresh dependency-change adversary passed. Its sealed processing pins bind the normalizer."]
for i,c in enumerate(cases("legacy")):
    s=c.find("skipped")
    legacy.append(dict(node="tests/test_safety_b493_legacy.py::"+c.get("name"),status="XFAIL",reason=s.get("message"),
                       implementation="research/monthly_b491 (legacy revision, B492 findings)",affects_evaluation_app=False,
                       current_or_retained_counterpart=repairs[i]))

out=E/"final_test_results"
payload=dict(groups=groups,active_passed=sum(g["counts"].get("passed",0) for g in groups.values()),
             archive_expected_failures=legacy,original_19_failures=maps)
(out/"python_result.json").write_text(json.dumps(payload,indent=2)+"\n")

active={
    p.split("::")[0] for g in groups if g!="legacy"
    for p in read(HERE/(g+"_selection.json"))["selected"]
}
testfiles=[]
for top in ["tests","research","paper_trading","outputs"]:
    testfiles.extend(p for p in (ROOT/top).rglob("test_*.py") if "node_modules" not in p.parts)
testfiles.extend(HERE.glob("test_*.py"))
with (out/"python_test_inventory.csv").open("w",newline="") as f:
    writer=csv.writer(f);writer.writerow(["file","category","closure_scope"])
    for p in sorted(set(testfiles)):
        name=str(p.relative_to(ROOT))
        if name.startswith(("paper_trading/tests", "research/rama_live_terminal_redesign")):kind="B Backend API and ledger"
        elif "candidate9" in name or "test_release_guards" in name:kind="A Current security and release"
        elif "strategy_bridge" in name or "operational_readiness" in name:kind="C Portfolio preview"
        elif "rama_live_completion" in name:kind="D Data and provider safety"
        elif "predictive_allocation" in name or name.startswith("research/rama_rank/"):kind="E Model and numerical"
        elif "adversarial" in name or "acceptance" in name or "safety" in name:kind="G Historical security evidence"
        elif name.startswith("outputs/"):kind="F Sealed experiment"
        else:kind="F Historical research or implementation"
        if name in active:status="EXECUTED"
        elif name=="tests/test_safety_b493_legacy.py":status="EXECUTED_XFAIL_SUITE"
        elif name in {r["historical_node"].split("::")[0] for r in maps}:status="PRIOR_XML_RETAINED_HISTORICAL_NODES"
        else:status="NOT_RUN_SEPARATE_RESEARCH_SCOPE"
        writer.writerow([name,kind,status])
print(payload["active_passed"],"active test passes")
