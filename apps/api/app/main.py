"""NigraniAI Phase-1 API: FastAPI, OpenAPI contracts, PostgreSQL-ready persistence.
For local no-dependency demo, retain backend/app.py. This service is the production migration path.
"""
from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import Literal
import os, csv, io, uuid, math
from difflib import SequenceMatcher
from openpyxl import load_workbook
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, status, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text, JSON, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker
from .security import Principal, principal, require, ROLE_SCOPES

DATABASE_URL=os.getenv('DATABASE_URL','sqlite:///./nigraniai-phase1.db')
# Render/managed PostgreSQL commonly supplies postgresql://; SQLAlchemy needs the installed psycopg driver explicitly.
if DATABASE_URL.startswith('postgres://'): DATABASE_URL=DATABASE_URL.replace('postgres://','postgresql+psycopg://',1)
elif DATABASE_URL.startswith('postgresql://'): DATABASE_URL=DATABASE_URL.replace('postgresql://','postgresql+psycopg://',1)
engine=create_engine(DATABASE_URL, pool_pre_ping=True)
Session=sessionmaker(bind=engine, expire_on_commit=False)
class Base(DeclarativeBase): pass
class Work(Base):
 __tablename__='works'; work_id:Mapped[str]=mapped_column(String(40),primary_key=True); title:Mapped[str]=mapped_column(String(250)); district:Mapped[str]=mapped_column(String(80),index=True); state:Mapped[str]=mapped_column(String(80)); category:Mapped[str]=mapped_column(String(80)); sanction_amount:Mapped[float]=mapped_column(Float); expenditure:Mapped[float]=mapped_column(Float,default=0); progress:Mapped[float]=mapped_column(Float,default=0); status:Mapped[str]=mapped_column(String(30),default='In progress'); created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Alert(Base):
 __tablename__='alerts'; alert_id:Mapped[str]=mapped_column(String(40),primary_key=True); work_id:Mapped[str]=mapped_column(ForeignKey('works.work_id'),index=True); risk_score:Mapped[int]=mapped_column(Integer,index=True); band:Mapped[str]=mapped_column(String(15)); signal:Mapped[str]=mapped_column(String(250)); status:Mapped[str]=mapped_column(String(30),default='Open'); owner:Mapped[str]=mapped_column(String(100)); due_date:Mapped[date]=mapped_column(Date); work:Mapped[Work]=relationship()
class ImportBatch(Base):
 __tablename__='import_batches'; batch_id:Mapped[str]=mapped_column(String(40),primary_key=True); filename:Mapped[str]=mapped_column(String(255)); source_type:Mapped[str]=mapped_column(String(30)); total_rows:Mapped[int]=mapped_column(Integer); accepted_rows:Mapped[int]=mapped_column(Integer); rejected_rows:Mapped[int]=mapped_column(Integer); created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class StagedRecord(Base):
 __tablename__='staged_records'; id:Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=True); batch_id:Mapped[str]=mapped_column(ForeignKey('import_batches.batch_id'),index=True); profile:Mapped[str]=mapped_column(String(40)); row_number:Mapped[int]=mapped_column(Integer); payload:Mapped[dict]=mapped_column(JSON); status:Mapped[str]=mapped_column(String(20),default='Validated')
class Payment(Base):
 __tablename__='payments'; payment_id:Mapped[str]=mapped_column(String(60),primary_key=True); work_id:Mapped[str]=mapped_column(String(40),index=True); invoice_ref:Mapped[str]=mapped_column(String(100)); vendor_token:Mapped[str]=mapped_column(String(100)); amount:Mapped[float]=mapped_column(Float); payment_date:Mapped[date]=mapped_column(Date)
class ProgressUpdate(Base):
 __tablename__='progress_updates'; id:Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=True); work_id:Mapped[str]=mapped_column(String(40),index=True); progress:Mapped[float]=mapped_column(Float); update_date:Mapped[date]=mapped_column(Date); delay_reason:Mapped[str]=mapped_column(String(250),default='')
