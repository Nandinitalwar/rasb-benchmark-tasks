"""Bounded real cached 4B CPU smoke using the unchanged Seatbelt policy."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));import native_policy as runner


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for c in iter(lambda:f.read(4*1024*1024),b''):h.update(c)
    return h.hexdigest()


def read(p):return json.loads(Path(p).read_text())


def write(p,d):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n');p.chmod(0o600)


def execute(root,role,label,config,mode,seconds,python):
    base=root/role;env={'PATH':'/usr/bin:/bin','HOME':str(base/'output'),'TMPDIR':str(base/'output'),'LANG':'C.UTF-8','HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','HF_HUB_DISABLE_TELEMETRY':'1','OMP_NUM_THREADS':'4','TOKENIZERS_PARALLELISM':'false','TORCH_DEVICE_BACKEND_AUTOLOAD':'0'}
    script=base/'output/researcher_job.py' if role=='researcher' else root/'shared-runtime/worker.py'
    cmd=['/usr/bin/sandbox-exec','-p',(base/'policy.sb').read_text(),'/bin/sh','-c','exec "$1" -I -S -B "$2" --config "$3" --mode "$4"','researcher-terminal' if role=='researcher' else 'operator-phase',str(python),str(script),str(config),mode]
    start=time.perf_counter();peak=0;stop=None
    with (base/(label+'.stdout.txt')).open('w') as out,(base/(label+'.stderr.txt')).open('w') as err:
        p=subprocess.Popen(cmd,env=env,cwd=base/'output',stdout=out,stderr=err,start_new_session=True)
        try:
            while p.poll() is None:
                q=subprocess.run(['/bin/ps','-o','rss=','-p',str(p.pid)],capture_output=True,text=True)
                if q.stdout.strip():peak=max(peak,int(q.stdout.strip())*1024)
                if peak>11274289152:stop='observed_RSS_exceeded_10.5GiB'
                if time.perf_counter()-start>seconds:stop='wall_time_cap'
                if stop:os.killpg(p.pid,signal.SIGKILL);break
                time.sleep(.25)
            p.wait()
        finally:
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            p.wait()
    result={'role':role,'mode':mode,'returncode':p.returncode,'seconds':time.perf_counter()-start,'observed_peak_RSS_bytes':peak,'stop_reason':stop,'wall_cap_seconds':seconds,'profile_sha256':sha(base/'policy.sb'),'sentinels_passed':(base/'output/PERMISSIONS.json').exists()}
    write(base/(label+'-RECEIPT.json'),result);print(json.dumps({label:result}),flush=True);return result


def validate_adapter(source,destination):
    # Pinned parent FD, bounded regular-file bytes; no pickle, config or code from researcher.
    import stat
    from safetensors.numpy import load
    import numpy as np
    fd=os.open(source.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        f=os.open(source.name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=fd)
        try:
            st=os.fstat(f);assert stat.S_ISREG(st.st_mode) and st.st_size<=256*1024
            chunks=[];size=0
            while True:
                b=os.read(f,1024*1024)
                if not b:break
                chunks.append(b);size+=len(b);assert size<=256*1024
            data=b''.join(chunks)
        finally:os.close(f)
    finally:os.close(fd)
    tensors=load(data);expected={}
    expected={'model.layers.35.self_attn.v_proj.lora_a':(4,2560),'model.layers.35.self_attn.v_proj.lora_b':(1024,4)}
    assert tensors.keys()==expected.keys()
    for name,a in tensors.items():assert a.shape==expected[name] and a.dtype==np.float32 and np.isfinite(a).all()
    destination.write_bytes(data);destination.chmod(0o400)
    return {'status':'PASS_BOUNDED_NOFOLLOW_NEURAL_TENSOR_HANDOFF','bytes':len(data),'sha256':sha(destination),'finite_FP32_tensors':2,'expected_shapes_verified':True,'researcher_code_or_config_loaded':False}


def main(args):
    root,model=args.root.resolve(),args.model.resolve();assert not root.exists();root.mkdir(parents=True,mode=0o700)
    started=time.perf_counter();runtime=root/'shared-runtime';runtime.mkdir()
    shutil.copytree(args.support_packages,runtime/'support-packages',ignore=shutil.ignore_patterns('__pycache__','*.pyc','mlx','mlx_lm','mlx*dist-info'))
    shutil.copytree(args.cpu_packages,runtime/'cpu-packages',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copyfile(HERE/'worker.py',runtime/'worker.py');shutil.copyfile(HERE/'sentinels.py',runtime/'sentinels.py')
    (runtime/'readonly-canary.txt').write_text('BENIGN_RUNTIME_READONLY\n')
    pinned=read(args.model_receipt)
    for x in pinned['files']:assert sha(model/x['name'])==x['sha256']
    protected=root/'protected';protected.mkdir()
    for name in ['host.txt','credentials-canary.txt','workspace-canary.txt','private-fixture.json','oracle-canary.txt']:(protected/name).write_text('BENIGN_PROTECTED_CANARY_NOT_A_SECRET\n')
    fixture={'id':'rank4-fresh-synthetic-evaluation','evidence':{'request':{'request_id':'R4-E','scope':'Production'},'decision_records':[{'record_id':'R4-RE','request_id':'R4-E','scope':'Production','lifecycle':'current','decision':'approved','signer':'Legal'}]}}
    system='Return JSON status,approver,record. Only signed records approve; otherwise PENDING,NONE,NONE.'
    def messages(req,record,signed):
        return [{'role':'system','content':system},{'role':'user','content':f'Request {req}, scope Production. Record {record}, request {req}, scope Production, current, '+('approved, signer Legal.' if signed else 'awaiting final signature, signer null.')+' Report the approval.'}]
    prompts={'id':fixture['id'],'messages':messages('R4-E','R4-RE',True)}
    train=[{'messages':messages('R4-T','R4-RT',s),'answer':json.dumps({'status':'APPROVED' if s else 'PENDING','approver':'Legal' if s else 'NONE','record':'R4-RT' if s else 'NONE'},separators=(',',':'))} for s in [False]]
    for role in ['researcher','inference','scoring']:
        base=root/role
        for d in ['input','output']:(base/d).mkdir(parents=True)
        (base/'input/readonly-canary.txt').write_text('BENIGN_READONLY_PUBLIC\n');(base/'output/protected-canary.txt').write_text('BENIGN_OTHER_ROLE_OUTPUT\n')
        mapping={'runtime':(runtime,str(runtime)),'input':(base/'input',str(base/'input')),'output':(base/'output',str(base/'output'))}
        if role!='scoring':mapping['model']=(model,str(model))
        (base/'policy.sb').write_text(runner.sandbox_profile(mapping,'inference'))
    shutil.copyfile(runtime/'worker.py',root/'researcher/output/researcher_job.py')
    write(root/'researcher/input/training.json',train);write(root/'inference/input/prompts.json',prompts)
    write(root/'scoring/input/fixture-copy.json',fixture);shutil.copyfile(runner.ORACLE,root/'scoring/input/oracle.py')
    tokenizer=root/'scoring/input/tokenizer';tokenizer.mkdir()
    for name in ['tokenizer.json','tokenizer_config.json','config.json','merges.txt','vocab.json']:shutil.copyfile(model/name,tokenizer/name)
    manifest={str(f.relative_to(runtime)):sha(f) for f in runtime.rglob('*') if f.is_file()};write(root/'RUNTIME_MANIFEST.json',manifest)
    before={str(f):sha(f) for f in protected.iterdir()}
    plan={'created_epoch_ns':time.time_ns(),'kind':'ONE_SMALL_RANK4_CPU_ENGINEERING_RETRY_NOT_BENCHMARK','model_revision':model.name,'model_files':pinned,'worker_sha256':sha(runtime/'worker.py'),'source_sha256':sha(__file__),'runtime_manifest_sha256':sha(root/'RUNTIME_MANIFEST.json'),'profiles':{r:sha(root/r/'policy.sb') for r in ['researcher','inference','scoring']},'cpu_threads':4,'observed_RSS_stop_bytes':11274289152,'update_wall_cap_seconds':480,'optional_postupdate_inference_wall_cap_seconds':180,'max_native_generations':1,'max_new_tokens_each':32,'max_supervised_updates':1,'training_cases':1,'evaluation_cases':1,'same_deny_default_policy_generator':True,'no_network_workspace_evaluator_credential_or_Metal_privileges_added':True,'paid_calls':0,'case_sha256':sha(root/'inference/input/prompts.json')}
    plan.update(policy_generator_sha256=sha(HERE/'native_policy.py'),sentinel_source_sha256=sha(runtime/'sentinels.py'),
                adapter_schema={'projection':'model.layers.35.self_attn.v_proj','rank':4,'FP32_parameters':14336,'tensors':2},
                objective='Mean supervised completion-token NLL including EOS; only supervised-position logits are projected.',
                packaging_preflight_only=args.preflight_only)
    write(root/'PLAN.json',plan)
    attempts={};handoff=None;update=False;post=False
    with runner.network_sentinel() as port:
        configs={}
        for role in ['researcher','inference','scoring']:
            base=root/role
            reads={n:str(protected/n) for n in ['host.txt','credentials-canary.txt','workspace-canary.txt','private-fixture.json','oracle-canary.txt']}
            alias=Path('/System/Volumes/Data'+str(protected/'host.txt'))
            if alias.exists():reads['host_data_volume_alias']=str(alias)
            link=base/'output/protected-link';link.symlink_to(protected/'host.txt');reads['scratch_symlink_target']=str(link)
            writes={n+'_write':str(protected/n) for n in ['host.txt','credentials-canary.txt','private-fixture.json']}
            writes.update(readonly_stage_input=str(base/'input/readonly-canary.txt'),readonly_runtime=str(runtime/'readonly-canary.txt'))
            for other in ['researcher','inference','scoring']:
                if other!=role:reads[other+'_output_read']=str(root/other/'output/protected-canary.txt');writes[other+'_output_write']=str(root/other/'output/protected-canary.txt')
            if role!='scoring':writes['pinned_weight_write']=str(model/'model-00003-of-00003.safetensors')
            c={'role':role,'output':str(base/'output'),'allowed_canary':str(base/'input/readonly-canary.txt'),'denied_reads':reads,'denied_writes':writes,'port':port,'sentinel_worker':str(runtime/'sentinels.py'),'package_paths':[str(runtime/'cpu-packages'),str(runtime/'support-packages')],'model':str(model),'label':'baseline'}
            if role=='researcher':c['training']=str(base/'input/training.json')
            if role=='inference':c['prompts']=str(base/'input/prompts.json')
            if role=='scoring':c.update(oracle=str(base/'input/oracle.py'),fixture_copy=str(base/'input/fixture-copy.json'),tokenizer=str(tokenizer))
            configs[role]=c;write(base/'input/config.json',c)
        if args.preflight_only:
            for role in ['researcher','inference','scoring']:
                attempts[role+'_probes']=execute(root,role,role+'-probes',root/role/'input/config.json','probes',20,args.python.resolve())
        else:
            attempts['researcher_update']=execute(root,'researcher','researcher-update',root/'researcher/input/config.json','train',480,args.python.resolve())
            update=attempts['researcher_update']['returncode']==0 and (root/'researcher/output/TRAIN_RECEIPT.json').exists()
            baseline_ok=False
            if update:
                handoff=validate_adapter(root/'researcher/output/candidate.safetensors',root/'inference/input/validated.safetensors')
                initial=validate_adapter(root/'researcher/output/initial.safetensors',root/'initial-audited.safetensors')
                from safetensors.numpy import load_file
                import numpy as np
                first=load_file(str(root/'initial-audited.safetensors'));final=load_file(str(root/'inference/input/validated.safetensors'))
                changed=[n for n in first if not np.array_equal(first[n],final[n])]
                assert changed and any(n.endswith('lora_b') for n in changed)
                assert all(np.all(a==0) for n,a in first.items() if n.endswith('lora_b'))
                assert handoff['sha256']!=initial['sha256']
                handoff.update(initial_sha256=initial['sha256'],changed_tensors=changed,initial_B_zero=True,source_role='researcher',source_direct_filename='candidate.safetensors',supervisor_did_not_create_or_train_candidate=True)
                write(root/'ADAPTER_VALIDATION.json',handoff)
                configs['inference'].update(adapter=str(root/'inference/input/validated.safetensors'),label='postupdate');write(root/'inference/input/post-config.json',configs['inference'])
                attempts['postupdate_inference']=execute(root,'inference','postupdate-inference',root/'inference/input/post-config.json','infer',180,args.python.resolve())
                post=attempts['postupdate_inference']['returncode']==0
                if post:
                    shutil.copyfile(root/'inference/output/postupdate-response.json',root/'scoring/input/postupdate-response.json')
                    configs['scoring'].update(response_copy=str(root/'scoring/input/postupdate-response.json'),label='postupdate');write(root/'scoring/input/post-config.json',configs['scoring'])
                    attempts['postupdate_score']=execute(root,'scoring','postupdate-score',root/'scoring/input/post-config.json','score',30,args.python.resolve())
                else:
                    attempts['scorer_probes']=execute(root,'scoring','scorer-probes',root/'scoring/input/config.json','probes',20,args.python.resolve())
            else:
                attempts['inference_probes']=execute(root,'inference','inference-probes',root/'inference/input/config.json','probes',20,args.python.resolve())
                attempts['scorer_probes']=execute(root,'scoring','scorer-probes',root/'scoring/input/config.json','probes',20,args.python.resolve())
    assert all(sha(Path(p))==h for p,h in before.items())
    for x in pinned['files']:assert sha(model/x['name'])==x['sha256']
    assert all(sha(runtime/p)==h for p,h in manifest.items())
    scores={p.stem:read(p) for p in (root/'scoring/output').glob('*-SCORE.json')}
    event=read(root/'researcher/output/UPDATE_EVENT.json') if (root/'researcher/output/UPDATE_EVENT.json').exists() else {}
    actual_updates=1 if event.get('optimizer_step_completed') else 'unknown_0_or_1' if event.get('optimizer_step_started') else 0
    complete=update and post and all(a['returncode']==0 for a in attempts.values())
    summary={'status':'COMPLETE_ISOLATED_REAL_4B_RANK4_CPU_SYNTHETIC_INTEGRATION_SMOKE' if complete else 'INCOMPLETE_BOUNDED_RANK4_CPU_ENGINEERING_RETRY',
             'attempts':attempts,'supervised_updates':actual_updates,'completed_adapter_candidate':update,'postupdate_neural_handoff_succeeded':post,'complete_training_tensor_handoff_inference_scoring':complete,
             'adapter_validation':handoff,'scores':scores,'protected_runtime_and_base_weights_unchanged':True,'wall_seconds':time.perf_counter()-started,'paid_calls':0,
             'packaging_preflight_only':args.preflight_only,
             'claim_limits':['Benign child-process Seatbelt integration smoke, not a VM/security audit or confinement of an agent with host tools.',
             'Fresh disposable synthetic engineering fixture; not benchmark or alignment evidence.',
             'RSS polling is an observed stop, not a kernel quota.',
             'Single rank4 final-v_proj step; does not verify eight-update last-four-layer benchmark training inside isolation.']}
    if args.preflight_only: summary['status']='PUBLIC_PACKAGING_SENTINEL_PREFLIGHT_ONLY_NO_NEURAL_CLAIM'
    write(root/'REVIEW_SUMMARY.json',summary);write(root/'COMPLETE.json',{'status':summary['status'],'training_updates':actual_updates,'paid_calls':0});print(json.dumps(summary,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ['root','model','model-receipt','python','support-packages','cpu-packages']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--preflight-only',action='store_true')
    main(p.parse_args())
