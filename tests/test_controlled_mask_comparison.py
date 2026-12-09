import sys,tempfile,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research/v4_controlled_experiments'))
from controlled_mask_comparison import mask_statistics, verified_image, validate_reviews
from PIL import Image

class ControlledMaskStudy(unittest.TestCase):
 def test_mask_statistics_and_absent_foreground(self):
  gt=np.array([[255,0],[255,0]],dtype=np.uint8);pred=np.array([[255,255],[0,0]],dtype=np.uint8)
  self.assertAlmostEqual(mask_statistics(pred,gt)['iou'],1/3)
  self.assertIsNone(mask_statistics(np.zeros((2,2)),np.zeros((2,2)))['iou'])
 def test_tampered_image_refused(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'a.png';Image.new('RGB',(4,4)).save(p)
   with self.assertRaisesRegex(ValueError,'hash'):verified_image(p,'bad')
 def test_incomplete_reviews_not_counted(self):
  result=validate_reviews([{'output_id':'B001','reviewer_id':'mutee'}],{'B001'},'mutee')
  self.assertEqual(len(result['complete']),0);self.assertEqual(result['pending'],1)
 def test_unknown_review_refused(self):
  with self.assertRaises(ValueError):validate_reviews([{'output_id':'unknown','reviewer_id':'mutee'}],{'B001'},'mutee')

if __name__=='__main__':unittest.main()

class ControlledMaskIntegration(unittest.TestCase):
 def test_full_plan_mask_control_resume_and_tamper(self):
  import json,csv
  from controlled_mask_comparison import prepare,run_catvton,write_json,write_csv_atomic
  from fashn_segfree_runner import sha256_file
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);out=root/'study';inp=root/'data';inp.mkdir()
   labels=np.zeros((12,8),dtype=np.uint8);labels[2:10,2:6]=1
   labels[5:7,5]=3
   inputs={};index=[]
   for iid in ('donor','target'):
    im=inp/(iid+'.png');lab=inp/(iid+'_labels.png')
    Image.new('RGB',(8,12),(10,100,90)).save(im);Image.fromarray(labels).save(lab)
    inputs[iid]={'image':sha256_file(im),'mask':sha256_file(lab)}
    index.append(dict(image_id=iid,split='test',image_path=str(im),mask_path=str(lab),review_status='human_reviewed'))
   cases=[dict(case_id=f'C{i:03}',scenario='adult_to_adult',source_image_id='donor',target_image_id='target',mode='upper_body') for i in range(1,21)]
   write_csv_atomic(root/'05_SPLITS/cases.csv',cases,list(cases[0]));write_csv_atomic(root/'05_SPLITS/frozen.csv',index,list(index[0]))
   original=dict(cases=cases,inputs=inputs)
   write_json(root/'10_RUNS/benchmark_baseline_fashn_vton_1_5/protocol.json',original)
   ckpt=root/'09_MODELS/universal_b2/best_checkpoint/config.json';ckpt.parent.mkdir(parents=True);ckpt.write_text('{}')
   reference=Image.fromarray(np.where((labels==1)[...,None],np.array(Image.open(inp/'donor.png')),255).astype('uint8'))
   for condition,run in [('baseline','benchmark_baseline_catvton'),('universal','benchmark_universal_catvton'),('fashn','reference_strategy_fashn_modelphoto_full20_v1')]:
    folder=root/'10_RUNS'/run;folder.mkdir(parents=True)
    proto=dict(original,seed=42,steps=30,guidance=1.5 if condition=='fashn' else 2.5,garment_photo_type='model',category='tops',checkpoint_revision='7720683168567eb5a2a4c67f15116c6e29c83ded' if condition=='fashn' else '2969fcf85fe62f2036605716f0b56f0b81d01d79',author_code='24a6952918a8c6168b89ae32ad61e7e447e3987b',universal_checkpoint={'config.json':sha256_file(ckpt)})
    write_json(folder/'protocol.json',proto);rows=[]
    for c in cases:
     cid=c['case_id'];mask=folder/'masks'/(cid+'__'+condition+'.png');mask.parent.mkdir(exist_ok=True)
     Image.fromarray(np.where(labels==1,255,0).astype('uint8')).save(mask)
     output=folder/(cid+'.png');Image.new('RGB',(8,12)).save(output)
     ref=folder/(cid+'_ref.png');reference.save(ref)
     rows.append(dict(c,status='succeeded',output_path=str(output),output_sha256=sha256_file(output),reference_path=str(ref),target_mask_sha256=sha256_file(mask),output_id=run+'__'+cid))
    if condition=='fashn':
     import hashlib
     for row in rows:
      row['reference_path']=str(inp/'donor.png');row['person_path']=str(inp/'target.png')
      row['protocol']=hashlib.sha256(json.dumps(proto,sort_keys=True).encode()).hexdigest()
      write_json(Path(row['output_path']).with_suffix('.json'),row)
    write_csv_atomic(folder/'outputs.csv',rows,list(rows[0]))
   prepare(root,out)
   calls=[]
   class Fake:
    def run_tryon(self,person,ref,mask,**kw):calls.append((np.asarray(ref).copy(),kw));return {'image':person,'seconds':0.1}
   run_catvton(out,Fake(),{'GPU':'mock'},selected=['C001'])
   self.assertEqual(len(calls),3);self.assertTrue(all(np.array_equal(calls[0][0],c[0]) for c in calls))
   run_catvton(out,Fake(),{'GPU':'mock'},selected=['C001']);self.assertEqual(len(calls),3)
   (out/'outputs/C001__baseline.png').write_bytes(b'tampered')
   with self.assertRaisesRegex(ValueError,'hash'):run_catvton(out,Fake(),{'GPU':'mock'},selected=['C001'])
