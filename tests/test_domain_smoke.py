import sys,json,tempfile,unittest,hashlib,csv
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research/v4_controlled_experiments'))
from domain_smoke_2026_12_01 import plan
from unittest.mock import patch
import types
import domain_smoke_2026_12_01 as runner
class DomainPlan(unittest.TestCase):
 def test_exact_eight_cases_with_full_bridal_and_tamper_refusal(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);data=root/'data';(data/'recipients').mkdir(parents=True);(root/'05_SPLITS').mkdir();run=root/'10_RUNS/benchmark_baseline_fashn_vton_1_5';run.mkdir(parents=True)
   paths=[]
   for name in ['donor','target','bridal1','bridal2','recipients/target_pk51']:
    p=data/(name+'.png');Image.new('RGB',(8,12)).save(p);paths.append(p)
   def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
   rows=[dict(image_id=i,split='test',image_path=str(p)) for i,p in zip(['d','t'],paths[:2])]
   with (root/'05_SPLITS/frozen.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
   cases=[dict(case_id=cid,scenario=sc,source_image_id='d',target_image_id='t') for cid,sc in zip(['C001','C005','C009','C013'],['adult_to_adult','child_to_child','adult_to_child','child_to_adult'])]
   (run/'protocol.json').write_text(json.dumps(dict(cases=cases,inputs={'d':{'image':sha(paths[0])},'t':{'image':sha(paths[1])}})))
   (data/'bridal_manifest.json').write_text(json.dumps([dict(path=p.name,sha256=sha(p)) for p in paths[2:4]]))
   cfg=plan(root,data);self.assertEqual(len(cfg['cases']),8);self.assertEqual(sum(c['category']=='one-pieces' for c in cfg['cases']),4)
   paths[2].write_bytes(b'bad')
   with self.assertRaisesRegex(ValueError,'changed'):plan(root,data)

 def test_gallery_failure_preserves_success_and_resumes_without_regeneration(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);photo=root/'input.png';Image.new('RGB',(8,12)).save(photo)
   case=dict(case_id='FIXTURE',person=str(photo),garment=str(photo),scenario='test',category='tops')
   cuda=types.SimpleNamespace(is_available=lambda:True,get_device_name=lambda _: 'fixture',empty_cache=lambda:None)
   fake_torch=types.SimpleNamespace(cuda=cuda,__version__='fixture')
   class Adapter:
    calls=0
    def load(self):self.pipeline=types.SimpleNamespace(inference_dtype='fixture')
    def run_tryon(self,*args,**kwargs):Adapter.calls+=1;return dict(image=Image.new('RGB',(8,12)),seconds=.1)
   fake_fashn=types.ModuleType('fashionfit_v4.fashn');fake_fashn.FashnVtonAdapter=Adapter
   modules={'torch':fake_torch,'fashionfit_v4':types.ModuleType('fashionfit_v4'),'fashionfit_v4.fashn':fake_fashn}
   out=root/'out'
   with patch.dict(sys.modules,modules),patch.object(runner,'plan',return_value={'cases':[case]}):
    with patch.object(runner,'panel',side_effect=OSError('gallery interrupted')):runner.run(root,root,out)
    rows=runner.read(out/'outputs.csv');self.assertEqual(rows[0]['status'],'succeeded')
    self.assertEqual(json.loads((out/'FIXTURE.json').read_text())['status'],'succeeded')
    runner.run(root,root,out)
    self.assertEqual(Adapter.calls,1);self.assertTrue((out/'FIXTURE_comparison.jpg').is_file())
