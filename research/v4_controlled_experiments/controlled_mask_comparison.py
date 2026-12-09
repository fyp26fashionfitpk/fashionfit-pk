"""Exploratory twenty-case mask ablation. GPU work is injected, never local."""
from __future__ import annotations
import csv,hashlib,io,json,random,shutil,statistics,time,zipfile,os,socket
from contextlib import contextmanager
from functools import wraps
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageOps
from fashn_segfree_runner import (load_verified_cases,sha256_file as _sha256_file,atomic_write_text,
    atomic_save_image,write_csv_atomic,preserve_review)

CONDITIONS=('baseline','adapted','manual')
REVIEWERS=('mutee',)
SCORES=('design_score','silhouette_score','identity_score','artifact_score','scope_score')
REVIEW_FIELDS=['output_id','reviewer_id',*SCORES,'major_artifact','scope_violation','notes','reviewed_at']
RUN_ID='04E_controlled_mask_comparison_v2_2026_12_01'

def sha256_file(path):return _sha256_file(Path(path))


@contextmanager
def writer_lock(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);lock=out/'.writer_lock'
    try:lock.mkdir()
    except FileExistsError:raise RuntimeError('Study already has a writer. Do not run two sessions; inspect '+str(lock))
    try:
        (lock/'owner.json').write_text(json.dumps(dict(pid=os.getpid(),host=socket.gethostname(),started=time.time())))
        yield
    finally:
        (lock/'owner.json').unlink(missing_ok=True);lock.rmdir()

def locked_output(position):
    def decorate(fn):
        @wraps(fn)
        def wrapped(*args,**kwargs):
            out=args[position] if len(args)>position else kwargs['out']
            with writer_lock(out):return fn(*args,**kwargs)
        return wrapped
    return decorate


def read_csv(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))


def write_json(path,obj):atomic_write_text(path,json.dumps(obj,indent=2,sort_keys=True))


def verified_image(path,expected):
    path=Path(path)
    if sha256_file(path)!=expected:raise ValueError('Image hash mismatch: '+str(path))
    with Image.open(path) as im:return im.copy()


def freeze(path,obj):
    obj=json.loads(json.dumps(obj,sort_keys=True))
    if path.exists() and json.loads(path.read_text())!=obj:raise ValueError('Frozen protocol drift: '+str(path))
    write_json(path,obj)


def mask_statistics(pred,manual):
    a=np.asarray(pred)>127;b=np.asarray(manual)>127
    if a.shape!=b.shape:raise ValueError('Mask geometry mismatch')
    union=np.logical_or(a,b).sum();intersection=np.logical_and(a,b).sum()
    return dict(iou=float(intersection/union) if union else None,
        dice=float(2*intersection/(a.sum()+b.sum())) if a.sum()+b.sum() else None,
        edit_fraction=float(a.mean()),false_positive_pixels=int((a&~b).sum()),false_negative_pixels=int((~a&b).sum()))


def immutable_png(image,path):
    data=io.BytesIO();image.save(data,format='PNG');content=data.getvalue()
    if path.exists() and path.read_bytes()!=content:raise ValueError('Archived mask/reference changed: '+str(path))
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():
        temp=path.with_suffix('.tmp');temp.write_bytes(content);temp.replace(path)