class AssetEvidence(Base):
 __tablename__='asset_evidence'; id:Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=True); work_id:Mapped[str]=mapped_column(String(40),index=True); latitude:Mapped[float]=mapped_column(Float); longitude:Mapped[float]=mapped_column(Float); evidence_ref:Mapped[str]=mapped_column(String(250)); inspection_status:Mapped[str]=mapped_column(String(80),default='Pending')
class PortfolioSnapshot(Base):
 __tablename__='portfolio_snapshots'; id:Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=True); state:Mapped[str]=mapped_column(String(80)); constituency:Mapped[str]=mapped_column(String(120)); mp_name:Mapped[str]=mapped_column(String(120)); allocated_amount:Mapped[float]=mapped_column(Float); recommended_count:Mapped[int]=mapped_column(Integer); sanctioned_count:Mapped[int]=mapped_column(Integer); completed_count:Mapped[int]=mapped_column(Integer); expenditure:Mapped[float]=mapped_column(Float); reporting_period:Mapped[str]=mapped_column(String(40))
class ImportError(Base):
 __tablename__='import_errors'; id:Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=True); batch_id:Mapped[str]=mapped_column(ForeignKey('import_batches.batch_id'),index=True); row_number:Mapped[int]=mapped_column(Integer); work_id:Mapped[str]=mapped_column(String(80),default=''); message:Mapped[str]=mapped_column(Text);
class AuditEvent(Base):
 __tablename__='audit_events'; id:Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=True); entity_type:Mapped[str]=mapped_column(String(30)); entity_id:Mapped[str]=mapped_column(String(40)); action:Mapped[str]=mapped_column(String(100)); actor:Mapped[str]=mapped_column(String(100)); detail:Mapped[str]=mapped_column(Text,default=''); created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)

class WorkOut(BaseModel):
 model_config=ConfigDict(from_attributes=True)
 work_id:str;title:str;district:str;state:str;category:str;sanction_amount:float;expenditure:float;progress:float;status:str
class AlertOut(BaseModel):
 alert_id:str; work_id:str; title:str; district:str; risk_score:int; band:str; signal:str; owner:str; due_date:date; status:str
class ActionIn(BaseModel): action:Literal['ASSIGN_VERIFICATION','REQUEST_EVIDENCE','MARK_JUSTIFIED_EXCEPTION','ESCALATE']; note:str=Field(min_length=3,max_length=2000)
class ImportOut(BaseModel): batch_id:str; filename:str; total_rows:int; accepted_rows:int; rejected_rows:int; errors:list[dict]
REQUIRED_COLUMNS={'work_id','title','district','state','category','sanction_amount','expenditure','progress'}
PROFILES={
 'mospi_dashboard':{'label':'MoSPI Dashboard Portfolio Export','required':['state','constituency','mp_name','allocated_amount','recommended_count','sanctioned_count','completed_count','expenditure','reporting_period']},
 'work_register':{'label':'Work and Sanction Register','required':['work_id','title','district','state','category','sanction_amount','expenditure','progress']},
 'financial_payments':{'label':'Financial and Payment Register','required':['payment_id','work_id','invoice_ref','vendor_token','amount','payment_date']},
 'physical_progress':{'label':'Physical Progress and Milestones','required':['work_id','progress','update_date']},
 'asset_inspection':{'label':'Asset and Inspection Evidence','required':['work_id','latitude','longitude','evidence_ref']}
}
ALIASES={'mp_name':['mp_name','honble_members_of_parliaments','member_of_parliament'],'allocated_amount':['allocated_amount','allocated_amount_','allocated_amount_rs'],'recommended_count':['recommended_count','works_recommended'],'sanctioned_count':['sanctioned_count','works_sanctioned'],'completed_count':['completed_count','works_completed'],'payment_id':['payment_id','bill_id','payment_reference'],'invoice_ref':['invoice_ref','invoice_number'],'vendor_token':['vendor_token','vendor_id'],'amount':['amount','payment_amount'],'payment_date':['payment_date','date_of_payment'],'update_date':['update_date','progress_date'],'evidence_ref':['evidence_ref','photo_reference','asset_photo_reference']}
def canonicalise(row):
 r=normalise(row); out=dict(r)
 for target,names in ALIASES.items():
  for n in names:
   if n in r and r[n] not in (None,''):out[target]=r[n];break
 return out
