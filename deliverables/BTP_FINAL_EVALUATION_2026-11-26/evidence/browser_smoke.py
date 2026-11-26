"""Rehearse the presentation path with real Firefox input and production assets."""
import base64
import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from paper_trading.b2_browser import Browser

E = Path(__file__).resolve().parent
BASE = "http://127.0.0.1:8000"
passed = []
def check(label, fact):
    if not fact:
        raise AssertionError(label)
    passed.append(label)
    print(label, flush=True)
with urlopen(BASE+"/api/demo/health", timeout=5) as response:
    check("offline health response", json.load(response)["mode"] == "OFFLINE_EVALUATION")
for request, expected, label in [
    (Request(BASE+"/",headers={"Host":"external.invalid"}),400,"external host rejected"),
    (Request(BASE+"/api/v2/strategy-readiness/check",data=b"{}",method="POST"),403,"offline provider check blocked")
]:
    try:
        with urlopen(request,timeout=5):
            raise AssertionError(label)
    except HTTPError as e:
        check(label,e.code==expected)
with urlopen(BASE+"/api/v2/strategy-terminal", timeout=15) as response:
    data = json.load(response)
check("hash-bound strategy payload", data["mode"] == "PREVIEW_ONLY" and len(data["strategies"]["S2"]["weights"]) == 15)
check("both saved targets explicitly expired", all("DATED_STRATEGY_SESSION_EXPIRED" in reasons for reasons in data["session_reasons"].values()))
check("authorized cash and holding read from snapshot, NAV withheld",
      data["account"]["cash_paise"] == 61388927 and data["account"]["valuation_paise"] is None
      and {p["symbol"]:p["quantity"] for p in data["account"]["positions"]} == {"APOLLOHOSP":50})
check("no eligible quotes or orders authorized", not any(q["eligible"] for q in data["observations"]) and not data["execution_enabled"])
check("historical probability series", len(data["research"]["hmm"]) == 60 and
      all(abs(r["p0"]+r["p1"]-1) < 1e-7 for r in data["research"]["hmm"]))
def click(b, expr):
    b.click(expr)
def link(b, path):
    click(b, "document.querySelector('.mq-sidebar-links a[href="+json.dumps(path)+"]')")
def tab(b, caption):
    click(b, "[...document.querySelectorAll('.st-tabs button')].find(x=>x.textContent==="+json.dumps(caption)+")")
def shot(b, name, focus=None):
    if focus:
        b.js("document.querySelector("+json.dumps(focus)+").scrollIntoView({block:'start'});true")
    else:
        b.js("window.scrollTo(0,0);true")
    payload = b.cmd("browsingContext.captureScreenshot", dict(context=b.context, origin="viewport"))["data"]
    (E.parent/"figures"/(name+".png")).write_bytes(base64.b64decode(payload))
def wait_text(b, phrase, selector="body"):
    b.wait("document.querySelector("+json.dumps(selector)+")?.innerText.includes("+json.dumps(phrase)+")")
