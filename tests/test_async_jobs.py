import sys
import threading
import time
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_v4_worker_and_proxy import _build_worker,_make_image_bytes,_ControllableVton

class AsyncJobs(unittest.TestCase):
    def test_fast_receipt_dedup_shared_capacity_and_result(self):
        started=threading.Event();release=threading.Event();adapter=_ControllableVton(started_evt=started,release_evt=release)
        app=_build_worker(vton_factory=lambda _:adapter,max_queue=1)
        with TestClient(app) as client:
            png=_make_image_bytes();headers={'Authorization':'Bearer secret-test-token'}
            def send(seed='42'):
                return client.post('/jobs/vton',headers=headers,data={'seed':seed},files={'person_image':('p.png',png,'image/png'),'garment_image':('g.png',png,'image/png')})
            first=send();self.assertEqual(first.status_code,202);self.assertTrue(started.wait(1))
            second=send();self.assertEqual(second.status_code,202);self.assertEqual(first.json()['job_id'],second.json()['job_id'])
            self.assertEqual(send('43').status_code,429)
            job='/jobs/'+first.json()['job_id']
            self.assertEqual(client.get(job).status_code,401)
            self.assertEqual(client.get(job,headers=headers).json()['status'],'running')
            release.set()
            for _ in range(100):
                r=client.get(job,headers=headers).json()
                if r['status']=='completed':break
                time.sleep(.01)
            self.assertEqual(r['status'],'completed');self.assertIn('result_image',r['result']);self.assertEqual(adapter.run_count,1)
            self.assertEqual(send().json()['job_id'],first.json()['job_id'])

    def test_segment_job_and_missing_job(self):
        with TestClient(_build_worker()) as client:
            headers={'Authorization':'Bearer secret-test-token'};png=_make_image_bytes()
            r=client.post('/jobs/segment',headers=headers,files={'image':('p.png',png,'image/png')})
            self.assertEqual(r.status_code,202)
            for _ in range(100):
                result=client.get('/jobs/'+r.json()['job_id'],headers=headers).json()
                if result['status']=='completed':break
                time.sleep(.01)
            self.assertIn('overlay_image',result['result'])
            self.assertEqual(client.get('/jobs/missing',headers=headers).status_code,404)

if __name__=='__main__':unittest.main()
