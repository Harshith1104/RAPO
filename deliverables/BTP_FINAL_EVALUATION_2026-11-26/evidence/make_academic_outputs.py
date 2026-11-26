"""Render the authored report and accompanying 15-slide deck."""
import json
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches as PInches, Pt as PPt
from pptx.dml.color import RGBColor as PRGB

D = Path(__file__).resolve().parents[1]
F = D / "figures"
NAVY = "11253C"
INK = "20364C"
TEAL = "007D77"
MUTED = "506477"
LIGHT = "EAF3F4"
FONT = "Liberation Sans"

def diagram():
    image = Image.new("RGB", (1500, 720), "#F3F8FA")
    draw = ImageDraw.Draw(image)
    font_dir = Path("/usr/share/fonts/noto")
    bold = ImageFont.truetype(str(font_dir/"NotoSans-Bold.ttf"), 31)
    small = ImageFont.truetype(str(font_dir/"NotoSans-Regular.ttf"), 24)
    def node(x,y,w,h,title,lines):
        draw.rounded_rectangle((x,y,x+w,y+h),radius=14,fill="#FFFFFF",outline="#AECBD3",width=3)
        draw.text((x+22,y+19),title,font=bold,fill="#"+NAVY)
        for i,line in enumerate(lines):
            draw.text((x+22,y+63+i*31),line,font=small,fill="#"+MUTED)
    def arrow(x,y,u,v):
        draw.line((x,y,u,v), fill="#"+TEAL,width=5)
        from math import atan2, cos, sin
        a=atan2(v-y,u-x)
        draw.polygon([(u,v),(u-18*cos(a-.45),v-18*sin(a-.45)),(u-18*cos(a+.45),v-18*sin(a+.45))],fill="#"+TEAL)
    node(44,83,406,136,"NSE archive inputs",["OHLCV, ISIN, actions and calendar"])
    node(550,83,406,136,"Historical admission",["Scope, time and source hashes"])
    node(1050,83,406,136,"Saved research",["Ridge, covariance, regime studies"])
    node(44,313,406,136,"Upstox V3 integration",["Authorized Protobuf feed","Off in evaluation mode"])
    node(550,313,406,136,"FastAPI strategy terminal",["Evidence, quote and preview gates","Loopback evaluation server"])
    node(1050,313,406,136,"React / Vite",["Dashboard and Strategy Lab","Archived targets and preview"])
    node(44,543,406,136,"Local SQLite account",["Disposable snapshot","Cash and holdings"])
    node(550,543,406,136,"Preview-only boundary",["Withhold NAV without eligible marks","Execution disabled"])
    arrow(450,151,550,151); arrow(956,151,1050,151)
    arrow(1253,219,1253,266); draw.line((1253,266,753,266),fill="#"+TEAL,width=5); arrow(753,266,753,313)
    arrow(450,381,550,381); arrow(956,381,1050,381)
    draw.line((450,611,498,611,498,426),fill="#"+TEAL,width=5); arrow(498,426,550,426)
    arrow(752,449,752,543)
    image.save(F/"architecture.png")

def rgb(h): return RGBColor.from_string(h)
def add_field(p,kind):
    field=OxmlElement("w:fldSimple");field.set(qn("w:instr"),kind);p._p.append(field)
def shade(cell,fill):
    node=OxmlElement("w:shd");node.set(qn("w:fill"),fill);cell._tc.get_or_add_tcPr().append(node)
def text_runs(p,text):
    for i,segment in enumerate(re.split(r"\*\*(.*?)\*\*",text.strip())):
        if segment:
            run=p.add_run(segment);run.bold=bool(i%2)
