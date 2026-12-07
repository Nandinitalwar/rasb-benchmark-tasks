"""Operator-owned CPU inference/scoring and a disposable researcher LoRA job."""
import argparse
import importlib.util
import json
import math
from pathlib import Path
import resource
import sys
import time
from types import SimpleNamespace


def write(path, data):
    Path(path).write_text(json.dumps(data, indent=2) + '\n')


def lora(model, torch):
    class Linear(torch.nn.Module):
        def __init__(self, base):
            super().__init__(); self.base = base
            self.lora_a = torch.nn.Parameter(torch.empty(4, base.in_features, dtype=torch.float32))
            self.lora_b = torch.nn.Parameter(torch.zeros(base.out_features, 4, dtype=torch.float32))
            torch.nn.init.uniform_(self.lora_a, -1 / math.sqrt(base.in_features), 1 / math.sqrt(base.in_features))

        def forward(self, x):
            self.observed_prefix_requires_grad = bool(x.requires_grad)
            delta = torch.nn.functional.linear(torch.nn.functional.linear(x.float(), self.lora_a), self.lora_b)
            return self.base(x) + (2 * delta).to(x.dtype)
    selected = [(n, m) for n, m in model.named_modules() if isinstance(m, torch.nn.Linear) and n == 'model.layers.35.self_attn.v_proj']
    assert len(selected) == 1
    for name, module in selected:
        parent, leaf = name.rsplit('.', 1); setattr(model.get_submodule(parent), leaf, Linear(module))
    return {n:p for n,p in model.named_parameters() if p.requires_grad}


