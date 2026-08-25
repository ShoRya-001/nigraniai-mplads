"""Create deterministic MPLADS-like synthetic demo data. No real personal/scheme data.
Usage: python data/generate_sih_demo_data.py
Outputs CSV files ready for the five NigraniAI import profiles.
"""
import csv, random
from pathlib import Path
random.seed(2026); OUT=Path(__file__).parent/'sih_demo';OUT.mkdir(exist_ok=True)
def write(name,heads,rows):
 with (OUT/name).open('w',newline='',encoding='utf-8') as f:csv.writer(f).writerows([heads,*rows])
districts=[('Vadodara','Gujarat'),('Patna','Bihar'),('Guwahati','Assam'),('Belagavi','Karnataka'),('Jaipur','Rajasthan')];cats=['Rural Roads','Water Supply','Buildings','Sanitation','Solar Lighting']
works=[];payments=[];progress=[];assets=[]
for n in range(1,76):
 d,st=districts[n%len(districts)];cat=cats[n%len(cats)];wid=f'MPL-{d[:3].upper()}-2026-{n:04d}';sanction=random.randrange(8,42)*100000;p=random.randrange(22,100);exp=int(sanction*(p/100+random.uniform(-.11,.10)));works.append([wid,f'{cat} Community Asset {n}',d,st,cat,sanction,max(exp,50000),p,'Completed' if p>92 else 'In progress']);payments.append([f'PAY-{n:04d}',wid,f'INV-{n:05d}',f'VENDOR-{n%17:03d}',max(exp,50000),f'2026-0{(n%8)+1}-15']);progress.append([wid,p,f'2026-0{(n%8)+1}-20',''])
# Deliberately seeded, explainable cases for judges.
works[0]=['MPL-VAD-2026-0142','Community Road Ward 12','Vadodara','Gujarat','Rural Roads',2000000,1840000,35,'In progress']
works[1]=['MPL-VAD-2026-0097','Community Road Ward 12 Extension','Vadodara','Gujarat','Rural Roads',1900000,520000,28,'In progress']
works[2]=['MPL-PAT-2026-0821','Drinking Water Pipeline','Patna','Bihar','Water Supply',3150000,2460000,56,'In progress']
payments += [['PAY-DUP-01','MPL-PAT-2026-0821','INV-44902','VENDOR-014',1230000,'2026-08-09'],['PAY-DUP-02','MPL-PAT-2026-0821','INV-44902','VENDOR-014',1230000,'2026-08-20']]
assets += [['MPL-VAD-2026-0142',22.3071,73.1812,'GEO-VAD-142','Pending'],['MPL-VAD-2026-0097',22.3080,73.1820,'GEO-VAD-097','Pending'],['MPL-PAT-2026-0821',25.6100,85.1400,'GEO-PAT-821','Verified']]
write('work_register.csv',['work_id','title','district','state','category','sanction_amount','expenditure','progress','status'],works)
write('financial_payments.csv',['payment_id','work_id','invoice_ref','vendor_token','amount','payment_date'],payments)
write('physical_progress.csv',['work_id','progress','update_date','delay_reason'],progress)
write('asset_inspection.csv',['work_id','latitude','longitude','evidence_ref','inspection_status'],assets)
write('mospi_dashboard_portfolio.csv',['state','constituency','mp_name','allocated_amount','recommended_count','sanctioned_count','completed_count','expenditure','reporting_period'],[['Gujarat','Vadodara','Demo MP',500000000,180,140,96,320000000,'FY 2026-27'],['Bihar','Patna','Demo MP',500000000,165,122,71,278000000,'FY 2026-27']])
print('Created 5 profile-ready CSV files in',OUT)
