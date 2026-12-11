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
