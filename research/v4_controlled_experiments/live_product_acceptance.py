"""Real HTTP/GPU acceptance harness. Execute inside the existing Colab runtime."""
import base64,csv,hashlib,io,json,os,time,zipfile,sys
from pathlib import Path
import requests
from PIL import Image,ImageOps,ImageDraw

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(path,value):
 path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(value,indent=2));tmp.replace(path)
def png(width=16,height=24,fmt='PNG'):
 b=io.BytesIO();Image.new('RGB',(width,height),'white').save(b,format=fmt);return b.getvalue()

def main(root,base):
 api='http://127.0.0.1:8000';auth={'Authorization':'Bearer '+os.environ['FF_SERVER_TOKEN']}
 out=root/'10_RUNS/live_product_acceptance_v4_5_2026_12_01';out.mkdir(exist_ok=True)
 health=requests.get(api+'/health',timeout=10).json()
 if health.get('worker_build')!='4.5.1':raise RuntimeError('Apply the verified 4.5.1 worker patch first')
 cases=json.loads((root/'10_RUNS/domain_acceptance_2026_12_01_v1/protocol.json').read_text())['cases']
 chosen=[dict(next(c for c in cases if c['case_id']==cid),category=category,tryon_mode=mode,person_age_group=age) for cid,category,mode,age in [
  ('DOMAIN_C005','girl_child','full_outfit','child'),('DOMAIN_C009','cross_age','upper_body','child'),
  ('DOMAIN_C013','cross_age','upper_body','adult'),('BRIDAL_001','wedding_lehenga','flared_lehenga','adult')]]
 cfg=dict(cases=chosen,worker_build=health['worker_build'],worker_core_sha256=health['worker_core_sha256'],gpu=health['gpu'],seed=42,model_id='fashn_vton_1_5',photo_type='model',runner_sha256=sha(__file__),inputs={str(c[k]):sha(c[k]) for c in chosen for k in ['person','garment']})
 pp=out/'api_protocol.json'
 if pp.exists() and json.loads(pp.read_text())!=cfg:raise ValueError('Frozen API acceptance protocol changed')
 if (out/'API_ACCEPTANCE_STATUS.json').exists():
  saved=json.loads((out/'api_results.json').read_text())
  if len(saved)!=4 or any(r['status']!='succeeded' or sha(out/(r['case_id']+'.png'))!=r['output_sha256'] or sha(out/(r['case_id']+'_evidence.zip'))!=r['evidence_sha256'] for r in saved):raise ValueError('Completed API evidence changed')
  print('Existing complete API acceptance verified; no generations repeated.',flush=True);return
 if (out/'receipts.json').exists() or (out/'api_results.json').exists():raise RuntimeError('Partial API acceptance exists. Inspect its job receipts and results before a new run; no evidence overwritten.')
 save(pp,cfg);sig=sha(pp);checks=[];probe=[];records=[]
 def check(name,res,expected):
  r=dict(test=name,expected=expected,actual=res.status_code,passed=res.status_code==expected);checks.append(r);save(out/'api_contract_checks.json',checks);print(r,flush=True)
  if not r['passed']:raise RuntimeError(name+': '+res.text[:300])
 def parts(person=None,garment=None):return {'person_image':('p.png',person if person is not None else png(),'image/png'),'garment_image':('g.png',garment if garment is not None else png(),'image/png')}
 check('anonymous refused',requests.get(api+'/auth/verify',timeout=10),401)
 check('wrong token refused',requests.get(api+'/auth/verify',headers={'Authorization':'Bearer wrong'},timeout=10),401)
 check('authenticated',requests.get(api+'/auth/verify',headers=auth,timeout=10),200)
 check('unknown job',requests.get(api+'/jobs/not-present',headers=auth,timeout=10),404)
 check('unknown model',requests.post(api+'/jobs/vton',headers=auth,data={'model_id':'unknown'},files=parts(),timeout=10),400)
 check('child bridal outside contract',requests.post(api+'/jobs/vton',headers=auth,data={'model_id':'fashn_vton_1_5','category':'wedding_lehenga','tryon_mode':'flared_lehenga','person_age_group':'child'},files=parts(),timeout=10),400)
 check('empty image',requests.post(api+'/jobs/vton',headers=auth,files=parts(b''),timeout=10),400)
 check('corrupt image',requests.post(api+'/jobs/vton',headers=auth,files=parts(b'not image'),timeout=10),400)
 check('GIF unsupported',requests.post(api+'/jobs/vton',headers=auth,files=parts(png(fmt='GIF')),timeout=10),400)
 b=io.BytesIO();Image.new('RGB',(8,8),'red').save(b,format='WEBP',save_all=True,append_images=[Image.new('RGB',(8,8),'blue')],duration=100,loop=0)
 check('animated WebP refused',requests.post(api+'/jobs/vton',headers=auth,files=parts(b.getvalue()),timeout=10),400)
 check('byte limit',requests.post(api+'/jobs/vton',headers=auth,files=parts(b'x'*(10*1024*1024+1)),timeout=20),413)
 check('pixel limit',requests.post(api+'/jobs/vton',headers=auth,files=parts(png(4001,3000)),timeout=20),413)
 check('missing files',requests.post(api+'/jobs/vton',headers=auth,timeout=10),422)
 check('invalid seed',requests.post(api+'/jobs/vton',headers=auth,data={'seed':'invalid'},files=parts(),timeout=10),422)
 check('evidence auth',requests.get(api+'/evidence/'+'a'*32,timeout=10),401)
 check('unknown evidence',requests.get(api+'/evidence/invalid',headers=auth,timeout=10),404)
 check('browser CORS preflight',requests.options(api+'/jobs/vton',headers={'Origin':'https://fashionfit-pk.vercel.app','Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'authorization,content-type'},timeout=10),200)
 def submit(c):
  data={k:c[k] for k in ['category','tryon_mode','person_age_group']};data.update(model_id='fashn_vton_1_5',garment_photo_type='model',seed='42')
  return requests.post(api+'/jobs/vton',headers=auth,data=data,files=parts(Path(c['person']).read_bytes(),Path(c['garment']).read_bytes()),timeout=20)
 # Two real cases occupy capacity. A duplicate must share its original receipt;
 # a third distinct request must be refused without wasting another generation.
 first=submit(chosen[0]);check('first real job receipt',first,202);a=first.json()
 duplicate=submit(chosen[0]);check('duplicate receipt',duplicate,202)
 if duplicate.json()['job_id']!=a['job_id']:raise RuntimeError('Duplicate job was admitted')
 second=submit(chosen[1]);check('second real job receipt',second,202);b=second.json()
 check('third distinct job refused at capacity',submit(chosen[2]),429)
 receipts={chosen[0]['case_id']:a,chosen[1]['case_id']:b}
 save(out/'receipts.json',receipts)
 for c in chosen:
  cid=c['case_id']
  if cid not in receipts:
   r=submit(c);check('admitted '+cid,r,202);receipts[cid]=r.json();save(out/'receipts.json',receipts)
  receipt=receipts[cid];print('Waiting for real GPU result:',cid,receipt['job_id'],flush=True);deadline=time.monotonic()+2400
  while time.monotonic()<deadline:
   r=requests.get(api+'/jobs/'+receipt['job_id'],headers=auth,timeout=10);r.raise_for_status();job=r.json()
   t=time.perf_counter();h=requests.get(api+'/health',timeout=10);probe.append(dict(case_id=cid,status=h.status_code,latency_ms=round((time.perf_counter()-t)*1000,1)));save(out/'health_probes.json',probe)
   if job['status'] in ['completed','failed']:break
   time.sleep(5)
  else:raise RuntimeError('Job did not finish within acceptance budget')
  if job['status']=='failed':save(out/(cid+'_failure.json'),job);raise RuntimeError('Real GPU job failed: '+json.dumps(job))
  result=job['result'];raw=base64.b64decode(result['result_image'].split(',',1)[1]);output=out/(cid+'.png');output.write_bytes(raw)
  evidence=requests.get(api+result['evidence_download_path'],headers=auth,timeout=60);evidence.raise_for_status();archive=out/(cid+'_evidence.zip');archive.write_bytes(evidence.content)
  with zipfile.ZipFile(io.BytesIO(evidence.content)) as z:
   manifest=json.loads(z.read('manifest.json'))
   for name,digest in manifest['files'].items():
    if hashlib.sha256(z.read(name)).hexdigest()!=digest:raise ValueError('Archive hash differs')
   if z.read('output.png')!=raw:raise ValueError('Archive output differs from API result')
   if 'target_edit_mask.png' in z.namelist():raise ValueError('FASHN invented an external edit mask')
   for name,source in [('person_input.png',c['person']),('garment_input.png',c['garment'])]:
    with Image.open(source) as im:original=ImageOps.exif_transpose(im).convert('RGB')
    with Image.open(io.BytesIO(z.read(name))) as im:actual=im.convert('RGB')
    if original.size!=actual.size or original.tobytes()!=actual.tobytes():raise ValueError('Archived input pixels differ')
  row=dict(case_id=cid,scenario=c['scenario'],status='succeeded',protocol_sha256=sig,output_sha256=sha(output),evidence_sha256=sha(archive),seconds=result['seconds'],effective_settings=result['effective_inference_settings'],visual_quality_reviewed=False)
  records.append(row);save(out/'api_results.json',records)
  sheet=Image.new('RGB',(1200,650),'white');d=ImageDraw.Draw(sheet)
  for i,(label,path) in enumerate([('Donor',c['garment']),('Target',c['person']),('Live API '+cid,output)]):
   with Image.open(path) as im:im=ImageOps.contain(im.convert('RGB'),(390,600))
   sheet.paste(im,(400*i+(400-im.width)//2,35));d.text((400*i+6,8),label,fill='black')
  sheet.save(out/(cid+'_comparison.jpg'),quality=95);print('SAVED',cid,result['seconds'],flush=True)
 save(out/'API_ACCEPTANCE_STATUS.json',dict(real_cases=len(records),contracts_passed=len(checks),all_contracts_passed=all(r['passed'] for r in checks),evidence_verified=True,visual_quality_reviewed=False))
 print('REAL API ACCEPTANCE FINISHED:',out,flush=True)

if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