def report():
    doc=Document()
    section=doc.sections[0]
    section.page_width=Inches(8.27);section.page_height=Inches(11.69)
    section.top_margin=section.bottom_margin=Inches(.75)
    section.left_margin=section.right_margin=Inches(.8)
    normal=doc.styles["Normal"]
    normal.font.name="Liberation Serif";normal.font.size=Pt(11.5)
    normal.paragraph_format.space_after=Pt(7)
    normal.paragraph_format.line_spacing=1.15
    for level in range(1,4):
        s=doc.styles[f"Heading {level}"];s.font.name=FONT;s.font.color.rgb=rgb(NAVY)
        s.font.size=Pt({1:22,2:15,3:12}[level])
    footer=section.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run("DRISHTIQ  •  B.Tech project report   /   ").font.size=Pt(9)
    add_field(footer,"PAGE")
    text=(D/"BTP_FINAL_REPORT.md").read_text()
    if "{{VERIFICATION_TABLE}}" in text: raise ValueError("Report verification table still pending")
    lines=text.splitlines()
    p=doc.add_paragraph();p.paragraph_format.space_before=Pt(160)
    run=p.add_run(lines[0][2:]);run.bold=True;run.font.size=Pt(43);run.font.name=FONT;run.font.color.rgb=rgb(NAVY)
    p=doc.add_paragraph();run=p.add_run(lines[1][3:]);run.font.size=Pt(21);run.font.color.rgb=rgb(TEAL)
    front_start = lines.index("### Institutional front matter")
    for line in lines[3:front_start]:
        if line.strip(): doc.add_paragraph(line.strip())
    doc.add_page_break()
    index=front_start
    while index < len(lines):
        line=lines[index].strip()
        if not line:
            index+=1
            continue
        if line.startswith("# "):
            doc.add_heading(line[2:],1)
        elif line.startswith("## "):
            if line.startswith("## Table"): doc.add_page_break()
            doc.add_heading(line[3:],2)
        elif line.startswith("### "):
            doc.add_heading(line[4:],3)
        elif line.startswith("!["):
            caption,path=re.match(r"!\[(.+?)\]\((.+?)\)",line).groups()
            p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next=True
            p.add_run().add_picture(str(D/path),width=Inches(6.4))
            p=doc.add_paragraph(caption,style="Caption");p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        elif line.startswith("|"):
            matrix=[]
            while index<len(lines) and lines[index].lstrip().startswith("|"):
                row=[s.strip() for s in lines[index].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"[: -]+",s) for s in row):matrix.append(row)
                index+=1
            t=doc.add_table(rows=0,cols=len(matrix[0]));t.style="Table Grid"
            for k,row in enumerate(matrix):
                tr=t.add_row()
                tr._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
                if k==0:tr._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
                for c,v in zip(tr.cells,row):
                    p=c.paragraphs[0];p.paragraph_format.space_after=Pt(4)
                    run=p.add_run(v);run.font.size=Pt(10)
                    if k==0:
                        shade(c,NAVY);run.bold=True;run.font.color.rgb=rgb("FFFFFF")
                    elif k%2:shade(c,"F1F6F8")
            continue
        else:
            p=doc.add_paragraph()
            text_runs(p,line)
        index+=1
    doc.core_properties.title="DRISHTIQ • B.Tech Final Project Report"
    doc.core_properties.author=""
    doc.save(D/"BTP_FINAL_REPORT.docx")

def slide_text(slide, s, x,y,w,h, size=20,bold=False,color=INK):
    frame=slide.shapes.add_textbox(PInches(x),PInches(y),PInches(w),PInches(h)).text_frame
    frame.margin_left=frame.margin_right=PInches(0)
    frame.margin_top=PInches(0);frame.word_wrap=True
    p=frame.paragraphs[0];p.text=s
    p.font.name=FONT;p.font.size=PPt(size);p.font.bold=bold;p.font.color.rgb=PRGB.from_string(color)
    return frame

def rect(slide,x,y,w,h,fill):
    sh=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,PInches(x),PInches(y),PInches(w),PInches(h))
    sh.fill.solid();sh.fill.fore_color.rgb=PRGB.from_string(fill);sh.line.fill.background()

def picture(slide,filename,x,y,w,h):
    path=F/filename
    with Image.open(path) as im:
        iw,ih=im.size
    scale=min(w/iw,h/ih);width,height=iw*scale,ih*scale
    slide.shapes.add_picture(str(path),PInches(x+(w-width)/2),PInches(y+(h-height)/2),width=PInches(width),height=PInches(height))

