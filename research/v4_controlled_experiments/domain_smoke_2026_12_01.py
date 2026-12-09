"""Pinned FASHN eight-case prototype acceptance run; execute on Colab only."""
from pathlib import Path
import argparse,csv,gc,hashlib,json,io
from PIL import Image,ImageDraw,ImageOps
from controlled_mask_comparison import locked_output

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):
 with Path(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def js(p,obj):
 p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(obj,indent=2,sort_keys=True));tmp.replace(p)
def csvsave(p,rows):
 b=io.StringIO(newline='');w=csv.DictWriter(b,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows);tmp=p.with_suffix('.tmp');tmp.write_text(b.getvalue());tmp.replace(p)
def panel(path,c,output):
 im=Image.new('RGB',(1200,650),'white');d=ImageDraw.Draw(im)
 for n,(label,p) in enumerate([('Original donor',c['garment']),('Target before',c['person']),('Generated '+c['case_id'],output)]):
  with Image.open(p) as x:x=ImageOps.contain(x.convert('RGB'),(390,600))
  im.paste(x,(n*400+(400-x.width)//2,35));d.text((n*400+5,8),label,fill='black')
 im.save(path,quality=94)
def plan(root,data):
 inv={r['image_id']:r for r in read(root/'05_SPLITS/frozen.csv')};base=json.loads((root/'10_RUNS/benchmark_baseline_fashn_vton_1_5/protocol.json').read_text());cases={c['case_id']:c for c in base['cases']};rows=[]
 for cid in ['C001','C005','C009','C013']:
  c=cases[cid]
  for k in ['source_image_id','target_image_id']:
   r=inv[c[k]]
   if r['split']!='test' or sha(r['image_path'])!=base['inputs'][c[k]]['image']:raise ValueError('Frozen input drift')
  rows.append(dict(case_id='DOMAIN_'+cid,scenario=c['scenario'],person=inv[c['target_image_id']]['image_path'],garment=inv[c['source_image_id']]['image_path'],category='tops'))
 refs=json.loads((data/'bridal_manifest.json').read_text());paths=[data/r['path'] for r in refs]
 for p,r in zip(paths,refs):
  if sha(p)!=r['sha256']:raise ValueError('Bridal image changed')
 targets=[data/'recipients/target_pk51.png',data/'recipients/target_pk51.png',paths[1],paths[0]];donors=[paths[0],paths[1],paths[0],paths[1]]
 for n,(p,g) in enumerate(zip(targets,donors),1):rows.append(dict(case_id=f'BRIDAL_{n:03}',scenario='adult_full_lehenga_choli',person=str(p),garment=str(g),category='one-pieces'))
 return dict(study='domain_acceptance_2026_12_01_v1',cases=rows,seed=42,steps=30,guidance=1.5,segmentation_free=True,garment_photo_type='model',weights='7720683168567eb5a2a4c67f15116c6e29c83ded',inputs={p:sha(p) for c in rows for p in [c['person'],c['garment']]},bridal_designs=2,bridal_cases=4,limitations=['New bridal diagnostics are agent-inspected catalog inputs, not human-labelled ground truth.','Generic one-pieces inference is not a trained lehenga specialist.','Catalog subjects recur; no independent-person or physical-fit claim.','Donor dupatta transfer is not separately controlled or guaranteed.'])
@locked_output(2)
def run(root,data,out):
 import torch
 from fashionfit_v4.fashn import FashnVtonAdapter
 if not torch.cuda.is_available():raise RuntimeError('Colab GPU required')
 cfg=plan(root,data);out.mkdir(parents=True,exist_ok=True);proto=out/'protocol.json'
 if proto.exists() and json.loads(proto.read_text())!=cfg:raise ValueError('Protocol changed')
 js(proto,cfg);sig=sha(proto);rows=read(out/'outputs.csv') if (out/'outputs.csv').exists() else [];adapter=None
 try:
  for n,c in enumerate(cfg['cases'],1):
   cid=c['case_id'];op=out/(cid+'.png');meta=op.with_suffix('.json');prior=[r for r in rows if r['case_id']==cid]
   if prior and prior[0]['status']=='succeeded':
    sidecar={k:str(v) for k,v in json.loads(meta.read_text()).items()}
    if prior[0]['protocol']!=sig or sha(op)!=prior[0]['output_sha256'] or sidecar!=prior[0]:raise ValueError('Result changed')
    if not (out/(cid+'_comparison.jpg')).exists():panel(out/(cid+'_comparison.jpg'),c,op)
    print('[domain resume]',cid,flush=True);continue
   if op.exists() and meta.exists():
    recovered=json.loads(meta.read_text())
    if recovered.get('status')!='succeeded' or recovered.get('protocol')!=sig or recovered.get('output_sha256')!=sha(op) or any(recovered.get(k)!=v for k,v in c.items()):raise ValueError('Orphan evidence changed: '+cid)
    panel(out/(cid+'_comparison.jpg'),c,op)
    rows=[r for r in rows if r['case_id']!=cid]+[recovered];csvsave(out/'outputs.csv',rows)
    print('[domain recovered]',cid,flush=True);continue
   if op.exists() or meta.exists():raise ValueError('Incomplete orphan evidence; inspect before rerunning: '+cid)
   if adapter is None:
    print('Loading pinned FASHN',flush=True);adapter=FashnVtonAdapter();adapter.load()
    runtime=dict(gpu=torch.cuda.get_device_name(0),torch=torch.__version__,dtype=str(adapter.pipeline.inference_dtype),runner_sha256=sha(Path(__file__)))
    runtime_path=out/'runtime.json'
    if runtime_path.exists() and json.loads(runtime_path.read_text())!=runtime:raise ValueError('Runtime changed; use a new run directory')
    js(runtime_path,runtime)
   row=dict(c,status='failed',protocol=sig,output_path=str(op),output_sha256='',seconds='',error='');print(f'[domain {n}/8] {cid}',flush=True)
   try:
    result=adapter.run_tryon(Image.open(c['person']).convert('RGB'),Image.open(c['garment']).convert('RGB'),category=c['category'],garment_photo_type='model',segmentation_free=True,num_timesteps=30,guidance_scale=1.5,seed=42)
    tmp=op.with_suffix('.tmp.png');result['image'].save(tmp);tmp.replace(op);row.update(status='succeeded',output_sha256=sha(op),seconds=result['seconds']);js(meta,row)
   except Exception as exc:row['error']=str(exc)
   rows=[r for r in rows if r['case_id']!=cid]+[row];csvsave(out/'outputs.csv',rows);js(out/'STATUS.json',dict(planned=8,succeeded=sum(r['status']=='succeeded' for r in rows),failed=sum(r['status']=='failed' for r in rows),visual_quality_reviewed=False,physical_fit_claim=False));print('[domain saved]',cid,row['status'],row['seconds'],flush=True)
   if row['status']=='failed':raise RuntimeError(row['error'])
   # A gallery is derived from immutable output evidence. Its failure cannot
   # turn completed inference into a different CSV/sidecar status.
   try:panel(out/(cid+'_comparison.jpg'),c,op)
   except Exception as exc:print('[gallery pending; resume to rebuild]',cid,str(exc),flush=True)
 finally:
  if adapter is not None:del adapter
  gc.collect();torch.cuda.empty_cache()
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.root,a.data,a.out)
