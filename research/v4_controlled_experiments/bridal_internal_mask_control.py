"""Colab-only diagnostic for the observed full-bridal background failure."""
import gc,hashlib,json,sys,time
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main(root,base):
 import torch
 from fashionfit_v4.fashn import FashnVtonAdapter
 if not torch.cuda.is_available():raise RuntimeError('CUDA Colab runtime required')
 previous=root/'10_RUNS/domain_acceptance_2026_12_01_v1'
 cfg=json.loads((previous/'protocol.json').read_text())
 case=next(c for c in cfg['cases'] if c['case_id']=='BRIDAL_004')
 for field in ['person','garment']:
  if sha(case[field])!=cfg['inputs'][case[field]]:raise ValueError('Changed source pixels')
 old=previous/'BRIDAL_004.png';old_meta=json.loads(old.with_suffix('.json').read_text())
 if sha(old)!=old_meta['output_sha256']:raise ValueError('Changed prior output')
 out=root/'10_RUNS/bridal_internal_mask_control_2026_12_01';out.mkdir(parents=True,exist_ok=True)
 protocol=dict(case=case,baseline_sha256=sha(old),source_protocol_sha256=sha(previous/'protocol.json'),inputs={case[k]:sha(case[k]) for k in ['person','garment']},segmentation_free=False,seed=42,steps=30,guidance=1.5,weights=FashnVtonAdapter.HF_REVISION,runner_sha256=sha(__file__))
 pp=out/'protocol.json'
 if pp.exists() and json.loads(pp.read_text())!=protocol:raise ValueError('Protocol changed')
 pp.write_text(json.dumps(protocol,indent=2))
 result_path=out/'BRIDAL_004_internal_mask.png';meta=result_path.with_suffix('.json')
 if result_path.exists() or meta.exists():raise RuntimeError('Existing diagnostic: inspect it instead of overwriting')
 adapter=FashnVtonAdapter()
 try:
  print('Loading pinned FASHN for the internal-mask control',flush=True);adapter.load()
  runtime=dict(gpu=torch.cuda.get_device_name(0),torch=torch.__version__,compute_capability=list(torch.cuda.get_device_capability()),reported_inference_dtype=str(adapter.pipeline.inference_dtype))
  print('Generating BRIDAL_004 with segmentation_free=False',flush=True)
  result=adapter.run_tryon(Image.open(case['person']).convert('RGB'),Image.open(case['garment']).convert('RGB'),category='one-pieces',garment_photo_type='model',segmentation_free=False,num_timesteps=30,guidance_scale=1.5,seed=42)
  temp=result_path.with_suffix('.tmp.png');result['image'].save(temp);temp.replace(result_path)
  meta.write_text(json.dumps(dict(output_sha256=sha(result_path),seconds=result['seconds'],runtime=runtime,protocol_sha256=sha(pp),visual_quality_reviewed=False),indent=2))
  sheet=Image.new('RGB',(1600,650),'white');d=ImageDraw.Draw(sheet)
  for i,(label,path) in enumerate([('Original donor',case['garment']),('Target before',case['person']),('Original mask-free',old),('Internal masked control',result_path)]):
   with Image.open(path) as im:im=ImageOps.contain(im.convert('RGB'),(390,600))
   sheet.paste(im,(400*i+(400-im.width)//2,35));d.text((400*i+6,8),label,fill='black')
  sheet.save(out/'comparison.jpg',quality=95)
  print('DIAGNOSTIC SAVED:',out,flush=True)
 finally:
  del adapter;gc.collect();torch.cuda.empty_cache()

if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