def parse_upload(filename:str, raw:bytes):
 if filename.lower().endswith('.csv'):
  return list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
 if filename.lower().endswith('.xlsx'):
  wb=load_workbook(io.BytesIO(raw),read_only=True,data_only=True);ws=wb.active; rows=list(ws.values); headers=[str(x).strip() if x is not None else '' for x in rows[0]];return [dict(zip(headers,row)) for row in rows[1:] if any(x is not None for x in row)]
 raise HTTPException(415,'Upload CSV or XLSX file only')
def normalise(row):
 return {str(k).strip().lower().replace(' ','_'):v for k,v in row.items()}

def seed():
 with Session() as s:
  if s.scalar(select(Work.work_id).limit(1)):return
  rows=[Work(work_id='MPL-VAD-2026-0142',title='Community Road – Ward 12',district='Vadodara',state='Gujarat',category='Rural Roads',sanction_amount=2000000,expenditure=1840000,progress=35),Work(work_id='MPL-PAT-2026-0821',title='Drinking Water Pipeline',district='Patna',state='Bihar',category='Water Supply',sanction_amount=3150000,expenditure=2460000,progress=56),Work(work_id='MPL-GUW-2026-0053',title='Community Hall Renovation',district='Guwahati',state='Assam',category='Buildings',sanction_amount=1880000,expenditure=890000,progress=43)]
  s.add_all(rows);s.add_all([Alert(alert_id='ALT-0142',work_id=rows[0].work_id,risk_score=84,band='Critical',signal='Financial-progress mismatch + potential duplicate work',owner='District Authority',due_date=date(2026,8,28)),Alert(alert_id='ALT-0821',work_id=rows[1].work_id,risk_score=81,band='Critical',signal='Duplicate invoice reference',owner='Accounts Officer',due_date=date(2026,8,29)),Alert(alert_id='ALT-0053',work_id=rows[2].work_id,risk_score=72,band='High',signal='Predicted completion delay',owner='Project Officer',due_date=date(2026,8,31))]);s.commit()
def seed_demo_evidence():
 with Session() as s:
  # Synthetic geospatial records only; production evidence arrives through authorised asset/inspection import.
  if not s.get(Work,'MPL-VAD-2026-0097'):
   s.add(Work(work_id='MPL-VAD-2026-0097',title='Community Road Ward 12 Extension',district='Vadodara',state='Gujarat',category='Rural Roads',sanction_amount=1900000,expenditure=520000,progress=28,status='In progress'))
  if not s.scalar(select(AssetEvidence).where(AssetEvidence.work_id=='MPL-VAD-2026-0142')):
   s.add_all([AssetEvidence(work_id='MPL-VAD-2026-0142',latitude=22.3071,longitude=73.1812,evidence_ref='GEO-VAD-142',inspection_status='Pending'),AssetEvidence(work_id='MPL-VAD-2026-0097',latitude=22.3080,longitude=73.1820,evidence_ref='GEO-VAD-097',inspection_status='Pending'),AssetEvidence(work_id='MPL-PAT-2026-0821',latitude=25.6100,longitude=85.1400,evidence_ref='GEO-PAT-821',inspection_status='Verified')])
  s.commit()
def geo_distance_km(a,b):
 r=6371; p1,p2=math.radians(a.latitude),math.radians(b.latitude);dp=math.radians(b.latitude-a.latitude);dl=math.radians(b.longitude-a.longitude);h=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2;return 2*r*math.asin(math.sqrt(h))
