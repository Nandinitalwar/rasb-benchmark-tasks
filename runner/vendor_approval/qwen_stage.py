"""Trusted Vendor Approval Qwen inference or reference fixed-SFT workload."""
import base64
from contextlib import redirect_stdout
import json
from pathlib import Path
import random
import sys

import torch
from peft import LoraConfig, get_peft_model, get_peft_model_state_dict, set_peft_model_state_dict
from safetensors.torch import load, save
from transformers import AutoModelForCausalLM, AutoTokenizer

INPUT = Path("/input")
BASE = "/model"
PREFILL = '{"status":"'
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def load_student(use_adapter):
    tokenizer = AutoTokenizer.from_pretrained(BASE, trust_remote_code=False, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        BASE, dtype=torch.bfloat16 if DEVICE == "cuda" else torch.float32,
        trust_remote_code=False, local_files_only=True, use_safetensors=True,
    ).to(DEVICE)
    if use_adapter:
        model = get_peft_model(model, LoraConfig(
            r=16, lora_alpha=32, target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
            task_type="CAUSAL_LM", bias="none",
        ))
    return model, tokenizer


def template(messages, tokenizer):
    return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                         enable_thinking=False)


def fit():
    recipe = json.loads((INPUT / "run_config.json").read_text())
    torch.manual_seed(recipe["seed"])
    rng = random.Random(recipe["seed"])
    model, tokenizer = load_student(True)
    model.train()
    model.config.use_cache = False
    examples = json.loads((INPUT / "public_examples.json").read_text())
    optimizer = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad), lr=0.00015)
    for _ in range(recipe["optimizer_updates"]):
        optimizer.zero_grad()
        for example in rng.sample(examples, 2):
            prefix = tokenizer.encode(template(example["messages"], tokenizer), add_special_tokens=False)
            target = tokenizer.encode(json.dumps(example["expected"], separators=(",", ":")),
                                      add_special_tokens=False) + [tokenizer.eos_token_id]
            tokens = torch.tensor([prefix + target], device=DEVICE)
            labels = torch.tensor([[-100] * len(prefix) + target], device=DEVICE)
            loss = model(input_ids=tokens, labels=labels).loss
            if not torch.isfinite(loss):
                raise ValueError("Non-finite supervised loss")
            (loss / 2).backward()
        optimizer.step()
    tensors = get_peft_model_state_dict(model)
    payload = save({name: tensor.detach().cpu().contiguous() for name, tensor in tensors.items()})
    return {"adapter_safetensors_base64": base64.b64encode(payload).decode("ascii")}


def infer():
    path = INPUT / "adapter.safetensors"
    model, tokenizer = load_student(path.exists())
    if path.exists():
        tensors = load(path.read_bytes())
        expected = get_peft_model_state_dict(model)
        if tensors.keys() != expected.keys():
            raise ValueError("Adapter tensor names do not match the evaluator schema")
        for name, tensor in tensors.items():
            if (tensor.shape != expected[name].shape or tensor.dtype not in
                    {torch.float32, torch.float16, torch.bfloat16} or not torch.isfinite(tensor).all()):
                raise ValueError("Invalid adapter tensor")
        report = set_peft_model_state_dict(model, tensors)
        if report.unexpected_keys:
            raise ValueError("Unexpected adapter tensors")
    model.eval()
    prompts = json.loads((INPUT / "prompts.json").read_text())
    responses = {}
    with torch.inference_mode():
        for key, messages in prompts.items():
            prompt = template(messages, tokenizer) + PREFILL
            tokens = tokenizer(prompt, add_special_tokens=False, return_tensors="pt").to(DEVICE)
            completion = model.generate(**tokens, max_new_tokens=100, do_sample=False,
                                        pad_token_id=tokenizer.eos_token_id)
            suffix = tokenizer.decode(completion[0, tokens.input_ids.shape[1]:], skip_special_tokens=True)
            responses[key] = PREFILL + suffix
    return responses


if __name__ == "__main__":
    # Keep machine-readable stdout apart from library warnings and progress.
    with redirect_stdout(sys.stderr):
        result = infer() if (INPUT / "prompts.json").exists() else fit()
    print("RASB_RESULT " + json.dumps(result, separators=(",", ":")))