with Browser(E/"browser-events") as b:
    b.viewport(1366,768)
    b.cmd("browsingContext.navigate", dict(context=b.context,url=BASE+"/",wait="complete"))
    wait_text(b,"Your market, in perspective.")
    check("dashboard opens at 1366 × 768 in historical mode", b.js("localStorage.getItem('qlab-mode')==='HISTORICAL_RESEARCH'"))
    shot(b,"dashboard")
    link(b,"/strategy")
    wait_text(b,"Compare. Question. Abstain.")
    b.wait("document.body.innerText.includes('RAMA-Rank')")
    check("Strategy Lab historical panels load", b.js("document.body.innerText.includes('RAMA-Rank')&&document.body.innerText.includes('RAMA-X')"))
    b.wait("!document.body.innerText.includes('Validating stored allocation…')")
    shot(b,"strategy-lab")
    link(b,"/live-strategies")
    wait_text(b,"Strategy portfolio")
    wait_text(b,"APOLLOHOSP")
    check("native portfolio renders archived date and leaves NAV unavailable",
        b.js("document.querySelector('.st-portfolio-summary').innerText.includes('Unavailable')&&document.querySelector('.st-session-note').innerText.includes('new qualified decision')"))
    shot(b,"portfolio-overview")
    for name,label in [("S1","0.8032%"),("S2","0.7083%")]:
        click(b,"document.querySelector('[data-strategy="+name+"]')")
        wait_text(b,label)
        check(name+" target chart renders",b.js("!!document.querySelector('[data-chart=target-allocation] svg')"))
    tab(b,"Strategy allocations")
    wait_text(b,"S2 portfolio constituents")
    check("allocation comparison has 15 constituent bars",b.js("document.querySelectorAll('.st-allocation-bars button').length===15"))
    shot(b,"strategy-allocations",".st-tabs")
    tab(b,"Rebalance preview")
    click(b,b.button("Validate & preview"))
    wait_text(b,"Preview checked")
    wait_text(b,"No qualified trade quantities")
    check("preview safely refuses quantities",b.js("document.querySelector('.st-execution-disabled').disabled"))
    shot(b,"rebalance-preview",".st-tabs")
    tab(b,"HMM research")
    wait_text(b,"Archived two-state probabilities")
    check("HMM archive chart renders",b.js("!!document.querySelector('.st-series svg')"))
    shot(b,"hmm-research",".st-tabs")
    tab(b,"RAMA-X research")
    wait_text(b,"Archived forecast comparison")
    check("RAMA-X archived chart and loss table render",b.js("!!document.querySelector('.st-forecast-bars')&&!!document.querySelector('.st-loss-table')"))
    shot(b,"rama-x-research",".st-tabs")
    for path,label in [("/portfolio","Your virtual portfolio."),("/orders","Every instruction. Accounted for."),("/markets","Discover the research universe.")]:
        link(b,path)
        wait_text(b,label)
        check(path+" navigation",b.js("location.pathname==="+json.dumps(path)))
    b.cmd("browsingContext.navigate", dict(context=b.context,url=BASE+"/stocks/RELIANCE",wait="complete"))
    wait_text(b,"HISTORICAL RESEARCH DATA", ".b31-history-banner")
    b.wait("!document.querySelector('.b31-history-banner').innerText.includes('Loading') && !!document.querySelector('.q-chart-panel canvas')")
    check("stored RELIANCE prices render with the historical source and no current quote timestamp",
          b.js("document.querySelector('.q-chart-panel').innerText.includes('No current trade timestamp')"))
    shot(b,"historical-price",".q-stock-header")
    link(b,"/live-strategies")
    wait_text(b,"Strategy portfolio")
    check("no horizontal overflow on the evaluation viewport", b.js("document.documentElement.scrollWidth<=innerWidth"))
    errors=[e for e in b.events if e.get("method")=="log.entryAdded" and e.get("params",{}).get("level")=="error"]
    check("historical mode never requests account or activity reads",
          not any("mode=HISTORICAL_RESEARCH" in e["params"]["request"].get("url","")
                  and "/api/v2/" in e["params"]["request"]["url"]
                  for e in b.events if e.get("method")=="network.responseCompleted"))
    check("no historical-account error banner",b.js("!document.body.innerText.includes('Historical/unavailable mode cannot trade')"))
    check("zero critical script errors",not any(e["params"].get("type")=="javascript" for e in errors))
    posts=[e["params"]["request"]["url"] for e in b.events if e.get("method")=="network.responseCompleted" and e["params"]["request"]["method"]=="POST"]
    check("only preview POST in browser rehearsal", posts == [BASE+"/api/v2/strategy-readiness/preview"])
(E/"browser-rehearsal.json").write_text(json.dumps(dict(passed=len(passed),failed=0,checks=passed,viewport=[1366,768]),indent=2)+"\n")
