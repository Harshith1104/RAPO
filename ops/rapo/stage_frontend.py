from pathlib import Path
import sys

stage = Path(sys.argv[1])
for name in ('index.html', 'src/ui/AppShell.tsx'):
    file = stage / name
    file.write_text(file.read_text().replace('DRISHTIQ', 'RAPO'))
index = stage / 'index.html'
index.write_text(index.read_text().replace('RAPO — NSE Quantitative Research &amp; Virtual Portfolio Platform',
                                          'RAPO — Research &amp; Algorithmic Portfolio Observatory'))
shell = stage / 'src/ui/AppShell.tsx'
shell.write_text(shell.read_text().replace('NSE research &amp; portfolios',
                                           'Research &amp; Algorithmic Portfolio Observatory'))
def replace(file, old, new, count=1):
    body = file.read_text()
    if body.count(old) != count:
        raise ValueError(f'Unexpected match count in {file.name} for {old!r}')
    file.write_text(body.replace(old, new))

terminal = stage / 'src/QuantTerminal.tsx'
terminal.write_text("import {RapoStudy} from './ui/RapoStudy';\n"
                    "import {ClosingPrice, ExchangeClosesProvider, PortfolioCloseReference} from './ui/RapoClose';\n"
                    "import {useSavedPortfolio} from './useSavedPortfolio';\n"
                    + terminal.read_text())
replace(terminal, "return <AppShell route=", "return <ExchangeClosesProvider><AppShell route=")
replace(terminal, "</AppShell>", "</AppShell></ExchangeClosesProvider>")
replace(terminal, "{route==='/portfolio'&&<>",
        "{route==='/portfolio'&&<><RapoStudy openStock={marketProps.choose}/>"
        "<PortfolioCloseReference instruments={instruments} watch={watch}/>")
replace(terminal, " const marketProps=",
        """ const useSaved = mode==='HISTORICAL_RESEARCH';
 const saved = useSavedPortfolio(useSaved && (route==='/' || route==='/portfolio'));
 const viewAccount = useSaved ? saved.account : account;
 const viewFees = useSaved ? saved.fees : totalFees;
 const marketProps=""")
replace(terminal, "<PortfolioSummary account={account} mode={mode} fees={totalFees}/>",
        "<PortfolioSummary account={viewAccount} mode={mode} fees={viewFees} savedSource={useSaved?saved.source:undefined}/>", 2)
replace(terminal, "<HoldingsTable account={account} choose={marketProps.choose}/>",
        "<HoldingsTable account={viewAccount} choose={marketProps.choose} closeDate={useSaved?saved.date:undefined}/>")
# Saved account figures are presentation-only. Keep order review and live marks on their original inputs.
body = terminal.read_text()
start = body.index("{route==='/portfolio'&&<>")
end = body.index("{route==='/orders'&&<>", start)
portfolio = body[start:end].replace("freshPortfolio&&account?.valuation_paise", "viewAccount?.valuation_paise")
for old, new in (
    ("account.cash_paise", "viewAccount.cash_paise"),
    ("account.valuation_paise", "viewAccount.valuation_paise"),
    ("account.positions.map", "viewAccount.positions.map"),
    ("account?.realized_net_fees_paise", "viewAccount?.realized_net_fees_paise"),
    ("account?.unrealized_paise", "viewAccount?.unrealized_paise"),
    ("()=>act(refresh)", "()=>act(useSaved?()=>saved.refresh():refresh)"),
    ("<OrdersTable activity={activity} compact/>", "<OrdersTable activity={useSaved?saved.activity:activity} compact/>"),
):
    portfolio = portfolio.replace(old, new)
terminal.write_text(body[:start] + portfolio + body[end:])
replace(terminal, "<LivePrice quote={quote}/>",
        "quoteView.fresh ? <LivePrice quote={quote}/> : <ClosingPrice symbol={symbol}/>")
replace(terminal, "<PriceChange quote={quote} mode={mode}/>",
        "{quoteView.fresh && <PriceChange quote={quote} mode={mode}/>}")
