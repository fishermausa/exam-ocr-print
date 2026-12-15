"""Render source pages intact, then crop optional reading columns."""
import argparse
from pathlib import Path
import pymupdf
from PIL import Image, ImageOps

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source", type=Path)
parser.add_argument("out", type=Path)
parser.add_argument("--dpi", type=int, default=290)
parser.add_argument("--rotate", type=int, choices=(0,90,180,270), default=0, help="CCW degrees")
parser.add_argument("--cuts", default="", help="Fractions from left. Separate pages with semicolons.")
parser.add_argument("--overlap", type=float, default=.007, help="Share of page width on each side")
parser.add_argument("--page", type=int, help="Only process this 1-based page")
a = parser.parse_args()
if not (0 <= a.overlap < .25 and 0 < a.dpi <= 600):
    parser.error("Invalid overlap or dpi")
a.out.mkdir(parents=True, exist_ok=True)
pdf = pymupdf.open(a.source) if a.source.suffix.lower()==".pdf" else None
total = len(pdf) if pdf else 1
spec = a.cuts.split(";")
if len(spec) not in (1,total) or (a.page is not None and not 1<=a.page<=total):
    parser.error("Check page index or cut specification")
for i in range(1,total+1):
    if a.page and i != a.page:
        continue
    if pdf:
        page = pdf[i-1]
        pix = page.get_pixmap(dpi=a.dpi, colorspace=pymupdf.csRGB, alpha=False)
        img = Image.frombytes("RGB", (pix.width,pix.height), pix.samples)
        del pix
    else:
        img = ImageOps.exif_transpose(Image.open(a.source)).convert("RGB")
    if a.rotate:
        img = img.rotate(a.rotate, expand=True)
    w,h = img.size
    cuts = [0]+[float(x) for x in spec[(i-1)%len(spec)].split(",") if x]+[1]
    if cuts != sorted(set(cuts)) or not all(0 <= f <= 1 for f in cuts):
        parser.error("Cuts must be strictly increasing between 0 and 1")
    img.save(a.out/f"page-{i:03}.png")
    for col,(lo,hi) in enumerate(zip(cuts,cuts[1:]),1):
        if len(cuts)==2:
            break
        box = (max(0,round(w*(lo-a.overlap))),0,min(w,round(w*(hi+a.overlap))),h)
        img.crop(box).save(a.out/f"p{i:03}-c{col:02}.png")
    print(i, w,h, "columns",len(cuts)-1)