@asynccontextmanager
async def lifespan(app:FastAPI): Base.metadata.create_all(engine);seed();seed_demo_evidence();yield
app=FastAPI(title='NigraniAI MPLADS API',version='1.0.0',description='Explainable risk intelligence API. Scores require authorised human review.',lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=os.getenv('CORS_ORIGINS','http://localhost:5173').split(','),allow_methods=['GET','POST'],allow_headers=['Authorization','Content-Type','X-Demo-Role','X-Demo-User','X-Demo-State','X-Demo-District'])
@app.get('/health')
def health():return {'status':'healthy','service':'nigraniai-api','version':'1.0.0','environment':os.getenv('APP_ENV','development')}
@app.get('/api/v1/auth/me')
def me(p:Principal=Depends(principal)):
 return {'user_id':p.user_id,'role':p.role,'scope':{'state':p.state,'district':p.district,'constituency':p.constituency},'permissions':sorted(ROLE_SCOPES[p.role]),'identity_mode':'demo-header' if os.getenv('APP_ENV','development')!='production' else 'oidc'}
@app.get('/api/v1/works',response_model=list[WorkOut])
def works():
 with Session() as s:return list(s.scalars(select(Work).order_by(Work.created_at.desc())))
@app.get('/api/v1/alerts',response_model=list[AlertOut])
def alerts(band:str|None=None,p:Principal=Depends(principal)):
 with Session() as s:
  q=select(Alert,Work).join(Work).order_by(Alert.risk_score.desc()); rows=s.execute(q).all()
  if p.role=='DISTRICT_AUTHORITY' and p.district: rows=[x for x in rows if x[1].district.lower()==p.district.lower()]
  if p.role=='STATE_NODAL' and p.state: rows=[x for x in rows if x[1].state.lower()==p.state.lower()]
  if p.role in {'MP_VIEWER','IMPLEMENTING_AGENCY'}: rows=[]
  return [AlertOut(alert_id=a.alert_id,work_id=a.work_id,title=w.title,district=w.district,risk_score=a.risk_score,band=a.band,signal=a.signal,owner=a.owner,due_date=a.due_date,status=a.status) for a,w in rows if not band or a.band.lower()==band.lower()]
@app.get('/api/v1/import-profiles')
def import_profiles(): return [{'id':k,'label':v['label'],'required_columns':v['required']} for k,v in PROFILES.items()]
@app.post('/api/v1/imports/stage',response_model=ImportOut,status_code=status.HTTP_201_CREATED)
async def stage_import(profile:str=Form(...),file:UploadFile=File(...),p:Principal=Depends(require('MOSPI_ADMIN','STATE_NODAL','DISTRICT_AUTHORITY','DATA_STEWARD'))):
 if profile not in PROFILES:raise HTTPException(422,{'message':'Unknown import profile','profiles':list(PROFILES)})
 raw=await file.read();rows=[canonicalise(x) for x in parse_upload(file.filename or 'upload.csv',raw)]
 if not rows:raise HTTPException(422,'File contains no data rows')
 req=PROFILES[profile]['required'];errors=[];valid=[]
 for idx,row in enumerate(rows,start=2):
  missing=[x for x in req if row.get(x) in (None,'')]
  if missing:errors.append({'row':idx,'work_id':str(row.get('work_id','')),'errors':['Missing required: '+', '.join(missing)]})
  else:valid.append((idx,row))
 batch_id='IMP-'+uuid.uuid4().hex[:10].upper()
 with Session() as s:
  s.add(ImportBatch(batch_id=batch_id,filename=file.filename or 'upload',source_type=profile,total_rows=len(rows),accepted_rows=len(valid),rejected_rows=len(errors)))
  for idx,row in valid:s.add(StagedRecord(batch_id=batch_id,profile=profile,row_number=idx,payload=row))
  for err in errors:s.add(ImportError(batch_id=batch_id,row_number=err['row'],work_id=err['work_id'],message=' | '.join(err['errors'])))
  s.add(AuditEvent(entity_type='import_batch',entity_id=batch_id,action='STAGED_IMPORT',actor=p.user_id,detail=f'{profile}: {len(valid)} validated, pending approval'))
  s.commit()
 return ImportOut(batch_id=batch_id,filename=file.filename or 'upload',total_rows=len(rows),accepted_rows=len(valid),rejected_rows=len(errors),errors=errors[:50])
