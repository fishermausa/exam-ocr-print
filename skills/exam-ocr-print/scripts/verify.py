"""Compare a native exam PDF to reviewed text and an independently counted inventory."""
import argparse
import json
import re
from pathlib import Path
import pymupdf as fitz

cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument("manifest",type=Path)
cli.add_argument("pdf",type=Path)
cli.add_argument("--questions-only",action="store_true",
                 help="For custom layouts compare question/paragraph/word-bank blocks in order, ignoring non-question matter")
cli.add_argument("--preview",type=Path)
a=cli.parse_args()
data=json.loads(a.manifest.read_text(encoding="utf8"))
doc=fitz.open(a.pdf)
errors=[]
dims={"A3":(297,420),"A4":(210,297)}[data["paper"]]
if data["landscape"]:
    dims=dims[::-1]

def norm(s):
    return re.sub(r"_+","_",re.sub(r"\s+","",s))

def content(b):
    if "heading" in b:
        return b["heading"]
    if "bank" in b:
        return "".join(b["bank"])
    if "table" in b:
        return "".join("".join(row) for row in b["table"])
    opts=b.get("options",[])
    prefix="()" if opts else ""
    if "n" in b:
        prefix+=str(b["n"])+"."
    return prefix+re.sub(r"_\{\d+\}","_",b["text"])+"".join(
        chr(65+j)+"."+opt for j,opt in enumerate(opts))

if len(doc)!=len(data["pages"]):
    errors.append("Page count mismatch")
if a.preview:
    a.preview.mkdir(exist_ok=True,parents=True)
numbers=[]
options=0
blanks=0
for p,cols in zip(doc,data["pages"]):
    pg=p.number+1
    w,h=p.rect.width,p.rect.height
    if any(abs(pt*25.4/72-mm)>.15 for pt,mm in zip((w,h),dims)):
        errors.append(f"Page {pg}: wrong physical size or orientation")
    if p.get_images() and not a.questions_only:
        errors.append(f"Page {pg}: raster images in text-only layout")
    if a.preview:
        p.get_pixmap(matrix=fitz.Matrix(1750/max(w,h),1750/max(w,h))).save(a.preview/f"preview-{pg:03}.png")
    raw=p.get_text()
    if not raw.strip() or "\ufffd" in raw or norm(data["title"]) not in norm(raw):
        errors.append(f"Page {pg}: missing title, empty text or replacement glyph")
    for block in p.get_text("dict",flags=fitz.TEXTFLAGS_TEXT)["blocks"]:
        for ln in block.get("lines",[]):
            for s in ln["spans"]:
                x,y,r,b=s["bbox"]
                if s["color"] or min(x,y,w-r,h-b)<10:
                    errors.append(f"Page {pg}: color or unsafe text bounds {s['text'][:32]}")
    for shape in p.get_drawings():
        for k in ("color","fill"):
            col=shape.get(k)
            if col and (len(col) not in (1,3) or any(v not in (0.,1.) for v in col) or len(set(col))>1):
                errors.append(f"Page {pg}: review vector color {col}")
    body=p.get_text(clip=fitz.Rect(0,56,w,h-39))
    snippets=[]
    for column in cols:
        for block in column:
            options+=len(block.get("options",[]))
            if "n" in block:
                numbers.append(int(block["n"]))
            numbers.extend(map(int,re.findall(r'(?<![\d.])(\d+)\.\s*_',block.get("text",""))))
            if a.questions_only and ("heading" in block or "table" in block):
                continue
            snippets.append(norm(content(block)))
    actual=norm(body)
    blanks+=actual.count("_")
    if a.questions_only:
        pos=0
        for part in snippets:
            i=actual.find(part,pos)
            if i==-1:
                errors.append(f"Page {pg}: missing or changed {part[:54]}")
            else:
                pos=i+len(part)
    elif actual!="".join(snippets):
        expected="".join(snippets)
        i=next((i for i,(a1,b1) in enumerate(zip(expected,actual)) if a1!=b1),min(len(expected),len(actual)))
        errors.append(f"Page {pg}: at {i} expected {expected[i:i+52]!r}, found {actual[i:i+52]!r}")
for name,val in (("numbers",numbers),("options",options),("blanks",blanks)):
    if val!=data["expected"][name]:
        errors.append(f"Wrong {name}: {val}")
if errors:
    raise SystemExit("\n".join(dict.fromkeys(errors)))
print(f"Matched {len(doc)} pages, {len(numbers)} questions, {options} options, {blanks} blanks")
