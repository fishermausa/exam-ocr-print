"""Typeset a reviewed exam manifest, measuring each column before drawing it."""
import argparse
import io
import json
import re
from pathlib import Path
from reportlab.lib.pagesizes import A3, A4
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("manifest", type=Path)
cli.add_argument("pdf", type=Path)
args = cli.parse_args()
data = json.loads(args.manifest.read_text(encoding="utf8"))
for face, path, index in [
    ("R", "Supplemental/Times New Roman.ttf", 0),
    ("B", "Supplemental/Times New Roman Bold.ttf", 0),
    ("Z", "Supplemental/Songti.ttc", 6), ("H", "STHeiti Medium.ttc", 1)]:
    fm.registerFont(TTFont(face, "/System/Library/Fonts/"+path, subfontIndex=index))
W,H = {"A3": A3, "A4": A4}[data["paper"]]
if data["landscape"]:
    W,H = H,W
buf = io.BytesIO()
c = Canvas(buf, pagesize=(W,H))
c.setTitle(data["title"])
c.setViewerPreference("PrintScaling","None")
margin, gutter, top, bottom = 30,24,65,H-45
paint = False

def rule(x,y,right,end=None,weight=.5):
    if paint:
        c.setLineWidth(weight)
        c.line(x,H-y,right,H-(y if end is None else end))

def draw(s,x,y,z,bold=False,limit=None,center=False):
    runs = []
    for ch in s:
        f = "B" if bold else "R"
        if ord(ch) not in fm.getFont(f).face.charWidths:
            f = "H" if bold else "Z"
        if ord(ch) not in fm.getFont(f).face.charWidths:
            raise ValueError("Missing glyph "+ch)
        if runs and runs[-1][0]==f:
            runs[-1][1]+=ch
        else:
            runs.append([f,ch])
    size = sum(fm.stringWidth(t,f,z) for f,t in runs)
    if limit is not None and size>limit+.01:
        raise ValueError(f"Too wide ({size:.1f} > {limit:.1f}): {s}")
    if center:
        x-=size/2
    if paint and y is not None:
        for f,t in runs:
            c.setFont(f,z)
            c.drawString(x,H-y,t)
            x+=fm.stringWidth(t,f,z)
    return size

def paragraph(s,x,y,w,z,lh,bw,indent=0):
    # One token can include an inline question number, answer field and word cue.
    tokens = re.findall(r'(?:\d+\.)?_(?:\{[0-9]+\})?(?: *\([^)]*\)|（[^）]*）)?[.,!?]?|'
                        r'（[^）]*）[.,!?]?|\[[^\]]*\]|[^\s_（\[\u3400-\u9fff]+|.',s)
    row = ""
    space = ""
    for tok in tokens:
        if tok.isspace():
            space = " "
            continue
        tok = re.sub(r'_(?:\{([0-9]+)\})?',lambda m:"_"*max(1,round(float(m[1] or bw)/(z*.5))),tok)
        if draw(row+space+tok,0,None,z) > w-indent and row:
            draw(row,x+indent,y+z,z,limit=w-indent)
            y+=lh
            row,space,indent = "","",0
        row+=space+tok
        space=""
    draw(row,x+indent,y+z,z,limit=w-indent)
    return y+lh

def block(b,x,y,w):
    z=b.get("size",data.get("size",11.8))
    lh=b.get("leading",z*1.33)
    if lh<z*1.12:
        raise ValueError("Insufficient leading")
    if "heading" in b:
        draw(b["heading"],x,y+z,z,True,w)
        return y+lh+1
    if "table" in b:
        rows=b["table"]
        ratios=b.get("widths",[1]*len(rows[0]))
        widths=[w*r/sum(ratios) for r in ratios]
        rule(x,y,x+w)
        for row in rows:
            if len(row)!=len(widths):
                raise ValueError("Ragged table")
            h=6+max(len(v.split("\n")) for v in row)*lh
            u=x
            for cell,cw in zip(row,widths):
                rule(u,y,u,y+h)
                for j,t in enumerate(cell.split("\n")):
                    draw(t,u+4,y+3+j*lh+z,z,limit=cw-8)
                u+=cw
            rule(x+w,y,x+w,y+h)
            y+=h
            rule(x,y,x+w)
        return y
    if "bank" in b:
        words=b["bank"]
        gap=(w-sum(draw(s,0,None,z,True) for s in words))/(len(words)+1)
        if gap<5:
            raise ValueError("Word bank too wide")
        u=x+gap
        for s in words:
            u+=draw(s,u,y+z+4,z,True)+gap
        if paint:
            c.rect(x,H-y-lh-8,w,lh+8)
        return y+lh+8
    opts=b.get("options",[])
    if "n" in b:
        label=str(b["n"])+"."
        dx=max(20,draw(label,0,None,z,True)+5)
        if opts:
            dx+=draw("(     )",x,y+z,z)+6
        draw(label,x+dx-5-draw(label,0,None,z,True),y+z,z,True)
        x+=dx
        w-=dx
    for part in b["text"].split("\n"):
        y=paragraph(part,x,y,w,z,lh,b.get("blank",49 if opts else 64),b.get("indent",0))
    if opts:
        labels=[chr(65+j)+". "+s for j,s in enumerate(opts)]
        widest=max(draw(t,0,None,z) for t in labels)
        count=next((n for n in (len(opts),2) if len(opts)%n==0 and widest+7<=w/n),1)
        if count==1:
            for t in labels:
                y=paragraph(t,x,y,w,z,lh,50)
        else:
            for j,t in enumerate(labels):
                draw(t,x+(j%count)*w/count,y+z+(j//count)*lh,z,limit=w/count-6)
            y+=lh*(len(opts)//count)
    return y

for pn,page in enumerate(data["pages"],1):
    paint=True
    draw(data["title"],margin,41,17,True,W-2*margin)
    rule(margin,52,W-margin,weight=1.2)
    rule(margin,H-35,W-margin)
    draw(f"{pn} / {len(data['pages'])}",W/2,H-20,10,center=True)
    w=(W-2*margin+gutter)/len(page)-gutter
    for col,blocks in enumerate(page):
        x=margin+col*(w+gutter)
        if col:
            rule(x-gutter/2,top,x-gutter/2,bottom,.35)
        paint=False
        try:
            heights=[block(b,x,0,w) for b in blocks]
            gap=min(12,(bottom-top-sum(heights))/max(1,len(blocks)-1))
            if gap<2:
                raise ValueError(f"Column overflow, free {sum(heights)+2*(len(blocks)-1)-(bottom-top):.1f} pt")
            y=top
            paint=True
            for b in blocks:
                y=block(b,x,y,w)+gap
        except Exception as err:
            raise ValueError(f"Page {pn}, column {col+1}: {err}") from err
    c.showPage()
c.save()
with args.pdf.open("xb") as f:
    f.write(buf.getvalue())