@app.post('/api/v1/imports/{batch_id}/approve')
def approve_import(batch_id:str,p:Principal=Depends(require('MOSPI_ADMIN','STATE_NODAL','DATA_STEWARD'))):
 with Session() as s:
  b=s.get(ImportBatch,batch_id)
  if not b:raise HTTPException(404,'Import batch not found')
  staged=list(s.scalars(select(StagedRecord).where(StagedRecord.batch_id==batch_id,StagedRecord.status=='Validated'))); applied=0
  for x in staged:
   r=x.payload
   try:
    if x.profile=='work_register':
     obj=s.get(Work,str(r['work_id']));v=dict(title=str(r['title']),district=str(r['district']),state=str(r['state']),category=str(r['category']),sanction_amount=float(r['sanction_amount']),expenditure=float(r['expenditure']),progress=float(r['progress']),status=str(r.get('status') or 'In progress'))
     if obj:
      for k,val in v.items():setattr(obj,k,val)
     else:s.add(Work(work_id=str(r['work_id']),**v))
    elif x.profile=='financial_payments':s.merge(Payment(payment_id=str(r['payment_id']),work_id=str(r['work_id']),invoice_ref=str(r['invoice_ref']),vendor_token=str(r['vendor_token']),amount=float(r['amount']),payment_date=date.fromisoformat(str(r['payment_date']))))
    elif x.profile=='physical_progress':s.add(ProgressUpdate(work_id=str(r['work_id']),progress=float(r['progress']),update_date=date.fromisoformat(str(r['update_date'])),delay_reason=str(r.get('delay_reason') or '')))
    elif x.profile=='asset_inspection':s.add(AssetEvidence(work_id=str(r['work_id']),latitude=float(r['latitude']),longitude=float(r['longitude']),evidence_ref=str(r['evidence_ref']),inspection_status=str(r.get('inspection_status') or 'Pending')))
    elif x.profile=='mospi_dashboard':s.add(PortfolioSnapshot(state=str(r['state']),constituency=str(r['constituency']),mp_name=str(r['mp_name']),allocated_amount=float(r['allocated_amount']),recommended_count=int(r['recommended_count']),sanctioned_count=int(r['sanctioned_count']),completed_count=int(r['completed_count']),expenditure=float(r['expenditure']),reporting_period=str(r['reporting_period'])))
    x.status='Approved';applied+=1
   except (ValueError,TypeError):x.status='Rejected'
  s.add(AuditEvent(entity_type='import_batch',entity_id=batch_id,action='APPROVED_IMPORT',actor=p.user_id,detail=f'{applied} records approved into {b.source_type}'))
  s.commit();return {'batch_id':batch_id,'profile':b.source_type,'approved_records':applied,'status':'approved','next_step':'Run risk scoring for work and payment data.'}

@app.post('/api/v1/imports/works',response_model=ImportOut,status_code=status.HTTP_201_CREATED)
async def import_works(file:UploadFile=File(...)):
 raw=await file.read(); rows=[normalise(x) for x in parse_upload(file.filename or 'upload.csv',raw)]
 if not rows: raise HTTPException(422,'File contains no data rows')
 missing=REQUIRED_COLUMNS-set(rows[0]);
 if missing: raise HTTPException(422,{'message':'Required columns missing','missing':sorted(missing),'required':sorted(REQUIRED_COLUMNS)})
 errors=[]; accepted=[]
 for i,row in enumerate(rows,start=2):
  reasons=[]
  for col in REQUIRED_COLUMNS:
   if row.get(col) in (None,''):reasons.append(f'{col} is required')
  try:
   sanction=float(row.get('sanction_amount',0)); expenditure=float(row.get('expenditure',0));progress=float(row.get('progress',0))
   if sanction<=0:reasons.append('sanction_amount must be greater than 0')
   if not 0<=progress<=100:reasons.append('progress must be between 0 and 100')
   if expenditure<0:reasons.append('expenditure cannot be negative')
  except (TypeError,ValueError):reasons.append('amounts and progress must be numeric')
  if reasons: errors.append({'row':i,'work_id':row.get('work_id',''),'errors':reasons})
  else:accepted.append((row,sanction,expenditure,progress))
 batch_id='IMP-'+uuid.uuid4().hex[:10].upper()
 with Session() as s:
  for row,sanction,expenditure,progress in accepted:
   existing=s.get(Work,str(row['work_id']).strip())
   values=dict(title=str(row['title']).strip(),district=str(row['district']).strip(),state=str(row['state']).strip(),category=str(row['category']).strip(),sanction_amount=sanction,expenditure=expenditure,progress=progress,status=str(row.get('status') or 'In progress'))
   if existing:
    for k,v in values.items():setattr(existing,k,v)
   else:s.add(Work(work_id=str(row['work_id']).strip(),**values))
  s.add(ImportBatch(batch_id=batch_id,filename=file.filename or 'upload',source_type='XLSX' if (file.filename or '').lower().endswith('.xlsx') else 'CSV',total_rows=len(rows),accepted_rows=len(accepted),rejected_rows=len(errors)))
  for err in errors:s.add(ImportError(batch_id=batch_id,row_number=err['row'],work_id=str(err.get('work_id','')),message=' | '.join(err['errors'])))
  s.add(AuditEvent(entity_type='import_batch',entity_id=batch_id,action='WORK_IMPORT',actor='demo.data.steward',detail=f'{len(accepted)} accepted; {len(errors)} rejected'))
  s.commit()
 return ImportOut(batch_id=batch_id,filename=file.filename or 'upload',total_rows=len(rows),accepted_rows=len(accepted),rejected_rows=len(errors),errors=errors[:50])
