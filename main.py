from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from pathlib import Path
import csv, io
app=FastAPI(title='LeadFinder Pro')
class Import(BaseModel):
    csv_text: str = Field(max_length=500000)
@app.get('/')
def home(): return FileResponse(Path(__file__).with_name('index.html'))
@app.post('/api/import')
def import_rows(data: Import):
    rows=[]; seen=set()
    for r in csv.DictReader(io.StringIO(data.csv_text)):
        r={str(k).strip().lower():str(v or '').strip() for k,v in r.items() if k}
        row={k:r.get(k,'') for k in ('name','designation','company','linkedin','company_email','source')}
        key=tuple(row[k].casefold() for k in ('name','company','designation'))
        if row['name'] and row['company'] and key not in seen:
            seen.add(key); rows.append(row)
    return {'rows':rows}

from fastapi import HTTPException
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.parse import urljoin, urlsplit
from html.parser import HTMLParser
class EditionRequest(BaseModel):
    url: str
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None
class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.href=None; self.parts=[]; self.items=[]
    def handle_starttag(self, tag, attrs):
        if tag=='a':
            self.href=dict(attrs).get('href'); self.parts=[]
    def handle_data(self, data):
        if self.href: self.parts.append(data)
    def handle_endtag(self, tag):
        if tag=='a' and self.href:
            title=' '.join(' '.join(self.parts).split())
            url=urljoin('https://theenterpriseworld.com/americas-editions/',self.href)
            u=urlsplit(url)
            if u.scheme=='https' and u.netloc=='theenterpriseworld.com' and len(title)>25 and any(w in title.lower() for w in ('leader','founder','ceo','edition','entrepreneur')):
                self.items.append({'title':title,'url':url})
            self.href=None
@app.post('/api/editions')
def editions(data: EditionRequest):
    target='https://theenterpriseworld.com/americas-editions/'
    if data.url.rstrip('/')!=target.rstrip('/'):
        raise HTTPException(400,'Only the Americas editions index is supported in this version.')
    try:
        opener=build_opener(NoRedirect())
        with opener.open(Request(target,headers={'User-Agent':'LeadFinderResearch/1.0'}),timeout=12) as response:
            raw=response.read(3000000)
        parser=Links(); parser.feed(raw.decode('utf-8',errors='replace'))
        return {'items':list({x['url']:x for x in parser.items}.values())[:100]}
    except Exception:
        raise HTTPException(502,'Source unavailable or access restricted.')
