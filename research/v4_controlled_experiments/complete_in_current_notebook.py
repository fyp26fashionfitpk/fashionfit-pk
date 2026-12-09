import os,sys,subprocess,json,secrets,shutil
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
ROOT=Path('/content/drive/MyDrive/FashionFit_PK_Advisor_V4_2026-11-26')
CODE=BASE/'code'
os.environ['PYTHONPATH']=str(CODE)+os.pathsep+'/content/fashionfit_v4_pkg'
os.environ['FF_V4_ROOT']=str(ROOT)
os.environ['FF_SERVER_TOKEN']=os.environ.get('FF_SERVER_TOKEN') or secrets.token_urlsafe(32)
# Existing mounted Drive and GPU are reused; do not mount another notebook.
def run(args):
 print('+', ' '.join(map(str,args)),flush=True)
 subprocess.run(list(map(str,args)),check=True,env=os.environ.copy())
run([sys.executable,'-m','pip','install','-q','fastapi>=0.115,<0.120','uvicorn>=0.30,<0.35','python-multipart>=0.0.9','onnxruntime-gpu','einops','requests'])
run([sys.executable,'-m','pip','install','-q','git+https://github.com/fashn-AI/fashn-human-parser.git'])
run([sys.executable,'-m','pip','install','-q','--no-deps','git+https://github.com/fashn-AI/fashn-vton-1.5.git@7c0f10af3f91ad4048fe9729c470a13ef905d25a'])
# Stop the previous model-owning server before loading a diagnostic model.
import time,urllib.request
subprocess.run(['pkill','-f','uvicorn v4_gpu_api:app'],check=False)
for attempt in range(30):
 try:
  urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=1).close()
 except Exception:break
 time.sleep(1)
else:raise RuntimeError('Existing GPU worker did not stop; refusing concurrent model loading')
run([sys.executable,CODE/'domain_smoke_2026_12_01.py','--root',ROOT,'--data',BASE/'data','--out',ROOT/'10_RUNS/domain_acceptance_2026_12_01_v1'])
# Postprocessing changes only: preserve the runner hash of the completed CatVTON run.
sys.path.insert(0,str(CODE))
from controlled_mask_comparison import make_reviews,report
STUDY=ROOT/'10_RUNS/04E_controlled_mask_comparison_v2_2026_12_01'
make_reviews(STUDY)
print('SINGLE EVALUATOR REVIEW:',json.dumps(report(STUDY),indent=2),flush=True)
for name in ['v4_worker_core.py','v4_gpu_api.py']:shutil.copy2(CODE/name,Path('/content')/name)
if not shutil.which('cloudflared'):
 run(['wget','-q','https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64','-O','/usr/local/bin/cloudflared'])
 run(['chmod','+x','/usr/local/bin/cloudflared'])
exec(compile((CODE/'start_live_worker.py').read_text(),str(CODE/'start_live_worker.py'),'exec'),globals())
print('COMPLETION STAGE FINISHED. Worker is running; visual acceptance still needs inspecting generated comparison images.',flush=True)
