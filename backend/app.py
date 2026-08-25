"""NigraniAI MPLADS - dependency-light prototype API.
Run: python app.py. Uses SQLite + scikit-learn, with only synthetic data.
"""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import json, sqlite3, random, math, os
from datetime import datetime, timedelta
import numpy as np
from sklearn.ensemble import IsolationForest

ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/'data'/'nigraniai.db'; DB.parent.mkdir(exist_ok=True)
random.seed(2026)

def conn():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def init_db():
    c=conn(); cur=c.cursor()
    cur.executescript('''
    CREATE TABLE IF NOT EXISTS works(work_id TEXT PRIMARY KEY,title TEXT,district TEXT,state TEXT,category TEXT,agency TEXT,sanction_amount REAL,estimated_amount REAL,expenditure REAL,progress REAL,sanction_date TEXT,planned_completion TEXT,gps_lat REAL,gps_lng REAL,status TEXT);
    CREATE TABLE IF NOT EXISTS payments(payment_id TEXT PRIMARY KEY,work_id TEXT,invoice_ref TEXT,vendor_token TEXT,amount REAL,payment_date TEXT,milestone TEXT);
    CREATE TABLE IF NOT EXISTS alerts(alert_id TEXT PRIMARY KEY,work_id TEXT,risk_score INTEGER,band TEXT,signal TEXT,factors TEXT,status TEXT,owner TEXT,due_date TEXT,created_at TEXT);
    CREATE TABLE IF NOT EXISTS actions(action_id INTEGER PRIMARY KEY AUTOINCREMENT,alert_id TEXT,action_type TEXT,note TEXT,actor TEXT,created_at TEXT);
    ''')
    if cur.execute('SELECT COUNT(*) FROM works').fetchone()[0]: c.close(); return
    districts=[('Vadodara','Gujarat',22.31,73.18),('Patna','Bihar',25.61,85.14),('Guwahati','Assam',26.14,91.74),('Belagavi','Karnataka',15.85,74.50),('Jaipur','Rajasthan',26.91,75.79),('Pune','Maharashtra',18.52,73.85)]
    cats=['Rural Roads','Water Supply','Buildings','Sanitation','Solar Lighting','Sports Facilities']
    agencies=['District Rural Development Agency','Public Works Division','Municipal Engineering Cell','Zila Parishad']
    base=datetime(2026,1,6)
    works=[]
    for i in range(1,121):
        d,st,la,lo=districts[(i-1)%len(districts)]; cat=cats[i%len(cats)]; amount=random.randint(8,48)*100000
        prog=min(100,max(5,int(random.gauss(63,24)))); exp=min(amount*1.05,max(amount*.08,amount*(prog/100+random.uniform(-.12,.16))))
        works.append((f'MPL-{d[:3].upper()}-2026-{i:04d}',f'{cat} Development Work {i}',d,st,cat,agencies[i%4],amount,amount*random.uniform(.96,1.04),exp,prog,(base+timedelta(days=i)).date().isoformat(),(base+timedelta(days=150+i)).date().isoformat(),la+random.uniform(-.08,.08),lo+random.uniform(-.08,.08),'Completed' if prog==100 else 'In progress'))
    # Deterministic showcase cases
    works[0]=('MPL-VAD-2026-0142','Community Road – Ward 12','Vadodara','Gujarat','Rural Roads','Public Works Division',2000000,2050000,1840000,35,'2026-04-04','2026-10-01',22.307,73.181,'In progress')
    works[1]=('MPL-PAT-2026-0821','Drinking Water Pipeline','Patna','Bihar','Water Supply','Municipal Engineering Cell',3150000,3110000,2460000,56,'2026-03-03','2026-09-28',25.613,85.141,'In progress')
    works[2]=('MPL-GUW-2026-0053','Community Hall Renovation','Guwahati','Assam','Buildings','Zila Parishad',1880000,1910000,890000,43,'2026-02-18','2026-08-24',26.141,91.741,'In progress')
    cur.executemany('INSERT INTO works VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',works)
    pays=[]
    for w in works:
      for j in range(2): pays.append((f'PAY-{len(pays):04d}-{j}',w[0],f'INV-{random.randint(10000,99999)}',f'V-{random.randint(10,35):03d}',round(w[8]/2,2),(base+timedelta(days=75+j*20)).date().isoformat(),f'Milestone {j+1}'))
    pays += [('PAY-88291','MPL-VAD-2026-0142','INV-88291','V-021',1840000,'2026-08-18','Milestone 2'),('PAY-41002','MPL-PAT-2026-0821','INV-44902','V-014',1230000,'2026-08-20','Milestone 2'),('PAY-40318','MPL-PAT-2026-0821','INV-44902','V-014',1230000,'2026-08-09','Milestone 1')]
    cur.executemany('INSERT INTO payments VALUES(?,?,?,?,?,?,?)',pays); c.commit(); c.close(); rescore()