# Close references are presentation-only. Existing quote and mark code receives its original inputs.
market = stage / 'src/ui/MarketViews.tsx'
market.write_text("import {ClosingPrice, useCloseSnapshot} from './RapoClose';\n" + market.read_text())
replace(market, "function MarketRow(", """function displayPrice(p:MarketsProps, symbol:string, q:StreamQuote|undefined, hasClose:boolean){
 return quoteState(p.mode,q,p.instrumentStatuses?.[symbol],p.connection??'',p.now??Date.now()).fresh
   || (!hasClose && !!q);
}
function MarketRow(""")
replace(market, "export function MarketTable(p:MarketsProps){",
        "export function MarketTable(p:MarketsProps){\n const saved=useCloseSnapshot();")
replace(market, "export function MarketCards(p:MarketsProps){",
        "export function MarketCards(p:MarketsProps){\n const saved=useCloseSnapshot();")
replace(market, "const q=p.quotes[i.symbol];return",
        "const q=p.quotes[i.symbol];const useQuote=displayPrice(p,i.symbol,q,saved?.prices[i.symbol]!=null);return", 2)
replace(market, "<th>Last traded price</th>", "<th>Price</th>")
replace(market, "fees=0}:{account:Account|null;mode:Mode;fees?:number}",
        "fees=0,savedSource}:{account:Account|null;mode:Mode;fees?:number|null;savedSource?:string}")
replace(market, "{mode==='AUTHORIZED_LIVE'?'Upstox-quote paper account':'Synthetic demonstration account'}",
        "{savedSource?'Saved paper account':mode==='AUTHORIZED_LIVE'?'Upstox-quote paper account':mode==='HISTORICAL_RESEARCH'?'Historical research view':'Synthetic demonstration account'}")
replace(market, '<span className="mq-label-note">Not investment performance</span>',
        '<span className="mq-label-note">{savedSource??"Not investment performance"}</span>')
replace(market, "HoldingsTable({account,choose}:{account:Account|null;choose:(s:string)=>void})",
        "HoldingsTable({account,choose,closeDate}:{account:Account|null;choose:(s:string)=>void;closeDate?:string})")
replace(market, "<p>Long-only virtual positions. Stale or absent marks are withheld.</p>",
        "<p>{closeDate??'Long-only virtual positions. Stale or absent marks are withheld.'}</p>")
replace(market, "<th>Qualified mark</th>", "<th>{closeDate?'NSE close':'Qualified mark'}</th>")
replace(market, '{q?money(q.price_paise):<span className="q-muted">Unavailable</span>}',
        "{useQuote?money(q?.price_paise):<ClosingPrice symbol={i.symbol}/>}")
replace(market, "<PriceChange quote={q} mode={p.mode}/>",
        '{useQuote?<PriceChange quote={q} mode={p.mode}/>:<span className="q-muted">—</span>}', 2)
replace(market, "<strong>{q?money(q.price_paise):'Unavailable'}</strong>",
        "{useQuote?<strong>{money(q?.price_paise)}</strong>:<ClosingPrice symbol={i.symbol}/>}")
replace(market, "'Upstox V3':'No qualified quote'",
        "'Upstox V3':saved?.prices[i.symbol]!=null?'NSE daily report':'No qualified quote'")
replace(market, "{q?ist(q.market_timestamp):p.instrumentStatuses?.[i.symbol]?.reason??'No synthetic fallback'}",
        "{useQuote&&q?ist(q.market_timestamp):saved?.prices[i.symbol]!=null?'Official closing price':p.instrumentStatuses?.[i.symbol]?.reason??'No quote received'}")


# Terminal presentation. Preserve the historical app and all existing trading controllers.
replace(terminal, "window.matchMedia('(prefers-color-scheme: dark)').matches)", "true)")
replace(index, 'Research &amp; Algorithmic Portfolio Observatory', 'Regime-Adaptive Portfolio Optimization')
replace(shell, 'Research &amp; Algorithmic Portfolio Observatory', 'Regime-Adaptive Portfolio Optimization')
replace(shell, " {path:'/settings',label:'Settings',icon:'settings'},",
        " {path:'/rapo/portfolios',label:'RAPO Portfolios',icon:'strategy'}, {path:'/settings',label:'Settings',icon:'settings'},")
