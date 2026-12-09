"""Build a self-contained Colab notebook for the reviewed-mask comparison."""
from pathlib import Path
import json,hashlib,shutil,zipfile
HERE=Path(__file__).resolve().parent
OUT=HERE/'04E_Controlled_Mask_Comparison_Solo_v3_2026-12-01.ipynb'
def cell(s,kind='code'):
 d=dict(cell_type=kind,metadata={},source=s.strip().splitlines(keepends=True))
 if kind=='code':d.update(execution_count=None,outputs=[])
 return d
setup=r'''
from google.colab import drive
from pathlib import Path
import os,sys,subprocess,zipfile,hashlib,json,time,urllib.request,urllib.error
import torch
assert torch.cuda.is_available(), 'Select a T4 GPU runtime.'
if not Path('/content/drive/MyDrive').exists():drive.mount('/content/drive')
ROOT=Path('/content/drive/MyDrive/FashionFit_PK_Advisor_V4_2026-11-26')
OUT=ROOT/'10_RUNS/04E_controlled_mask_comparison_solo_v3_2026_12_01'
PACKAGE=ROOT/'07_CODE/FashionFit_Advisor_V4_Code_v4_2.zip'
assert hashlib.sha256(PACKAGE.read_bytes()).hexdigest()=='106030a6c3c0663399b57ec436d7b80c5b19c8bfa30160b09958840dd087decd'
CODE=Path('/content/fashionfit_v4_pkg');CODE.mkdir(exist_ok=True)
with zipfile.ZipFile(PACKAGE) as z:
    for info in z.infolist():(CODE/info.filename).resolve().relative_to(CODE.resolve())
    z.extractall(CODE)
print('Verified existing Drive data/code. GPU:',torch.cuda.get_device_name(0))
'''
pause=r'''
# Use this GPU exclusively for the study. Preserve live-worker files and results.
# Wait for accepted live jobs before stopping only the known FashionFit worker.
import urllib.request,json,subprocess,time
for attempt in range(121):
    try:
        with urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=5) as r:h=json.load(r)
    except Exception:
        print('No local live worker detected.');break
    if h.get('mode')!='colab_gpu_live':raise RuntimeError('Unexpected service on port 8000; leave it intact.')
    if h.get('queue_depth',0)==0:
        print('Live GPU worker idle. Pausing it for exclusive batch inference; its files/results remain intact.')
        subprocess.run(['pkill','-f','uvicorn v4_gpu_api:app'],check=False)
        time.sleep(5);break
    if attempt==120:raise RuntimeError('Live worker still busy after 30 minutes; no GPU work was started.')
    print('Waiting for existing website jobs to finish:',h.get('running_count'),h.get('queued_count'),flush=True)
    time.sleep(15)
'''
install=r'''
subprocess.run([sys.executable,'-m','pip','install','-q','diffusers>=0.30,<0.33','transformers>=4.44,<4.49','accelerate>=0.33','huggingface_hub','einops','numpy','pillow'],check=True)
sys.path.insert(0,'/content');sys.path.insert(0,str(CODE))
from controlled_mask_comparison import prepare,run_catvton,make_reviews,report
config=prepare(ROOT,OUT)
print(json.dumps(json.loads((OUT/'AUDIT.json').read_text()),indent=2))
from IPython.display import display
from PIL import Image
for cid in ['C001','C005','C009','C013','C017']:
    with Image.open(OUT/'mask_review'/(cid+'.jpg')) as im:display(im.copy())
'''
run=r'''
# Full plan: 20 cases x 3 CatVTON conditions. Existing FASHN outputs were verified
# during prepare(). This is GPU inference only; no new training is performed.
import importlib.metadata as metadata
from fashionfit_v4.catvton import CatVtonAdapter
assert CatVtonAdapter.HF_REVISION==config['catvton_weights']
assert CatVtonAdapter.CODE_REVISION==config['catvton_code']
runtime={'gpu':torch.cuda.get_device_name(0),'torch':torch.__version__,'cuda':torch.version.cuda,
         'diffusers':metadata.version('diffusers'),'transformers':metadata.version('transformers'),
         'precision':'bfloat16' if torch.cuda.get_device_capability()[0]>=8 and torch.cuda.is_bf16_supported() else 'float16',
         'runner_sha256':hashlib.sha256(Path('/content/controlled_mask_comparison.py').read_bytes()).hexdigest()}
adapter=CatVtonAdapter()
try:
    adapter.load()
    run_catvton(OUT,adapter,runtime)
finally:
    del adapter
    import gc
    gc.collect();torch.cuda.empty_cache()
    print(json.dumps(report(OUT),indent=2))
'''
export=r'''
make_reviews(OUT)
status=report(OUT)
print(json.dumps(status,indent=2))
for cid in ['C001','C005','C009','C013','C017']:
    with Image.open(OUT/'comparison_galleries'/(cid+'.jpg')) as im:display(im.copy())
print('Download REVIEW_mutee.zip from:',OUT)
print('Each reviewer fills only their own CSV, then replaces the same file under',OUT/'review')
print('Do not open the private key while rating. Re-run the report cell after the CSV returns.')
'''
nb=dict(cells=[cell('''# 04E - Controlled mask comparison - 1 December 2026
20 existing frozen test cases. CatVTON: baseline, adapted and human-reviewed oracle
masks with identical donor reference/settings in the same runtime. FASHN:
verified existing model-worn-photo results, separately labelled historical reuse.
Run all on a T4. Progress and each completed output persist to Drive; rerunning
resumes verified outputs. Pauses an idle live worker to avoid GPU contention.
Expect roughly 60 new CatVTON generations; duration depends on the allocated GPU.
No new manual polygons are needed: existing reviewed semantic labels supply the
oracle. Single-evaluator exploratory review is exported separately. All cases were previously
inspected; this is exploratory. Full lehenga/choli and donor dupatta remain untested.
''','markdown'),cell(setup),cell(pause)],metadata={'kernelspec':{'name':'python3','display_name':'Python 3'},'accelerator':'GPU'},nbformat=4,nbformat_minor=5)
for name in ['fashn_segfree_runner.py','controlled_mask_comparison.py']:
 nb['cells'].append(cell('%%writefile /content/'+name+'\n'+(HERE/name).read_text(encoding='utf-8-sig')))