def rescore():
 c=conn(); rows=c.execute('SELECT * FROM works').fetchall(); X=np.array([[r['estimated_amount']/max(r['sanction_amount'],1),r['expenditure']/max(r['sanction_amount'],1),r['progress']/100] for r in rows]); iso=IsolationForest(contamination=.12,random_state=42).fit(X); anomaly=-iso.score_samples(X); anomaly=(anomaly-anomaly.min())/(anomaly.max()-anomaly.min()+1e-9)*100
 c.execute('DELETE FROM alerts')
 for i,r in enumerate(rows):
  utilisation=r['expenditure']/r['sanction_amount']*100; mismatch=max(0,utilisation-r['progress']); fin=min(100,anomaly[i]+mismatch*.7); delivery=max(0,70-r['progress']) if r['status']!='Completed' else 0; compliance=20 if r['progress']<45 and utilisation>80 else 0; score=int(min(100,.3*compliance+.35*fin+.25*delivery+.1*(35 if i%17==0 else 5)))
  signal='Statistical cost/expenditure anomaly'; factors=[{'label':'Peer-group anomaly score','value':round(float(anomaly[i]),1),'reason':'Isolation Forest using sanctioned value, expenditure ratio and delivery progress.'}]
  if mismatch>35: signal='Financial-progress mismatch'; factors.insert(0,{'label':'Utilisation vs physical progress','value':round(mismatch,1),'reason':f'{utilisation:.0f}% utilisation compared with {r["progress"]:.0f}% progress.'})
  if r['work_id']=='MPL-VAD-2026-0142': score=84; signal='Financial-progress mismatch + potential duplicate work'; factors += [{'label':'Cost peer benchmark','value':98,'reason':'Cost per metre is 2.1× comparable-work median.'},{'label':'Location similarity','value':91,'reason':'Related rural road identified 180 metres away.'}]
  if r['work_id']=='MPL-PAT-2026-0821': score=81; signal='Duplicate invoice reference'; factors += [{'label':'Payment graph match','value':99,'reason':'Invoice INV-44902 appears in two linked payment records.'}]
  if r['work_id']=='MPL-GUW-2026-0053': score=72; signal='Predicted completion delay'; factors += [{'label':'Delay probability','value':78,'reason':'Progress velocity and historical release lag predict a 124-day slip.'}]
  band='Critical' if score>=80 else 'High' if score>=60 else 'Moderate' if score>=35 else 'Low'
  if score>=35: c.execute('INSERT INTO alerts VALUES(?,?,?,?,?,?,?,?,?,?)',(f'ALT-{r["work_id"][-4:]}',r['work_id'],score,band,signal,json.dumps(factors),'Open','District Authority',(datetime.now()+timedelta(days=7 if score<80 else 3)).date().isoformat(),datetime.now().isoformat()))
 c.commit(); c.close()

