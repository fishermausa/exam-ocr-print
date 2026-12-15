"""Save page text locally and print only compact routing hints."""
import argparse
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from itertools import groupby
import json
import unicodedata
import pymupdf

def ranges(nums):
    result = []
    for _,items in groupby(enumerate(nums), lambda pair: pair[1]-pair[0]):
        group = [n for _,n in items]
        result.append(str(group[0]) if len(group)==1 else f"{group[0]}-{group[-1]}")
    return ",".join(result)

def inspect(page):
    text = page.get_text()
    chars = [c for c in text if not c.isspace()]
    if not chars:
        return "scan", text
    bad = any(c == "\ufffd" or unicodedata.category(c) in {"Co","Cc","Cn"} for c in chars)
    area = max(1,page.cropbox.get_area())
    images = sum((pymupdf.Rect(i["bbox"]) & page.cropbox).get_area()
                 for i in page.get_image_info())
    if (len(chars)<50 or bad or images>area*.15 or
        any(span["type"]==3 or span["opacity"]<.1 for span in page.get_texttrace())):
        return "check", text
    return "text", text

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("source",type=Path)
parser.add_argument("out",type=Path)
a=parser.parse_args()
digest=sha256()
with a.source.open("rb") as source:
    for chunk in iter(lambda:source.read(1024*1024), b""):
        digest.update(chunk)
key=digest.hexdigest()
root=a.out/key[:16]
root.mkdir(parents=True,exist_ok=True)
cache=root/"routes.json"
if cache.exists():
    saved=json.loads(cache.read_text(encoding="utf8"))
else:
    saved={}
if saved.get("sha256")==key and all((root/f"p{n:03}.txt").exists()
    for kind,ns in saved["routes"].items() if kind!="scan" for n in ns):
    groups=saved["routes"]
else:
    groups=defaultdict(list)
    if a.source.suffix.lower()==".pdf":
        with pymupdf.open(a.source) as doc:
            if doc.needs_pass:
                parser.error("Password required")
            for n,page in enumerate(doc,1):
                kind,text=inspect(page)
                groups[kind].append(n)
                if kind!="scan":
                    (root/f"p{n:03}.txt").write_text(text,encoding="utf8")
    else:
        groups["scan"].append(1)
    cache.write_text(json.dumps(dict(sha256=key,routes=groups)),encoding="utf8")
print(root)
for kind,ns in groups.items():
    label=ranges(ns)
    print(kind,len(ns),label if len(label)<100 else "see routes.json")