nb['cells'] += [cell(install),cell(run),cell(export),cell("# Re-run only after the evaluator has returned the completed CSV.\nprint(json.dumps(report(OUT),indent=2))")]
OUT.write_text(json.dumps(nb,indent=2),encoding='utf-8')
# Data remains on Drive. Preserve original user outputs separately from benchmark.
archive=HERE.parents[2]/'Controlled_Comparison_Solo_v3_2026-12-01';archive.mkdir(exist_ok=True)
illustrative=archive/'website_outputs_provenance_incomplete';illustrative.mkdir(exist_ok=True)
receipt=[]
for name in ['fashionfit_adult_upper_catvton_front.png','fashionfit_adult_upper_fashn_vton_1_5_front.png']:
 source=Path('C:/Users/mutee/Downloads')/name;dest=illustrative/name
 if dest.exists() and dest.read_bytes()!=source.read_bytes():raise ValueError('Archived user output differs')
 shutil.copyfile(source,dest)
 receipt.append(dict(file=name,sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),exact_target_input='not exported',exact_donor_input='not exported',actual_catvton_mask='not exported',request_settings='not exported',evidence_role='illustrative only; excluded from benchmark counts'))
(illustrative/'RECEIPT.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
(archive/'START_HERE.txt').write_text('''CONTROLLED COMPARISON - 1 DECEMBER 2026

Open 04E_Controlled_Mask_Comparison_Solo_v3_2026-12-01.ipynb on Colab GPU and Run all.
The notebook reads existing reviewed data from FashionFit_PK_Advisor_V4_2026-11-26.
It creates 10_RUNS/04E_controlled_mask_comparison_solo_v3_2026_12_01, archives original
inputs, fixes donor references, creates mask diagnostics, generates all three
CatVTON arms, verifies the prior FASHN arm, and exports a single-evaluator review ZIP.
No model runs on your laptop. Do not run the website on the same GPU concurrently.

Optional human review after generation: fill your own review
CSV using the enclosed instructions, place each returned CSV under the study's
review folder and run the final report cell. No ratings have been filled by AI.
There is no final scientific winner or fine-tuning decision until review completes.
Full bridal lehenga/choli remains a separate outstanding evaluation.

The attached website PNGs are archived unchanged, but exact request inputs/masks
were not saved by that website build. They are not counted as controlled evidence.
''',encoding='utf-8')
for p in [OUT,HERE/'controlled_mask_comparison.py',HERE/'fashn_segfree_runner.py']:
 dest=archive/p.name
 if dest.exists() and dest.read_bytes()!=p.read_bytes():raise ValueError('Distributed archive differs; create a new version rather than overwrite')
 if not dest.exists():shutil.copyfile(p,dest)
with zipfile.ZipFile(archive/'FashionFit_Controlled_Comparison_Solo_v3_2026-12-01.zip','x',zipfile.ZIP_DEFLATED) as z:
 for p in archive.rglob('*'):
  if p.is_file() and p.suffix!='.zip' and 'audit' not in p.parts:z.write(p,p.relative_to(archive))
print(OUT);print(archive)
