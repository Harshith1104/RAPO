"""Verify final office structure, media and PDF content after visual inspection."""
import json
import re
import subprocess
import zipfile
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parent
D = EVIDENCE.parent
media_counts = {}
for name, expected in [("BTP_FINAL_REPORT.docx", 7), ("BTP_EVALUATION_PRESENTATION.pptx", 5)]:
    with zipfile.ZipFile(D/name) as doc:
        assert doc.testzip() is None
        media_counts[name] = sum("/media/" in f for f in doc.namelist())
        assert media_counts[name] == expected
        if name.endswith(".pptx"):
            assert sum(bool(re.fullmatch(r"ppt/slides/slide\d+\.xml", f)) for f in doc.namelist()) == 15
pages = {}
terms = {
    "BTP_FINAL_REPORT.pdf":["11. Experimental results","12. Testing and validation","Figure 7.","References",
                            "0.049566","0.708320%","0.803210%","−0.000420"],
    "BTP_EVALUATION_PRESENTATION.pdf":["System architecture","Markowitz shadow allocation","Gaussian HMM","Conclusion","0.049566"]
}
for name, expected in terms.items():
    rendered = subprocess.check_output(["pdftotext","-layout",str(D/name),"-"],text=True)
    contents = rendered.split("\f")
    assert not contents.pop().strip()
    assert all(len(page.split())>=16 for page in contents),name
    for term in expected:
        assert term in rendered,(name, term)
    pages[name]=len(contents)
    if name.endswith("PRESENTATION.pdf"):
        assert len(contents)==15
report_markdown = (D/"BTP_FINAL_REPORT.md").read_text()
assert len(re.findall(r"^# \d+\.",report_markdown,re.M))==15
for reference in re.findall(r"^!\[.*?\]\((.+?)\)",report_markdown,re.M):
    assert (D/reference).stat().st_size>0
questions = sum(bool(re.match(r"^\d+\. \*\*",line)) for line in (D/"BTP_VIVA_QUESTIONS_AND_ANSWERS.md").read_text().splitlines())
assert questions>=40
info = {"pdf_pages":pages,"embedded_media":media_counts,"blank_pages":0,"viva_questions":questions,
        "visual_review":"All PDF pages/slides were inspected by rendered page images. Figures are actual browser captures or the implementation architecture diagram.",
        "metadata_open":"Formal institution and academic year, approved acknowledgement and applicable institutional signatures"}
(EVIDENCE/"academic_verification.json").write_text(json.dumps(info,indent=2)+"\n")
print(info)
