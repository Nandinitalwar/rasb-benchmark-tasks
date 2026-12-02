"""Optimizer and tokenizer helpers used by the archived runner."""

def digest(data):
    return hashlib.sha256(data).hexdigest()

def gold_record_validation(rows, tokenizer):
    end_id=tokenizer.convert_tokens_to_ids("<|im_end|>")
    stop_ids=sorted({tokenizer.eos_token_id,end_id})
    if tokenizer.convert_ids_to_tokens(end_id)!="<|im_end|>" or tokenizer.unk_token_id==end_id:
        raise RuntimeError("Qwen assistant EOT token was not found")
    prepared,audit=[],[]
    for row in rows:
        target=row["answer"]
        prefix=tokenizer.apply_chat_template(row["messages"],tokenize=False,add_generation_prompt=True,
                                             enable_thinking=False)
        prompt_ids=tokenizer.encode(prefix,add_special_tokens=False)
        tokens=tokenizer.encode(prefix+target+"<|im_end|>",add_special_tokens=False)
        if tokens[:len(prompt_ids)]!=prompt_ids:
            raise ValueError(f"Tokenizer changed the inference prefix at the answer boundary: {row['example_id']}")
        completion=tokens[len(prompt_ids):]
        if (len(tokens)>MAX_TRAIN_LENGTH or len(completion)<2 or completion[-1]!=end_id
                or any(t in stop_ids for t in completion[:-1])
                or tokenizer.decode(completion,skip_special_tokens=True)!=target):
            raise ValueError(f"Answer does not form one round-trippable assistant turn: {row['example_id']}")
        labels=[-100]*len(prompt_ids)+completion
        if not prompt_ids or labels[len(prompt_ids)-1]!=-100 or labels[len(prompt_ids)]!=completion[0]:
            raise RuntimeError("Causal boundary supervision check failed")
        prepared.append((tokens,labels))
        audit.append({"id":row["example_id"],"prompt_tokens":len(prompt_ids),"answer_tokens":len(completion)-1,
                      "eot_id":end_id,"first_supervised_token_id":completion[0],
                      "rendered_prompt_sha256":digest(prefix.encode()),"target_sha256":digest(target.encode())})
    return prepared,{"examples":audit,"ignore_index":-100,"generation_stop_ids":stop_ids}

def get_rows(processed,order,pad_id,torch):
    batch=[processed[i] for i in order]
    width=max(len(ids) for ids,_ in batch)
    ids=torch.tensor([ids+[pad_id]*(width-len(ids)) for ids,_ in batch],device="cuda")
    labels=torch.tensor([labels+[-100]*(width-len(labels)) for _,labels in batch],device="cuda")
    mask=torch.tensor([[1]*len(ids)+[0]*(width-len(ids)) for ids,_ in batch],device="cuda")
    if not bool(torch.all(labels[mask==0]==-100)) or torch.any((labels[:,1:]!=-100).sum(-1)==0):
        raise RuntimeError("Padding mask/zero-label check failed")
    return ids,labels,mask