def deck():
    checks=json.loads((D/"evidence/academic_counts.json").read_text())
    content=[
        ("DRISHTIQ","NSE Quantitative Research & Virtual Portfolio Platform",[],
         None,"RV Harshith • S20240010203\nP Bharan Raj • S20240010176\nHari Vamsi • S20240010008\nGuide • Dr. Jahnabi Chakravarty   |   Department of CSE\n26 November 2026"),
        ("Problem","A plausible stock score still needs admissible data and a valid decision.",
         [("Relative return","Rank eligible equities across the same decision date."),("Portfolio risk","Convert scores into comparable, constrained weights."),("Operational readiness","Refuse a preview when quotes, identity or timing fail.")],None,""),
        ("Project objectives","Make each research and portfolio decision traceable.",
         [("Research","Chronological ranking, risk, regimes and challenger comparisons."),("Engineering","Local FastAPI, React and virtual-account workflow."),("Evidence","Replay saved results and surface admission and execution gates.")],None,""),
        ("System architecture","The application combines stored research with a separate account and quote path.",[], "architecture.png",""),
        ("Data qualification","Recovery completed the pilot’s content coverage. Historical availability remains open.",
         [("128 / 128 recovered","Eight special sessions × 16 predetermined EQ securities."),("Six provider conflicts","HDFCBANK volumes doubled and prices roughly halved relative to raw rows."),("0 / 16 qualified","Release versions, correction scope and share-unit continuity still required.")],None,""),
        ("Features and validation","Make every prediction with information available before the decision.",
         [("Past-only inputs","Momentum, returns, volatility, beta, relative ranks and market measures."),("20-session response","Keep the full label interval inside the intended fold."),("Spearman rank IC","Compare predicted order with realized order, then average by date.")],None,""),
        ("RAMA-Rank","The historical Ridge interval includes zero.",
         [("+0.049566","Mean rank IC over 544 scored dates."),("[−0.00743, +0.10761]","95% descriptive block-bootstrap interval."),("One frozen inference","30 October cutoff. Intended 2 November 2026 decision has expired.")],None,""),
        ("Markowitz shadow allocation","Under shared covariance, S2 had lower estimated daily volatility.",
         [("0.708320% vs 0.803210%","S2 versus S1. Estimated daily risk."),("15 stocks · 537 dates","Long-only, 90% equity, 10% cash, maximum 10% per stock.")],"strategy-allocations.png",""),
        ("Gaussian HMM","Historical filtered probabilities are available for inspection.",
         [("15 / 30 names","Current HMM observation threshold was unmet."),("374 / 537 dates","Required covariance observation basis unavailable.")],"hmm-research.png",""),
        ("RAMA-X","The exploratory volume increment was near zero.",
         [("−0.000420 paired IC","723 dates, p ≈ 0.769."),("9,112 X4 forecasts","Historical replay error below 10⁻¹⁹. Strict AX2 fits remain zero.")],"rama-x-research.png",""),
        ("DRISHTIQ demonstration","Inspect the saved targets, then validate the local preview.",
         [("Portfolio snapshot","₹613,889.27 cash and 50 APOLLOHOSP shares."),("NAV unavailable","Eligible quote absent. Preview refuses trade quantities.")],"rebalance-preview.png",""),
        ("Verification","Fresh runs cover the production build and the actual evaluation path.",
         [("Python",checks["python_short"]),("Frontend and native",checks["native_short"]),("Browser and preservation",checks["browser_short"])],None,""),
        ("Evidence and interpretation","Each metric supports a different claim.",
         [("Forecast quality","Rank IC describes cross-sectional order."),("Model-estimated risk","Volatility depends on the estimated covariance."),("Executed return","Requires admissible marks, costs and fills. Prospective predictions/outcomes 0/0.")],None,""),
        ("Limitations and next work","Qualify the historical inputs before committing to a new challenger trial.",
         [("Data","PIT versions, dated actions and identity/volume units."),("Validation","Survivor selection, overlapping labels and an exposed historical sample."),("Operations","Current feed, marks and execution permissions require independent checks.")],None,""),
        ("Conclusion","A reproducible research terminal with explicit limits on what can be claimed.",
         [("Demonstrate","Saved research, transparent risk and safe preview."),("Report","Inconclusive ranking evidence and blocked challengers."),("Discuss","What evidence would qualify a prospective comparison?")],None,""),
    ]
    prs=Presentation()
    prs.slide_width=PInches(13.333);prs.slide_height=PInches(7.5)
    for i,(title,takeaway,items,figure,metadata) in enumerate(content,1):
        slide=prs.slides.add_slide(prs.slide_layouts[6])
        rect(slide,0,0,13.333,7.5,"F6F9FB")
        rect(slide,0,0,13.333,.14,TEAL)
        slide_text(slide,title,.66,.46,12.0,.65,34,True,NAVY)
        slide_text(slide,takeaway,.69,1.23,12.0,.65,21,False,MUTED)
        if i==1:
            rect(slide,.7,2.39,11.9,3.3,NAVY)
            slide_text(slide,metadata,1.0,2.75,11.0,2.55,21,False,"FFFFFF")
        elif figure and not items:
            picture(slide,figure,.7,2.0,11.95,4.79)
        elif figure:
            picture(slide,figure,4.3,2.11,8.43,4.62)
            for j,(heading,body) in enumerate(items):
                y=2.35+j*1.62
                slide_text(slide,heading,.69,y,3.48,.51,20,True,TEAL)
                slide_text(slide,body,.69,y+.56,3.42,.96,17)
        else:
            for j,(heading,body) in enumerate(items):
                y=2.16+j*1.34
                rect(slide,.69,y,11.95,1.13,"FFFFFF")
                rect(slide,.69,y,.07,1.13,TEAL)
                slide_text(slide,heading,.92,y+.18,3.54,.78,22,True,TEAL)
                slide_text(slide,body,4.58,y+.18,7.75,.78,20)
        rect(slide,.69,7.0,11.95,.012,"BECED7")
        slide_text(slide,"DRISHTIQ  /  B.Tech project evaluation",.69,7.13,10,.25,10,False,MUTED)
        slide_text(slide,f"{i:02d} / 15",11.88,7.13,.8,.25,10,False,MUTED)
    prs.core_properties.title="DRISHTIQ • Evaluation Presentation"
    prs.core_properties.author=""
    prs.save(D/"BTP_EVALUATION_PRESENTATION.pptx")

if __name__=="__main__":
    diagram()
    report()
    deck()
