"""Input-contract regressions; all adapters are CPU fixtures, never inference."""
import io,sys,unittest
from pathlib import Path
from PIL import Image
from fastapi.testclient import TestClient
sys.path.insert(0,str(Path(__file__).parent))
from test_v4_worker_and_proxy import _build_worker,_make_image_bytes

class ProductInputEdges(unittest.TestCase):
 def test_bridal_route_rejects_a_child_recipient_before_inference(self):
  png=_make_image_bytes()
  with TestClient(_build_worker()) as c:
   r=c.post('/jobs/vton',headers={'Authorization':'Bearer secret-test-token'},data={'model_id':'fashn_vton_1_5','category':'wedding_lehenga','tryon_mode':'flared_lehenga','person_age_group':'child'},files={'person_image':('p.png',png,'image/png'),'garment_image':('g.png',png,'image/png')})
   self.assertEqual(r.status_code,400)
   self.assertEqual(c.get('/health').json()['queue_depth'],0)

 def test_animated_webp_rejected_instead_of_silently_using_first_frame(self):
  b=io.BytesIO();frames=[Image.new('RGB',(12,16),color) for color in ['red','blue']]
  frames[0].save(b,format='WEBP',save_all=True,append_images=frames[1:],duration=100,loop=0)
  with Image.open(io.BytesIO(b.getvalue())) as im:self.assertTrue(im.is_animated)
  with TestClient(_build_worker()) as c:
   r=c.post('/jobs/segment',headers={'Authorization':'Bearer secret-test-token'},files={'image':('animated.webp',b.getvalue(),'image/webp')})
   self.assertEqual(r.status_code,400)
   self.assertEqual(c.get('/health').json()['queue_depth'],0)