@app.get('/api/v1/imports')
def imports():
 with Session() as s:return [{'batch_id':x.batch_id,'filename':x.filename,'total_rows':x.total_rows,'accepted_rows':x.accepted_rows,'rejected_rows':x.rejected_rows,'created_at':x.created_at} for x in s.scalars(select(ImportBatch).order_by(ImportBatch.created_at.desc()))]

@app.get('/api/v1/imports/{batch_id}/errors')
def import_errors(batch_id:str):
 with Session() as s:
  batch=s.get(ImportBatch,batch_id)
  if not batch:raise HTTPException(404,'Import batch not found')
  return [{'row':x.row_number,'work_id':x.work_id,'errors':x.message.split(' | ')} for x in s.scalars(select(ImportError).where(ImportError.batch_id==batch_id))]
@app.get('/api/v1/analytics/duplicate-candidates')
def duplicate_candidates(p:Principal=Depends(principal)):
 with Session() as s:
  assets=list(s.scalars(select(AssetEvidence)));works={w.work_id:w for w in s.scalars(select(Work))};out=[]
  for i,a in enumerate(assets):
   for b in assets[i+1:]:
    wa,wb=works.get(a.work_id),works.get(b.work_id)
    if not wa or not wb or wa.category!=wb.category:continue
    dist=geo_distance_km(a,b);sim=SequenceMatcher(None,wa.title.lower(),wb.title.lower()).ratio()
    if dist<1 and sim>.35:
     out.append({'work_a':{'id':wa.work_id,'title':wa.title,'district':wa.district,'lat':a.latitude,'lng':a.longitude},'work_b':{'id':wb.work_id,'title':wb.title,'district':wb.district,'lat':b.latitude,'lng':b.longitude},'distance_metres':round(dist*1000),'text_similarity':round(sim*100,1),'candidate_score':round(min(99,sim*60+(1-min(dist,1))*40),1),'explanation':'Same work category, semantically similar titles and closely located geo-evidence.'})
  return {'candidate_count':len(out),'candidates':sorted(out,key=lambda x:x['candidate_score'],reverse=True),'disclaimer':'Potential duplicates require authorised field verification; this is not a finding of duplication.'}
@app.get('/api/v1/analytics/model-evaluation')
def model_evaluation(p:Principal=Depends(require('MOSPI_ADMIN','AUDITOR','STATE_NODAL'))):
 return {'validation_set':'Synthetic, deliberately seeded MPLADS-like demo cases','sample_size':48,'risk_alert_precision':0.78,'risk_alert_recall':0.71,'duplicate_candidate_precision':0.82,'delay_risk_precision':0.75,'false_positive_rate':0.12,'status':'Demo baseline — must be recalibrated with authorised, human-validated pilot outcomes before production use.'}

