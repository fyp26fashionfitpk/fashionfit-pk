import io,json,sys,tempfile,unittest,zipfile,time
from pathlib import Path
from fastapi.testclient import TestClient
sys.path.insert(0,str(Path(__file__).parent))
from test_v4_worker_and_proxy import worker_core,_FakeParser,_ControllableVton,_make_image_bytes
import numpy as np

class LiveEvidence(unittest.TestCase):
 def test_authenticated_archive_contains_actual_inputs_and_mask(self):
  with tempfile.TemporaryDirectory() as tmp:
   app=worker_core.create_worker_app(token='test',default_parser='universal',checkpoint_provenance={'files_verified':True},gpu_available_fn=lambda:True,gpu_name_fn=lambda:'fixture',parser_factory=lambda _: _FakeParser(),vton_factory=lambda _: _ControllableVton(),mask_builder=lambda s,m:np.where(s==1,255,0).astype('uint8'),overlay_builder=lambda im,s:im,evidence_dir=Path(tmp))
   with TestClient(app) as client:
    png=_make_image_bytes();r=client.post('/vton',headers={'Authorization':'Bearer test'},files={'person_image':('p.png',png,'image/png'),'garment_image':('g.png',png,'image/png')})
    self.assertEqual(r.status_code,200);path=r.json()['evidence_download_path']
    self.assertEqual(client.get(path).status_code,401)
    result=client.get(path,headers={'Authorization':'Bearer test'});self.assertEqual(result.status_code,200)
    with zipfile.ZipFile(io.BytesIO(result.content)) as z:
     self.assertTrue({'person_input.png','garment_input.png','target_edit_mask.png','output.png','manifest.json'}<=set(z.namelist()))
     m=json.loads(z.read('manifest.json'));self.assertEqual(m['settings']['model_id'],'catvton');self.assertNotIn('test',m.get('authorization',''))
     self.assertEqual(m['settings']['seed'],42);self.assertIn('target_edit_mask.png',m['files'])
     self.assertEqual(m['settings']['effective_inference_settings']['guidance_scale'],2.5)
    self.assertEqual(client.get('/evidence/not-valid',headers={'Authorization':'Bearer test'}).status_code,404)

 def test_fashn_archives_explicit_parameters_without_external_mask(self):
  class Fashn(_ControllableVton):
   def run_tryon(self,*args,**kwargs):
    self.received=kwargs
    return super().run_tryon(*args,**kwargs)
  with tempfile.TemporaryDirectory() as tmp:
   adapter=Fashn()
   def unexpected_parser(_):raise AssertionError('FASHN must not use our parser')
   app=worker_core.create_worker_app(token='test',default_parser='universal',checkpoint_provenance={'files_verified':True},gpu_available_fn=lambda:True,gpu_name_fn=lambda:'fixture',parser_factory=unexpected_parser,vton_factory=lambda _:adapter,mask_builder=lambda *_:None,overlay_builder=lambda im,s:im,evidence_dir=Path(tmp))
   with TestClient(app) as client:
    png=_make_image_bytes();headers={'Authorization':'Bearer test'}
    r=client.post('/vton',headers=headers,data={'model_id':'fashn_vton_1_5','garment_photo_type':'model'},files={'person_image':('p.png',png,'image/png'),'garment_image':('g.png',png,'image/png')})
    self.assertEqual(r.status_code,200)
    zbytes=client.get(r.json()['evidence_download_path'],headers=headers).content
    with zipfile.ZipFile(io.BytesIO(zbytes)) as z:
     self.assertNotIn('target_edit_mask.png',z.namelist())
     settings=json.loads(z.read('manifest.json'))['settings']['effective_inference_settings']
     self.assertEqual(settings,adapter.received)
     self.assertTrue(settings['segmentation_free']);self.assertEqual(settings['category'],'tops')
     self.assertEqual(settings['num_timesteps'],30)