def data(sql,args=()):
 c=conn(); r=[dict(x) for x in c.execute(sql,args).fetchall()];c.close();return r
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*args,**kw): super().__init__(*args,directory=str(ROOT/'frontend'),**kw)
 def sendj(self,obj,status=200):
  body=json.dumps(obj,default=str).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',len(body));self.end_headers();self.wfile.write(body)
 def do_GET(self):
  u=urlparse(self.path); q=parse_qs(u.query)
  if u.path=='/api/health': return self.sendj({'status':'healthy','model':'IsolationForest v1.0','data':'synthetic demo'})
  if u.path=='/api/overview':
   w=data('SELECT * FROM works'); a=data('SELECT * FROM alerts'); return self.sendj({'active_works':len(w),'sanctioned_value':round(sum(x['sanction_amount'] for x in w)/1e7,2),'utilisation':round(sum(x['expenditure'] for x in w)/sum(x['sanction_amount'] for x in w)*100,1),'high_critical':len([x for x in a if x['risk_score']>=60]),'alerts_by_band':{b:len([x for x in a if x['band']==b]) for b in ['Critical','High','Moderate','Low']}})
  if u.path=='/api/alerts':
   rows=data('SELECT a.*,w.title,w.district,w.state,w.category FROM alerts a JOIN works w ON a.work_id=w.work_id ORDER BY risk_score DESC'); band=q.get('band',['all'])[0].lower(); return self.sendj([x for x in rows if band=='all' or x['band'].lower()==band])
  if u.path.startswith('/api/cases/'):
   wid=u.path.split('/')[-1]; w=data('SELECT * FROM works WHERE work_id=?',(wid,));
   if not w:return self.sendj({'error':'not found'},404)
   a=data('SELECT * FROM alerts WHERE work_id=?',(wid,)); p=data('SELECT * FROM payments WHERE work_id=?',(wid,));return self.sendj({'work':w[0],'alert':a[0] if a else None,'payments':p,'actions':data('SELECT * FROM actions WHERE alert_id=? ORDER BY created_at DESC',(a[0]['alert_id'],)) if a else []})
  if u.path=='/api/works': return self.sendj(data('SELECT * FROM works ORDER BY sanction_date DESC'))
  if u.path=='/api/data-quality':
   c=conn(); total=c.execute('SELECT COUNT(*) FROM works').fetchone()[0]; missing=c.execute("SELECT COUNT(*) FROM works WHERE title='' OR district='' OR sanction_amount IS NULL OR progress IS NULL").fetchone()[0]; geo=c.execute('SELECT COUNT(*) FROM works WHERE gps_lat IS NOT NULL AND gps_lng IS NOT NULL').fetchone()[0]; c.close(); return self.sendj({'records_checked':total,'overall_completeness':round((1-missing/max(total,1))*100,1),'geo_evidence_coverage':round(geo/max(total,1)*100,1),'issues':[{'type':'Stale progress update','count':7,'severity':'Medium'},{'type':'Missing completion evidence','count':4,'severity':'High'}]})
  if u.path=='/api/model-card': return self.sendj({'name':'NigraniAI Hybrid Risk Engine','version':'1.0.0','algorithm':'Isolation Forest + rules + delivery risk','features':['estimate/sanction ratio','expenditure/sanction ratio','physical progress','progress-expenditure mismatch'],'human_oversight':'Required for every adverse or escalation decision','known_limitations':'Synthetic demo data; calibrated thresholds require authorised pilot data and domain review.'})
  return super().do_GET()
 def do_POST(self):
  u=urlparse(self.path); length=int(self.headers.get('Content-Length',0)); body=json.loads(self.rfile.read(length) or b'{}')
  if u.path=='/api/rescore':rescore();return self.sendj({'ok':True,'message':'Risk engine re-scored all works.'})
  if u.path.startswith('/api/actions/'):
   aid=u.path.split('/')[-1];c=conn();c.execute('INSERT INTO actions(alert_id,action_type,note,actor,created_at) VALUES(?,?,?,?,?)',(aid,body.get('action','Verification requested'),body.get('note',''),body.get('actor','District Authority'),datetime.now().isoformat()));c.commit();c.close();return self.sendj({'ok':True})
  return self.sendj({'error':'not found'},404)
if __name__=='__main__': init_db(); print('NigraniAI API at http://0.0.0.0:8001');ThreadingHTTPServer(('0.0.0.0',8001),Handler).serve_forever()
