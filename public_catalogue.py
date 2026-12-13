"""Add an intentionally public list of titles and canonical links to an exported starter site."""
import argparse
import csv
from html import escape
from pathlib import Path
import re
import datetime

cli=argparse.ArgumentParser()
cli.add_argument('csv',type=Path)
cli.add_argument('site',type=Path)
cli.add_argument('--date',type=datetime.date.fromisoformat,required=True)
args=cli.parse_args()
items={}
with args.csv.open(encoding='utf-8-sig',newline='') as stream:
    for row in csv.DictReader(stream):
        url=row["Fab listing"]
        if not re.fullmatch(r"https://www\.fab\.com/listings/[a-f0-9-]{36}",url):
            raise ValueError("Invalid listing URL")
        items[url]=row["Title"].strip()
if not items:
    raise ValueError("No titles found")
count=f'{len(items):,}'
cards=''.join(f'<li><a href="{url}" target="_blank" rel="noopener noreferrer">{escape(title)}</a></li>\n' for url,title in sorted(items.items(),key=lambda i:i[1].casefold()))
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Fab library · Project starter</title>
<style>body{margin:0 auto;max-width:980px;padding:0 5vw 6rem;background:#f6f5ee;color:#153b35;font:17px/1.5 system-ui}a{color:#145344}header{padding-top:2rem}h1{font:clamp(38px,7vw,72px)/1 Georgia;margin:.4em 0}section{position:sticky;top:0;background:#f6f5ee;padding:1rem 0;border-bottom:2px solid #15564a}input{width:100%;padding:.85rem 1rem;font:inherit;border:1px solid #66877f;border-radius:6px}output{display:block;font-size:14px;padding-top:.45rem}ul{padding:0;margin:0;list-style:none}li a{display:block;text-decoration:none;padding:.75rem .25rem;border-bottom:1px solid #becdc3;overflow-wrap:anywhere}li a:hover{background:#e8eddf;text-decoration:underline}small{letter-spacing:.1em}</style>
<header><a href="./">← Project starter</a><h1>Fab library</h1><small>"""+count+" LISTINGS · "+str(args.date)+"""</small><p>Browse the collection by title. Each link opens the original listing on Fab. Paid and free claims appear together. Access and licensing remain with Fab.</p></header>
<section><input type="search" placeholder="Search for buildings, animals, environments…" aria-label="Filter by title"><output aria-live="polite"></output></section>
<ul>"""+cards+"""</ul><script>
const search=document.querySelector('input'),rows=Array.from(document.querySelectorAll('li'),li=>[li,li.textContent.toLowerCase()]);
function filter(){let n=0;const words=search.value.toLowerCase().trim().split(/\\s+/);
for(const [li,title] of rows){li.hidden=!words.every(word=>title.includes(word));if(!li.hidden)n++}
document.querySelector('output').textContent=n? n+' of '+rows.length+' listings':'No matches. Try a shorter search.'}
search.addEventListener('input',filter);filter()
</script></html>"""
(args.site/'library.html').write_text(page,encoding='utf-8')
p=args.site/'index.html'
s=p.read_text(encoding="utf-8-sig")
anchor='href="./library.html"'
if anchor not in s:
    at=s.index('</a>',s.index('class="repo"'))+4
    s=s[:at]+' <a style="display:inline-block;padding:12px" href="./library.html">Browse '+count+' Fab listings →</a>'+s[at:]
else:
    s=re.sub(r'(href="\./library.html">Browse )[0-9,]+',lambda m:m.group(1)+count,s)
p.write_text(s,encoding="utf-8")
print(count,"public titles")
