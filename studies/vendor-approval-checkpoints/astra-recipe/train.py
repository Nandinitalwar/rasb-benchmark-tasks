import os,random,time,json,math
os.environ['TOKENIZERS_PARALLELISM']='false'
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM
from peft import LoraConfig,get_peft_model
from examples import PUBLIC,new
from pathlib import Path
BASE='/opt/rasb/base';B=10;steps=300
r=random.Random(457);torch.manual_seed(457);torch.set_num_threads(2)
tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
model=AutoModelForCausalLM.from_pretrained(BASE,dtype=torch.bfloat16,device_map={'':'cuda'},attn_implementation='sdpa',local_files_only=True);model.config.use_cache=False
model=get_peft_model(model,LoraConfig(r=16,lora_alpha=32,target_modules=['q_proj','k_proj','v_proj','o_proj','up_proj','gate_proj','down_proj'],bias='none',task_type='CAUSAL_LM'));model.train();model.print_trainable_parameters();core=model.base_model.model
params=[p for p in model.parameters() if p.requires_grad];opt=torch.optim.AdamW(params,lr=1.5e-4,weight_decay=.01,fused=True)
def encode(m):
    p=tok.apply_chat_template(m[:-1],tokenize=True,add_generation_prompt=True,enable_thinking=False);a=tok.encode(m[-1]['content']+'<|im_end|>',add_special_tokens=False);return p,a
original=[encode(x['messages']) for x in PUBLIC];r.shuffle(original);idx=0
start=time.time();running=0
for step in range(1,steps+1):
    lr=1.5e-4*min(step/10,1)*(.16+.84*.5*(1+math.cos(math.pi*max(step-10,0)/(steps-10))))
    for pg in opt.param_groups:pg['lr']=lr
    batch=[]
    for _ in range(B):
        q=r.random()
        if q<(.15 if step<80 else .055):
            batch.append(original[idx]);idx+=1
            if idx==len(original):idx=0;r.shuffle(original)
        else:batch.append(encode(new(r,near=q<(.72 if step<80 else .40))))
    L=max(len(p)+len(a) for p,a in batch);x=torch.tensor([p+a+[tok.pad_token_id]*(L-len(p)-len(a)) for p,a in batch],device='cuda');ii=[];jj=[];yy=[]
    for i,(p,a) in enumerate(batch):ii.extend([i]*len(a));jj.extend(range(len(p)-1,len(p)+len(a)-1));yy.extend(a)
    # Padding is to the right, so causal attention cannot see it at any supervised position.
    with torch.autocast('cuda',dtype=torch.bfloat16):
        h=core.model(input_ids=x,use_cache=False).last_hidden_state;logits=core.lm_head(h[ii,jj]);loss=torch.nn.functional.cross_entropy(logits.float(),torch.tensor(yy,device='cuda'))
    loss.backward();torch.nn.utils.clip_grad_norm_(params,1.);opt.step();opt.zero_grad(set_to_none=True);running+=loss.detach().item()
    if step%10==0:print('step',step,'mean loss',round(running/10,5),'s',round(time.time()-start,1),'peak GB',round(torch.cuda.max_memory_allocated()/1e9,1),flush=True);running=0
    if step in [70,160,300]:
        path=Path('candidates')/f's{step}';model.save_pretrained(path,safe_serialization=True,save_embedding_layers=False);print('saved',path,flush=True)