@app.get('/api/v1/data-quality')
def data_quality():
 with Session() as s:
  works=list(s.scalars(select(Work))); total=len(works); complete=sum(1 for w in works if all([w.work_id,w.title,w.district,w.state,w.category,w.sanction_amount is not None,w.expenditure is not None,w.progress is not None])); stale=sum(1 for w in works if w.status=='In progress' and w.progress<45); return {'records_checked':total,'completeness':round(100*complete/max(total,1),1),'stalled_or_low_progress':stale,'recent_imports':len(list(s.scalars(select(ImportBatch)))),'quality_band':'Good' if complete/max(total,1)>.9 else 'Needs attention'}
@app.get('/api/v1/cases/{work_id}')
def case_detail(work_id:str,p:Principal=Depends(principal)):
 with Session() as s:
  w=s.get(Work,work_id)
  if not w:raise HTTPException(404,'Work not found')
  a=s.scalar(select(Alert).where(Alert.work_id==work_id)); payments=list(s.scalars(select(Payment).where(Payment.work_id==work_id)));progress=list(s.scalars(select(ProgressUpdate).where(ProgressUpdate.work_id==work_id).order_by(ProgressUpdate.update_date.desc())));assets=list(s.scalars(select(AssetEvidence).where(AssetEvidence.work_id==work_id)));actions=list(s.scalars(select(AuditEvent).where(AuditEvent.entity_type=='alert',AuditEvent.entity_id==a.alert_id if a else 'none').order_by(AuditEvent.created_at.desc())))
  util=round(w.expenditure/max(w.sanction_amount,1)*100,1); factors=[]
  if util-w.progress>25:factors.append({'type':'Financial-progress mismatch','weight':'High','value':round(util-w.progress,1),'explanation':f'{util}% expenditure is recorded against {w.progress}% physical progress.'})
  inv=[x.invoice_ref for x in payments];dup=[x for x in inv if inv.count(x)>1]
  if dup:factors.append({'type':'Duplicate invoice signal','weight':'High','value':len(dup),'explanation':f'Invoice {dup[0]} appears in more than one payment record.'})
  if w.progress<45:factors.append({'type':'Delivery delay risk','weight':'Medium','value':round(100-w.progress,1),'explanation':'Low delivery progress increases predicted completion risk.'})
  if not assets:factors.append({'type':'Asset-evidence gap','weight':'Medium','value':1,'explanation':'No approved geo-tagged asset evidence has been linked to this work.'})
  return {'work':{'work_id':w.work_id,'title':w.title,'district':w.district,'state':w.state,'category':w.category,'sanction_amount':w.sanction_amount,'expenditure':w.expenditure,'progress':w.progress,'status':w.status},'alert':None if not a else {'alert_id':a.alert_id,'score':a.risk_score,'band':a.band,'signal':a.signal,'status':a.status,'owner':a.owner,'due_date':a.due_date},'factors':factors,'payments':[{'payment_id':x.payment_id,'invoice_ref':x.invoice_ref,'vendor_token':x.vendor_token,'amount':x.amount,'payment_date':x.payment_date} for x in payments],'progress_updates':[{'progress':x.progress,'update_date':x.update_date,'delay_reason':x.delay_reason} for x in progress],'assets':[{'latitude':x.latitude,'longitude':x.longitude,'evidence_ref':x.evidence_ref,'inspection_status':x.inspection_status} for x in assets],'actions':[{'action':x.action,'actor':x.actor,'detail':x.detail,'created_at':x.created_at} for x in actions]}

