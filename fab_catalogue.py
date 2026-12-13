"""Read the launcher's local Fab index only. No account data, credentials or network."""
import argparse
import csv
from html import escape
import json
import os
from pathlib import Path
from uuid import UUID

def export(source, output):
    doc=json.loads(source.read_text(encoding="utf-8-sig"))
    entries={}
    for item in doc["listings"]:
        uid=str(UUID(item["uid"]))
        title=item["title"].strip()
        if not title:
            raise ValueError("Missing title for "+uid)
        key=entries.setdefault(uid,[title,set()])
        key[1].update(item.get("artifactIds") or [])
    if not entries:
        raise ValueError("Fab library snapshot is empty")
    rows=[(title,"https://www.fab.com/listings/"+uid," | ".join(sorted(tags))) for uid,(title,tags) in entries.items()]
    rows.sort(key=lambda row:row[0].casefold())
    output.mkdir(parents=True,exist_ok=True)
    with (output/"FabLibrary.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.writer(stream)
        writer.writerow(["Title","Fab listing","Launcher artifact IDs"])
        for row in rows:
            writer.writerow(["'"+s if s.lstrip().startswith(("=","+","-","@")) else s for s in row])
    summary=f'{len(rows)} distinct listings · {len(doc["listings"])} entries · {len(doc["unresolved"])} unresolved · {doc["walkedAt"][:10]}'
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Fab library</title>
<style>body{margin:0 auto;max-width:980px;padding:0 20px;font:16px/1.5 system-ui;color:#122b36;background:#f8f6f1}header{position:sticky;top:0;background:#f8f6f1;padding:20px 0 12px;border-bottom:2px solid #16625c}h1{margin:0;font:38px Georgia}input{font:inherit;border:1px solid #829596;padding:10px;width:75%;border-radius:8px}article{padding:10px 0;border-bottom:1px solid #ced8d6}a{font-weight:600;color:#12645b;text-decoration:none}a:hover{text-decoration:underline}small{display:block;color:#546365;overflow-wrap:anywhere}output{padding:10px}</style>
<header><h1>Fab library</h1><p>"""+escape(summary)+"""</p><small>Launcher snapshot. Includes free claims and purchases. Installation and price are unknown.</small><br>
<input type="search" aria-label="Filter titles and IDs" placeholder="Search titles and artifact IDs" id="query"><output id="count"></output></header><main>"""
    for title,url,ids in rows:
        page+=f'<article><a target="_blank" rel="noopener noreferrer" href="{url}">{escape(title)}</a><small>{escape(ids)}</small></article>\n'
    page+=r"""</main><script>const items=[...document.querySelectorAll('article')],q=document.querySelector('#query');
function filter(){let n=0;const words=q.value.toLowerCase().trim().split(/\s+/);for(const row of items){row.hidden=!words.every(w=>row.textContent.toLowerCase().includes(w));if(!row.hidden)n++}document.querySelector('#count').textContent=n+' shown'}q.oninput=filter;filter()</script></html>"""
    (output/"FabLibrary.html").write_text(page,encoding="utf-8")
    print(summary)

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--source",type=Path,default=Path(os.environ.get("LOCALAPPDATA","."))/"com.epicgames.eglv2/fab/detect-cache/library-walk.json")
    cli.add_argument("--output",type=Path,required=True)
    args=cli.parse_args()
    if not args.source.is_file():
        cli.error("No supported index. Open Fab Library in the Epic launcher, let it refresh and retry.")
    export(args.source,args.output)