replace(shell, "qlab midnight-shell ", "qlab midnight-shell rapo-terminal ")
replace(shell, "account:Account|null;connection", "account:Account|null;equityDate?:string;connection")
replace(shell, "p.mode==='SYNTHETIC_STREAM'?'Synthetic stream':'Upstox V3'",
        "p.mode==='SYNTHETIC_STREAM'?'Synthetic stream':p.mode==='HISTORICAL_RESEARCH'?'Exchange archive':'Upstox V3'")
replace(shell, "<small>{strategyPage?'Authorized NAV':'Virtual equity'}</small>",
        "<small title={p.equityDate}>{strategyPage?'Authorized NAV':p.equityDate?'NSE close equity':'Virtual equity'}</small>")
replace(shell, '<span className="q-user" title="Local workstation">Q</span>',
        '<button type="button" className="q-user" aria-label="Workspace settings" onClick={()=>go(\'/settings\')}><Icon name="settings"/></button>')
body = shell.read_text()
logo_start = body.index('<span className="q-logo"')
logo_end = body.index('<span className="mq-brand-text">', logo_start)
shell.write_text(body[:logo_start] + '<span className="q-logo" aria-hidden="true">R</span>' + body[logo_end:])

replace(terminal, "import './midnight.css';", "import './midnight.css';\nimport './rapo-terminal.css';\nimport {RapoOverview} from './ui/RapoOverview';")
replace(terminal, "account={route==='/live-strategies'?strategyAccount:account}",
        "account={route==='/live-strategies'?strategyAccount:viewAccount} equityDate={useSaved?saved.date:undefined}")
replace(terminal, "<RapoStudy openStock={marketProps.choose}/>",
        """<div className="rt-study-link"><a className="rt-link" href="/rapo/portfolios" onClick={event=>{if(event.metaKey||event.ctrlKey||event.shiftKey||event.altKey)return;event.preventDefault();safeNavigate('/rapo/portfolios')}}>RAPO strategy portfolios <Icon name="arrow"/></a></div>""")
body = terminal.read_text()
start = body.index("  {route==='/'&&<>")
end = body.index("  {(route==='/markets'", start)
overview = """  {route==='/'&&<RapoOverview instruments={instruments} watch={watch} account={viewAccount}
    accountSource={useSaved?saved.source:mode==='AUTHORIZED_LIVE'?'Authorized paper account':'Synthetic demo'}
    activity={useSaved?saved.activity:activity} dark={dark} marketState={providerStatus?.market_state??'Unknown session'}
    regime={hmm?.data.current_signal} regimeDate={hmm?.data.models[0]?.records.at(-1)?.information_through}
    navigate={safeNavigate} openStock={marketProps.choose}/>}
  {route==='/rapo/portfolios'&&<RapoStudy openStock={marketProps.choose}/>}
"""
terminal.write_text(body[:start] + overview + body[end:])
# The archived stock chart keeps its original API while the cursor exposes candle details.
chart = stage / 'src/TradingChart.tsx'
replace(chart, "as {value?:number;close?:number}|undefined;setHover(v?",
        "as {value?:number;open?:number;high?:number;low?:number;close?:number}|undefined;"
        "if(v?.open!=null&&v.high!=null&&v.low!=null&&v.close!=null){"
        "const fmt=(n:number)=>n.toLocaleString('en-IN',{maximumFractionDigits:2});"
        "setHover(`${p.time?clockLabel(p.time):''} · O ${fmt(v.open)}  H ${fmt(v.high)}  L ${fmt(v.low)}  C ${fmt(v.close)}`);return;}"
        "setHover(v?")
# In archive mode, the date-bound calendar can explain market status even with no live feed.
shell.write_text("import {calendarStatus, useCloseSnapshot} from './RapoClose';\n" + shell.read_text())
replace(shell, " const strategyPage=p.route==='/live-strategies';",
        " const closeSnapshot=useCloseSnapshot();\n const strategyPage=p.route==='/live-strategies';")
replace(shell, "p.marketState}</span>", "(p.mode==='HISTORICAL_RESEARCH'?calendarStatus(closeSnapshot?.market_phase)??p.marketState:p.marketState)}</span>")

replace(chart, "fontSize:12,attributionLogo", "fontSize:14,attributionLogo")