def panel(path,items,width=320,height=470):
    canvas=Image.new('RGB',(width*len(items),height),'white');draw=ImageDraw.Draw(canvas)
    for i,(label,im) in enumerate(items):
        im=ImageOps.contain(im.convert('RGB'),(width-10,height-40))
        canvas.paste(im,(width*i+(width-im.width)//2,32));draw.text((width*i+7,8),label,fill='black')
    path.parent.mkdir(parents=True,exist_ok=True);canvas.save(path,quality=93)


def paint_mask(person,mask):
    rgb=np.asarray(person.convert('RGB')).copy();edit=np.asarray(mask)>127
    rgb[edit]=(rgb[edit]*.5+np.array([240,50,100])*.5).astype(np.uint8)
    return Image.fromarray(rgb)


def checked_record(folder,c,expected_inputs):
    protocol=json.loads((folder/'protocol.json').read_text())
    rows=[r for r in read_csv(folder/'outputs.csv') if r['case_id']==c['case_id']]
    if len(rows)!=1:raise ValueError('Missing/duplicate historical case '+c['case_id'])
    row=rows[0]
    if row['status']!='succeeded':raise ValueError('Historical result not successful')
    for k in ('source_image_id','target_image_id','scenario'):
        if row[k]!=c[k]:raise ValueError('Historical pairing differs')
    for k in ('source_image_id','target_image_id'):
        iid=c[k]
        entry=protocol['inputs'][iid];expected=expected_inputs[iid]
        actual=entry.get('image') or entry.get('sha256') or entry.get('image_sha256')
        if actual!=expected['image']:raise ValueError('Historical input hash differs: '+iid)
    verified_image(row['output_path'],row['output_sha256'])
    return row,protocol


@locked_output(1)
def prepare(root,out):
    """CPU audit: freeze inputs and re-use only recorded target masks, not re-predictions."""
    cases,index=load_verified_cases(root)
    original=json.loads((root/'10_RUNS/benchmark_baseline_fashn_vton_1_5/protocol.json').read_text())
    masks_proto=json.loads((root/'10_RUNS/benchmark_universal_catvton/protocol.json').read_text())
    ckpt=root/'09_MODELS/universal_b2/best_checkpoint'
    for name,digest in masks_proto['universal_checkpoint'].items():
        if sha256_file(ckpt/name)!=digest:raise ValueError('Adapted checkpoint hash changed')
    config=dict(study=RUN_ID,cases=cases,inputs={},conditions=list(CONDITIONS),seed=42,steps=30,guidance=2.5,
        catvton_weights='2969fcf85fe62f2036605716f0b56f0b81d01d79',
        catvton_code='24a6952918a8c6168b89ae32ad61e7e447e3987b',
        original_protocol_sha256=sha256_file(root/'10_RUNS/benchmark_baseline_fashn_vton_1_5/protocol.json'),
        mask_protocol_sha256=sha256_file(root/'10_RUNS/benchmark_universal_catvton/protocol.json'),
        oracle='existing reviewed visible-fabric semantic labels; same edit policy',
        interpretation='Exploratory previously inspected cases. Three CatVTON arms share settings and reference. FASHN is a separate historical system comparison with model-worn donor input. No full bridal/dupatta/physical-fit claim.')
    out.mkdir(parents=True,exist_ok=True);metrics=[];fashn_records=[]
    for n,c in enumerate(cases,1):
        cid=c['case_id'];print(f'[audit {n}/{len(cases)}] {cid}',flush=True)
        for key in ('source_image_id','target_image_id'):
            iid=c[key];r=index[iid];expected=original['inputs'][iid]
            if r.get('review_status') not in ('human_reviewed','historical_gold'):raise ValueError('Manual semantic mask is not human-reviewed: '+iid)
            im=verified_image(r['image_path'],expected['image']);lab=verified_image(r['mask_path'],expected['mask'])
            arr=np.asarray(lab)
            if arr.ndim!=2 or arr.shape!=(im.height,im.width) or not np.isin(arr,[0,1,2,3,255]).all():raise ValueError('Invalid reviewed semantic mask '+iid)
            config['inputs'][iid]=dict(image=expected['image'],mask=expected['mask'])
            folder=out/'inputs'/iid;folder.mkdir(parents=True,exist_ok=True)
            # Preserve exact source bytes, including paletted class indices.
            for field,name in [('image_path','image.png'),('mask_path','labels.png')]:
                dest=folder/name
                if dest.exists() and sha256_file(dest)!=sha256_file(r[field]):raise ValueError('Archived input changed')
                if not dest.exists():shutil.copyfile(r[field],dest)
        person=Image.open(index[c['target_image_id']]['image_path']).convert('RGB')
        donor=Image.open(index[c['source_image_id']]['image_path']).convert('RGB')
        source_labels=np.asarray(Image.open(index[c['source_image_id']]['mask_path']))
        target_labels=np.asarray(Image.open(index[c['target_image_id']]['mask_path']))
        keep=source_labels==1
        if not keep.any():raise ValueError('Empty donor kurta/choli')
        reference=Image.fromarray(np.where(keep[...,None],np.asarray(donor),255).astype(np.uint8))
        ref=out/'references'/(cid+'.png');immutable_png(reference,ref)
        config.setdefault('references',{})[cid]=sha256_file(ref)
        if c['mode']!='upper_body':raise ValueError('This frozen twenty-case study supports upper_body only; version full bridal separately')
        masks={};manual=np.where(target_labels==1,255,0).astype(np.uint8)
        for condition,run,legacy in [('baseline','benchmark_baseline_catvton','baseline'),('adapted','benchmark_universal_catvton','universal')]:
            row,p=checked_record(root/'10_RUNS'/run,c,original['inputs'])
            if (p['seed'],p['steps'],p['guidance'],p['checkpoint_revision'],p['author_code'])!=(42,30,2.5,config['catvton_weights'],config['catvton_code']):raise ValueError('Historical CatVTON settings differ')
            old_ref=Image.open(row['reference_path']).convert('RGB')
            if old_ref.size!=reference.size or not np.array_equal(np.asarray(old_ref),np.asarray(reference)):raise ValueError('Donor reference differs between conditions')
            path=root/'10_RUNS'/run/'masks'/(cid+'__'+legacy+'.png')
            masks[condition]=np.asarray(verified_image(path,row['target_mask_sha256']))
        masks['manual']=manual
        for condition,m in masks.items():
            if m.shape!=manual.shape or not np.isin(m,[0,255]).all() or not np.any(m):raise ValueError('Invalid/empty edit mask '+cid)
            path=out/'masks'/(cid+'__'+condition+'.png');path.parent.mkdir(parents=True,exist_ok=True);immutable_png(Image.fromarray(m),path)
            config.setdefault('edit_masks',{})[cid+'__'+condition]=sha256_file(path)
            overlay=paint_mask(person,m);overlay.save(out/'masks'/(cid+'__'+condition+'_overlay.jpg'))
            metrics.append(dict(case_id=cid,scenario=c['scenario'],condition=condition,**mask_statistics(m,manual),edited_gt_dupatta_pixels=int(((m>127)&(target_labels==3)).sum())))
        panel(out/'mask_review'/(cid+'.jpg'),[('Original donor',donor),('Target',person),('Fixed visible-fabric reference',reference)]+[(k,paint_mask(person,v)) for k,v in masks.items()])
        row,p=checked_record(root/'10_RUNS/reference_strategy_fashn_modelphoto_full20_v1',c,original['inputs'])
        if p.get('garment_photo_type')!='model' or p.get('category')!='tops':raise ValueError('FASHN did not use original model-worn top input')
        if (p.get('seed'),p.get('steps'),p.get('guidance'))!=(42,30,1.5):raise ValueError('Historical FASHN settings differ')
        source_hash=original['inputs'][c['source_image_id']]['image']
        target_hash=original['inputs'][c['target_image_id']]['image']
        if sha256_file(row['reference_path'])!=source_hash or sha256_file(row['person_path'])!=target_hash:raise ValueError('Historical actual FASHN reference/target differs')
        old_meta=json.loads(Path(row['output_path']).with_suffix('.json').read_text())
        old_sig=hashlib.sha256(json.dumps(p,sort_keys=True).encode()).hexdigest()
        for field in ('case_id','source_image_id','target_image_id','output_sha256','reference_path','person_path','protocol'):
            if str(old_meta.get(field))!=str(row.get(field)):raise ValueError('Historical FASHN sidecar differs')
        if row.get('protocol')!=old_sig:raise ValueError('Historical FASHN protocol signature differs')
        if p.get('checkpoint_revision')!='7720683168567eb5a2a4c67f15116c6e29c83ded':raise ValueError('FASHN weights differ')
        dest=out/'outputs'/(cid+'__fashn.png');dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists() and sha256_file(dest)!=row['output_sha256']:raise ValueError('Imported FASHN output changed')
        if not dest.exists():shutil.copyfile(row['output_path'],dest)
        fashn_records.append(dict(case_id=cid,scenario=c['scenario'],condition='fashn',status='succeeded',output_path=str(dest),output_sha256=sha256_file(dest),source_output_id=row['output_id'],execution_origin='verified_historical_reuse',source_protocol_sha256=sha256_file(root/'10_RUNS/reference_strategy_fashn_modelphoto_full20_v1/protocol.json')))
    config['fashn_ancestry']=fashn_records
    freeze(out/'protocol.json',config)
    write_csv_atomic(out/'mask_metrics.csv',metrics,list(metrics[0]))
    write_csv_atomic(out/'fashn_ancestry.csv',fashn_records,list(fashn_records[0]))
    write_json(out/'AUDIT.json',dict(cases=len(cases),planned_outputs=4*len(cases),fashn_verified=len(fashn_records),manual_masks=len(cases),scenarios=dict(Counter(c['scenario'] for c in cases)),full_bridal_tested=False,donor_dupatta_transfer_tested=False))
    return config


@locked_output(0)
def run_catvton(out,adapter,runtime,selected=None):
    config=json.loads((out/'protocol.json').read_text());freeze(out/'runtime.json',runtime)
    if (config.get('seed'),config.get('steps'),config.get('guidance'),config.get('conditions'))!=(42,30,2.5,list(CONDITIONS)):raise ValueError('Unsupported generation protocol settings')
    sig=hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest()
    records=read_csv(out/'catvton_outputs.csv') if (out/'catvton_outputs.csv').exists() else []
    fields=['case_id','scenario','condition','status','output_path','output_sha256','protocol','seconds','peak_vram_mb','error']
    for c in config['cases']:
        if selected and c['case_id'] not in selected:continue
        cid=c['case_id'];person=verified_image(out/'inputs'/c['target_image_id']/'image.png',config['inputs'][c['target_image_id']]['image']).convert('RGB')
        ref=verified_image(out/'references'/(cid+'.png'),config['references'][cid]).convert('RGB')
        for condition in CONDITIONS:
            key=cid+'__'+condition;output=out/'outputs'/(key+'.png');meta=output.with_suffix('.json')
            mask=verified_image(out/'masks'/(key+'.png'),config['edit_masks'][key]).convert('L')
            prior=[r for r in records if r['case_id']==cid and r['condition']==condition]
            if len(prior)>1:raise ValueError('Duplicate output identity')
            if prior and prior[0]['status'] in ('succeeded','filtered'):
                r=prior[0]
                if r['protocol']!=sig:raise ValueError('Output protocol differs')
                verified_image(output,r['output_sha256'])
                if json.loads(meta.read_text())['output_sha256']!=r['output_sha256']:raise ValueError('Sidecar differs')
                print('[resume]',key,flush=True);continue
            if output.exists() and meta.exists():
                recovered=json.loads(meta.read_text())
                if (recovered.get('case_id'),recovered.get('condition'),recovered.get('protocol'),recovered.get('output_path'))!=(cid,condition,sig,str(output)):raise ValueError('Orphan identity/protocol differs')
                if recovered.get('status') not in ('succeeded','filtered'):raise ValueError('Incomplete orphan result')
                verified_image(output,recovered['output_sha256'])
                records=[r for r in records if not (r['case_id']==cid and r['condition']==condition)]+[recovered]
                write_csv_atomic(out/'catvton_outputs.csv',records,fields)
                print('[recovered complete sidecar]',key,flush=True);continue
            if output.exists() or meta.exists():raise ValueError('Incomplete orphan output; preserve and investigate '+key)
            row=dict(case_id=cid,scenario=c['scenario'],condition=condition,status='failed',output_path=str(output),output_sha256='',protocol=sig,seconds='',peak_vram_mb='',error='')
            print('[GPU generating]',key,flush=True)
            try:
                result=adapter.run_tryon(person,ref,mask,num_inference_steps=config['steps'],guidance_scale=config['guidance'],seed=config['seed'])
                atomic_save_image(result['image'],output)
                row.update(status='filtered' if result.get('filtered') else 'succeeded',output_sha256=sha256_file(output),seconds=result.get('seconds',''),peak_vram_mb=result.get('peak_vram_mb',''))
                write_json(meta,row)
            except Exception as exc:
                row['error']=str(exc)
                records=[r for r in records if not (r['case_id']==cid and r['condition']==condition)]+[row]
                write_csv_atomic(out/'catvton_outputs.csv',records,fields);write_json(out/'LAST_FAILURE.json',row)
                raise
            records=[r for r in records if not (r['case_id']==cid and r['condition']==condition)]+[row]
            write_csv_atomic(out/'catvton_outputs.csv',records,fields)
            write_json(out/'PROGRESS.json',dict(completed=sum(r['status']=='succeeded' for r in records),filtered=sum(r['status']=='filtered' for r in records),planned=60,last_output=key))
            print('[saved]',key,row['seconds'],'seconds',flush=True)
    return records


def validate_reviews(rows,ids,reviewer):
    complete={};seen=set()
    for row in rows:
        oid=row['output_id']
        if oid not in ids or oid in seen or row.get('reviewer_id')!=reviewer:raise ValueError('Unknown/duplicate review identity')
        seen.add(oid)
        required=[*SCORES,'major_artifact','scope_violation','reviewed_at']
        if any(not row.get(k,'').strip() for k in required):continue
        try:scores={k:int(row[k]) for k in SCORES}
        except ValueError:raise ValueError('Scores must be integers 1..5')
        if any(v<1 or v>5 for v in scores.values()):raise ValueError('Scores must be integers 1..5')
        if any(row[k] not in ('true','false') for k in ('major_artifact','scope_violation')):raise ValueError('Use true/false')
        from datetime import date
        date.fromisoformat(row['reviewed_at'])
        complete[oid]=dict(row,**scores,accepted=all(v>=4 for v in scores.values()) and row['major_artifact']=='false' and row['scope_violation']=='false')
    return dict(complete=complete,pending=len(ids)-len(complete))


def normalized_row(row):return {k:str(v) for k,v in row.items() if v not in ('',None)}

def verified_records(out,config):
    ancestry=read_csv(out/'fashn_ancestry.csv')
    if [normalized_row(r) for r in ancestry]!=[normalized_row(r) for r in config['fashn_ancestry']]:raise ValueError('Frozen FASHN ancestry differs')
    cat=read_csv(out/'catvton_outputs.csv') if (out/'catvton_outputs.csv').exists() else []
    records=ancestry+cat
    expected={(c['case_id'],k) for c in config['cases'] for k in (*CONDITIONS,'fashn')}
    identities=[(r['case_id'],r['condition']) for r in records]
    if len(identities)!=len(set(identities)) or set(identities)!=expected:raise ValueError('Need exact planned case/condition identities before review')
    sig=hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest()
    for r in records:
        if r['status'] not in ('succeeded','filtered'):raise ValueError('Failed/unexecuted result: incomplete study')
        verified_image(r['output_path'],r['output_sha256'])
        if r['condition']!='fashn':
            meta=json.loads(Path(r['output_path']).with_suffix('.json').read_text())
            if r['protocol']!=sig or normalized_row(meta)!=normalized_row(r):raise ValueError('Output sidecar/protocol differs')
    return records


@locked_output(0)
def make_reviews(out):
    config=json.loads((out/'protocol.json').read_text());records=verified_records(out,config)
    shuffled=sorted(records,key=lambda r:(r['case_id'],r['condition']));random.Random(20261129).shuffle(shuffled)
    key=[dict(blind_id=f'B{i:03}',**r) for i,r in enumerate(shuffled,1)]
    freeze(out/'private/review_lock.json',key)
    write_csv_atomic(out/'private/key.csv',key,list(dict.fromkeys(k for r in key for k in r)))
    cases={c['case_id']:c for c in config['cases']}
    for r in key:
        c=cases[r['case_id']]
        panel(out/'review/images'/(r['blind_id']+'.jpg'),[(label,Image.open(path)) for label,path in [('Original donor',out/'inputs'/c['source_image_id']/'image.png'),('Target before',out/'inputs'/c['target_image_id']/'image.png'),('Generated result '+r['blind_id'],Path(r['output_path']))]])
    instructions='''Single-evaluator exploratory review. All requests are TOP ONLY.
Compare the original donor top, target before, and output. Do not require donor
trousers/dupatta transfer. Scores 1 worst to 5 best: design (colour/print/embroidery),
silhouette (top length/sleeves/drape), identity (face/pose/body), artifact (5 clean),
scope (5 unrelated clothing preserved). major_artifact and scope_violation are
true or false. Fill actual reviewed_at date YYYY-MM-DD. Leave unseen images blank.
Strict acceptance requires all five scores >=4 and both flags false for the
single evaluator. Ratings by an AI agent must be separately labelled, not entered as human data. No fitted size/physical accuracy claim. Some source cases were seen
previously: report this as exploratory review. Do not open the private key.
'''
    atomic_write_text(out/'review/INSTRUCTIONS.txt',instructions)
    for who,seed in [('mutee',19)]:
        rows=[dict(output_id=r['blind_id'],reviewer_id=who) for r in key];random.Random(seed).shuffle(rows)
        preserve_review(out/'review'/('reviews_'+who+'.csv'),rows,REVIEW_FIELDS)
        with zipfile.ZipFile(out/('REVIEW_'+who+'.zip'),'w',zipfile.ZIP_DEFLATED) as z:
            for path in (out/'review/images').glob('*.jpg'):z.write(path,'images/'+path.name)
            for path in [out/'review/INSTRUCTIONS.txt',out/'review'/('reviews_'+who+'.csv')]:z.write(path,path.name)
    for c in config['cases']:
        rows=sorted([r for r in records if r['case_id']==c['case_id']],key=lambda r:r['condition'])
        panel(out/'comparison_galleries'/(c['case_id']+'.jpg'),[('Donor',Image.open(out/'inputs'/c['source_image_id']/'image.png')),('Target',Image.open(out/'inputs'/c['target_image_id']/'image.png'))]+[(r['condition'],Image.open(r['output_path'])) for r in rows])
    return key


def report(out):
    audit=json.loads((out/'AUDIT.json').read_text());key_path=out/'private/key.csv'
    status=dict(audit,review_policy='single evaluator; optional separate AI-labelled qualitative audit',human_evaluation_complete=False,product_decision='FASHN is a provisional demo candidate; no final scientific winner or fine-tuning decision yet.')
    if key_path.exists():
        config=json.loads((out/'protocol.json').read_text())
        verified_records(out,config)
        key=read_csv(key_path)
        lock=json.loads((out/'private/review_lock.json').read_text())
        if [normalized_row(r) for r in key]!=[normalized_row(r) for r in lock]:raise ValueError('Private review key differs from frozen lock')
        if len(key)!=80 or len({r['blind_id'] for r in key})!=80:raise ValueError('Expected complete eighty-output review key')
        ids={r['blind_id'] for r in key};reviews={}
        for who in REVIEWERS:
            path=out/'review'/('reviews_'+who+'.csv')
            reviews[who]=validate_reviews(read_csv(path) if path.exists() else [],ids,who)
        status['reviewed']={who:len(r['complete']) for who,r in reviews.items()}
        status['human_evaluation_complete']=all(not r['pending'] for r in reviews.values())
        groups=defaultdict(list)
        for k in key:
            pair=[reviews[who]['complete'].get(k['blind_id']) for who in reviews]
            groups[(k['condition'],k['scenario'])].append((k,pair))
        summary=[]
        for (condition,scenario),group in groups.items():
            paired=[p for k,p in group if all(p)]
            summary.append(dict(condition=condition,scenario=scenario,planned=len(group),single_evaluator_reviewed=len(paired),accepted=sum(all(r['accepted'] for r in p) for p in paired),
                **{s:statistics.mean(r[s] for p in paired for r in p) if paired else '' for s in SCORES}))
        write_csv_atomic(out/'human_summary_by_scenario.csv',summary,list(summary[0]))
    rows=read_csv(out/'catvton_outputs.csv') if (out/'catvton_outputs.csv').exists() else []
    status['catvton_successful']=sum(r['status']=='succeeded' for r in rows);status['catvton_planned']=60
    status['generation_complete']=len(rows)==60 and all(r['status'] in ('succeeded','filtered') for r in rows)
    write_json(out/'STATUS.json',status)
    atomic_write_text(out/'DECISION_REPORT.md','# Controlled comparison status\n\n'+json.dumps(status,indent=2)+'\n\nMask IoU is agreement with reviewed edit masks, not try-on accuracy. No full bridal evaluation or physical sizing evidence exists in these upper-body cases. Do not choose fine-tuning solely from visual appeal.\n')
    return status
