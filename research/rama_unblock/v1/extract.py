"""Keep member bytes and derived text separate; read XLSX without new packages."""
import io
import subprocess
import xml.etree.ElementTree as ET
import zipfile
from common import *

NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}


def cache_bytes(p,raw):
    p=safe_path(p)
    if p.exists():
        if p.read_bytes()!=raw:raise ValueError('EXTRACTED_BYTES_CHANGED')
    else:
        with p.open('xb') as f:f.write(raw)


def xlsx_rows(blob):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        strings=[''.join(t.itertext()) for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',NS) for t in [si]]
        names=[s.get('name') for s in ET.fromstring(z.read('xl/workbook.xml')).findall('m:sheets/m:sheet',NS)]
        out=[]
        for i,name in enumerate(names,1):
            for row in ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml')).findall('m:sheetData/m:row',NS):
                values={}
                for c in row.findall('m:c',NS):
                    v=c.find('m:v',NS)
                    if v is not None:values[c.get('r')]=''.join(strings[int(v.text)] if c.get('t')=='s' else v.text)
                out.append(dict(sheet=name,row=int(row.get('r')),cells=values))
        return out


def main():
    member_records=[];texts=[]
    for p in sorted((B/'raw').glob('*')):
        files=[]
        if p.suffix=='.zip':
            with zipfile.ZipFile(p) as z:
                if z.testzip():raise ValueError('ZIP_CRC_FAILED')
                for name in z.namelist():
                    if Path(name).name!=name:raise ValueError('UNSAFE_MEMBER')
                    raw=z.read(name);dest=B/'extracted'/p.stem/name
                    cache_bytes(dest,raw)
                    member_records.append(dict(archive=str(p.relative_to(ROOT)),archive_sha256=digest(p),member=name,
                        extracted_file=str(dest.relative_to(ROOT)),member_sha256=digest(dest),bytes=len(raw)))
                    files.append(dest)
        else:files=[p]
        for f in files:
            if f.suffix.lower()=='.pdf':
                text=subprocess.run(['pdftotext',str(f),'-'],check=True,capture_output=True,text=True).stdout
                dest=B/'text'/(p.stem+'__'+f.stem+'.txt')
                cache_bytes(dest,(text.strip()+'\n').encode())
                texts.append(dict(source=str(f.relative_to(ROOT)),source_sha256=digest(f),text_file=str(dest.relative_to(ROOT)),text_sha256=digest(dest),method='pdftotext',authoritative=False))
                if f.name in ['SURV50843.pdf','CML50827.pdf','CML50803.pdf','CML50811.pdf','CML50806.pdf']:
                    prefix=B/'ocr'/f.stem;safe_path(prefix)
                    count=2 if f.name=='SURV50843.pdf' else 1
                    if not list((B/'ocr').glob(f.stem+'-*.png')):
                        subprocess.run(['pdftoppm','-f','1','-l',str(count),'-scale-to','2200','-png',str(f),str(prefix)],check=True,capture_output=True)
                    for png in sorted((B/'ocr').glob(f.stem+'-*.png')):
                        attempt=subprocess.run(['tesseract',str(png),'stdout'],capture_output=True,text=True)
                        t=png.with_suffix('.txt')
                        if attempt.returncode==0:cache_bytes(t,(attempt.stdout.strip()+'\n').encode())
                        texts.append(dict(source=str(f.relative_to(ROOT)),source_sha256=digest(f),rendered_image=str(png.relative_to(ROOT)),image_sha256=digest(png),
                            text_file=str(t.relative_to(ROOT)) if t.exists() else None,text_sha256=digest(t) if t.exists() else None,
                            method='tesseract_derived_not_original',ocr_exit_code=attempt.returncode,ocr_stderr=attempt.stderr[:1200],
                            manual_image_review_required=attempt.returncode!=0,authoritative=False))
            if f.suffix.lower()=='.xlsx':save(B/'surveillance_annexure_cells.json',dict(source=str(f.relative_to(ROOT)),sha256=digest(f),sheets=xlsx_rows(f.read_bytes()),
                original_values_preserved=True,spreadsheet_metadata_is_not_publication_evidence=True))
    save(B/'extraction_manifest.json',dict(members=member_records,texts=texts))
    print(json.dumps(dict(members=len(member_records),text_extractions=len(texts))))


if __name__=='__main__':main()