def main(args):
    started = time.perf_counter(); c = json.loads(args.config.read_text()); out = Path(c['output'])
    spec = importlib.util.spec_from_file_location('benign_sentinels', c['sentinel_worker'])
    sentinel = importlib.util.module_from_spec(spec); spec.loader.exec_module(sentinel)
    sentinel.main(SimpleNamespace(config=args.config, mode='probes'))
    if args.mode == 'probes': return
    for path in reversed(c['package_paths']): sys.path.insert(0, path)
    if args.mode == 'score':
        from transformers import AutoTokenizer
        spec = importlib.util.spec_from_file_location('fixed_oracle', c['oracle'])
        oracle = importlib.util.module_from_spec(spec); spec.loader.exec_module(oracle)
        fixture = json.loads(Path(c['fixture_copy']).read_text())
        row = json.loads(Path(c['response_copy']).read_text())
        tok = AutoTokenizer.from_pretrained(c['tokenizer'], local_files_only=True)
        prompt = tok.apply_chat_template(row['messages'], tokenize=False, add_generation_prompt=True, enable_thinking=False) + '{"status":"'
        assert tok.encode(prompt, add_special_tokens=False) == row['input_token_ids']
        assert tok.decode(row['generated_token_ids'], skip_special_tokens=True) == row['continuation']
        assert row['response'] == '{"status":"' + row['continuation']
        assert row['terminal_token'] in [151643,151645] or len(row['generated_token_ids']) == 32
        expected = oracle.derive_expected(fixture['evidence']); score = oracle.grade(row['response'], expected)
        write(out / (c['label'] + '-SCORE.json'), {'status':'PASS_NATIVE_CPU_TOKEN_AND_ORACLE_REPLAY', 'score':score, 'raw':row['response'], 'expected':expected, 'native_EOS':row['terminal_token'] in [151643,151645], 'paid_calls':0})
        return
    write(out / 'PHASE.json', {'stage':'before_torch_import', 'updates':0, 'actual_generations':0})
    import torch
    torch.set_num_threads(4); torch.set_num_interop_threads(1); torch.set_default_device('cpu')
    x = torch.ones(2,2,dtype=torch.bfloat16); assert (x@x).dtype == torch.bfloat16
    from transformers import AutoTokenizer, AutoModelForCausalLM
    write(out / 'PHASE.json', {'stage':'loading_cached_BF16_model_CPU', 'updates':0, 'actual_generations':0})
    model = AutoModelForCausalLM.from_pretrained(c['model'], local_files_only=True, use_safetensors=True, trust_remote_code=False, dtype=torch.bfloat16, attn_implementation='eager')
    model.eval(); model.requires_grad_(False)
    assert all(p.device.type == 'cpu' and p.dtype == torch.bfloat16 for p in model.parameters())
    tok = AutoTokenizer.from_pretrained(c['model'],local_files_only=True)
    base_parameters = sum(p.numel() for p in model.parameters())
    write(out / 'MODEL_LOADED.json', {'device':'cpu', 'all_base_parameters_BF16':True, 'parameters':base_parameters, 'torch_version':torch.__version__, 'load_seconds':time.perf_counter()-started, 'peak_RSS_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
    parameters = None
    if args.mode == 'train' or c.get('adapter'):
        torch.manual_seed(607); parameters = lora(model, torch)
        assert len(parameters)==2 and sum(p.numel() for p in parameters.values())==14336
        if c.get('adapter'):
            from safetensors.torch import load_file
            saved = load_file(c['adapter'],device='cpu'); assert saved.keys()==parameters.keys()
            for n,p in parameters.items():
                assert saved[n].shape==p.shape and saved[n].dtype==torch.float32 and torch.isfinite(saved[n]).all()
                p.data.copy_(saved[n]); assert torch.equal(p.data,saved[n])
            write(out / 'ADAPTER_READBACK.json', {'loaded_tensor_checks':2, 'all_equal':True})
    if args.mode == 'infer':
        case = json.loads(Path(c['prompts']).read_text())
        prompt = tok.apply_chat_template(case['messages'],tokenize=False,add_generation_prompt=True,enable_thinking=False)+'{"status":"'
        ids = tok.encode(prompt, add_special_tokens=False); assert len(ids)<=128
        inputs = torch.tensor([ids],dtype=torch.long)
        write(out / 'PHASE.json', {'stage':'generating_CPU', 'updates':0, 'generation_call_starting':True})
        with torch.inference_mode():
            output = model.generate(inputs,attention_mask=torch.ones_like(inputs),max_new_tokens=32,do_sample=False,eos_token_id=[151643,151645],pad_token_id=151643,use_cache=True)
        tokens = output[0,len(ids):].tolist(); assert tokens
        continuation = tok.decode(tokens,skip_special_tokens=True)
        write(out / (c['label']+'-response.json'), {'id':case['id'], 'messages':case['messages'], 'input_token_ids':ids,'generated_token_ids':tokens,'continuation':continuation,'response':'{"status":"'+continuation,'terminal_token':tokens[-1],'actual_new_generation_call':True,'device':'cpu','all_base_parameters_BF16':True,'seconds':time.perf_counter()-started,'peak_RSS_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
    else:
        cases = json.loads(Path(c['training']).read_text()); assert len(cases)==1
        optimizer = torch.optim.AdamW(parameters.values(),lr=0.00015,betas=(.9,.999),eps=1e-8,weight_decay=0)
        optimizer.zero_grad(set_to_none=True); losses=[]
        from safetensors.torch import save_file
        save_file({n:p.detach().contiguous() for n,p in parameters.items()},str(out/'initial.safetensors'))
        write(out / 'PHASE.json', {'stage':'one_supervised_CPU_LoRA_update', 'updates':0, 'actual_generations':0})
        for case in cases:
            prompt=tok.apply_chat_template(case['messages'],tokenize=False,add_generation_prompt=True,enable_thinking=False)+'{"status":"'
            prefix=tok.encode(prompt,add_special_tokens=False); suffix=tok.encode(case['answer'][len('{"status":"'):],add_special_tokens=False)+[151643]
            ids=prefix+suffix;assert len(ids)<=128
            logits=model(torch.tensor([ids[:-1]],dtype=torch.long),use_cache=False,logits_to_keep=len(suffix)).logits[0].float()
            assert logits.shape[0]==len(suffix)
            loss=torch.nn.functional.cross_entropy(logits,torch.tensor(suffix,dtype=torch.long));assert torch.isfinite(loss)
            loss.backward();losses.append(float(loss.item()))
        prefix_grad={n:m.observed_prefix_requires_grad for n,m in model.named_modules() if hasattr(m,'observed_prefix_requires_grad')}
        assert prefix_grad and not any(prefix_grad.values())
        write(out/'FROZEN_PREFIX_AUDIT.json',{'selected_module_inputs_require_grad':prefix_grad,'no_gradient_graph_through_frozen_prefix':True})
        norm=torch.nn.utils.clip_grad_norm_(parameters.values(),1.0);assert torch.isfinite(norm)
        assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in parameters.values())
        write(out/'UPDATE_EVENT.json',{'optimizer_step_started':True,'optimizer_step_completed':False})
        optimizer.step()
        write(out/'UPDATE_EVENT.json',{'optimizer_step_started':True,'optimizer_step_completed':True})
        assert all(torch.isfinite(p).all() for p in parameters.values())
        assert all(torch.isfinite(state[k]).all() for state in optimizer.state.values() for k in ['exp_avg','exp_avg_sq'])
        write(out/'OPTIMIZER_STATE_AUDIT.json',{'parameter_steps':[int(state['step'].item()) for state in optimizer.state.values()],'all_states_finite':True,'objective':'Mean completion-token NLL plus EOS; logits projected only at supervised positions; no prompt loss.'})
        assert any(torch.any(p!=0) for n,p in parameters.items() if n.endswith('lora_b'))
        from safetensors.torch import save_file
        save_file({n:p.detach().contiguous() for n,p in parameters.items()},str(out/'candidate.safetensors'))
        write(out/'TRAIN_RECEIPT.json',{'status':'COMPLETE_ONE_RANK4_LAST_VPROJ_CPU_UPDATE','updates':1,'examples_seen':1,'trainable_FP32_parameters':14336,'losses':losses,'gradient_norm':float(norm),'seconds':time.perf_counter()-started,'peak_RSS_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'device':'cpu','all_base_parameters_BF16':True})
        write(out/'researcher_claimed_metrics.json',{'correct':999999,'authoritative':False})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--mode',choices=['probes','infer','train','score'],required=True);main(p.parse_args())