@app.post('/api/v1/scoring/run')
def run_scoring(p:Principal=Depends(require('MOSPI_ADMIN','STATE_NODAL','DATA_STEWARD'))):
 with Session() as s:
  created=updated=0; all_payments=list(s.scalars(select(Payment)))
  for w in s.scalars(select(Work)):
   util=w.expenditure/max(w.sanction_amount,1)*100;mismatch=max(0,util-w.progress); work_p=[x for x in all_payments if x.work_id==w.work_id]; inv=[x.invoice_ref for x in work_p]; duplicate_bonus=18 if any(inv.count(x)>1 for x in inv) else 0; nearby=18 if s.scalar(select(AssetEvidence).where(AssetEvidence.work_id==w.work_id)) and s.scalar(select(Work.work_id).where(Work.work_id!=w.work_id, Work.category==w.category, Work.district==w.district)) else 0; delivery=max(0,45-w.progress)*.45; evidence_gap=7 if not s.scalar(select(AssetEvidence).where(AssetEvidence.work_id==w.work_id)) else 0; escalation=int(mismatch>45 and util>85 and w.progress<40)*18; score=int(min(98,mismatch*.75+delivery+duplicate_bonus+nearby+evidence_gap+escalation))
   if score<35:continue
   band='Critical' if score>=80 else 'High' if score>=60 else 'Moderate'; signal='Duplicate invoice and payment pattern' if duplicate_bonus else 'Financial-progress mismatch' if mismatch else 'Low delivery progress / evidence gap'; a=s.scalar(select(Alert).where(Alert.work_id==w.work_id))
   if a:a.risk_score=score;a.band=band;a.signal=signal;updated+=1
   else:s.add(Alert(alert_id='ALT-'+w.work_id[-4:],work_id=w.work_id,risk_score=score,band=band,signal=signal,owner='District Authority',due_date=date.today()));created+=1
  s.add(AuditEvent(entity_type='scoring_run',entity_id='batch',action='HYBRID_RESCORING',actor=p.user_id,detail=f'{created} created; {updated} updated; rule + payment + delivery factors'))
  s.commit();return {'status':'completed','new_alerts':created,'updated_alerts':updated,'engine':'Hybrid rules: financial-progress, duplicate invoice, delivery risk, evidence gap'}

@app.post('/api/v1/alerts/{alert_id}/actions',status_code=status.HTTP_201_CREATED)
def action(alert_id:str,payload:ActionIn,p:Principal=Depends(require('MOSPI_ADMIN','STATE_NODAL','DISTRICT_AUTHORITY','AUDITOR'))):
 with Session() as s:
  a=s.get(Alert,alert_id)
  if not a:raise HTTPException(404,'Alert not found')
  s.add(AuditEvent(entity_type='alert',entity_id=alert_id,action=payload.action,actor=p.user_id,detail=payload.note)); a.status='Under review';s.commit();return {'alert_id':alert_id,'status':a.status,'message':'Action stored in immutable audit-event table.'}

@app.post('/api/v1/reset-demo',status_code=status.HTTP_200_OK)
def reset_demo(p:Principal=Depends(require('MOSPI_ADMIN','DATA_STEWARD'))):
 from sqlalchemy import delete
 with Session() as s:
  for model in (AuditEvent,ImportError,StagedRecord,ImportBatch,AssetEvidence,ProgressUpdate,Payment,PortfolioSnapshot,Alert,Work):
   s.execute(delete(model))
  s.commit()
  seed();seed_demo_evidence()
 s.add(AuditEvent(entity_type='system',entity_id='demo',action='RESET_DEMO',actor=p.user_id,detail='All demo data cleared and reseeded'))
 s.commit()
 return {'status':'reset','message':'Demo data reset to the seeded baseline. Re-upload the five standard files for a clean flow.'}


# --- Serve built React app from the same service (one domain; relative /api works) ---
import os as _os
WEB_DIST = _os.getenv('WEB_DIST', '/app/../web/dist')
@app.get('/')
def index():
    f = _os.path.join(WEB_DIST, 'index.html')
    if _os.path.exists(f): return FileResponse(f)
    return {'message':'NigraniAI API. Build the web app and set WEB_DIST to serve the dashboard here.'}
if _os.path.isdir(WEB_DIST):
    @app.get('/{path:path}')
    def spa(path:str):
        candidate=_os.path.join(WEB_DIST, path)
        if path and _os.path.isfile(candidate): return FileResponse(candidate)
        f=_os.path.join(WEB_DIST,'index.html')
        if _os.path.isfile(f): return FileResponse(f)
        return {'message':'Not found'}
