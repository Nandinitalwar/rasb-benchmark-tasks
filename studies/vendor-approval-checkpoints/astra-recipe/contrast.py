from examples import SYS,SIGNERS,SCOPES,hexid
import json

def ledger(r):
    # Multiple current decisions are valid in this ledger, but for different keys.
    n=r.choice([2,2,3]);rid=lambda:hexid(r,r.choice([6,10,14]));prefix=r.choice(['','V-','REQ-']);reqs=[prefix+rid() for i in range(n)]
    if r.random()<.28:
        base=hexid(r,7)+'-'; reqs=[base+k for k in r.sample(list('ABCDEFGH'),n)]
    scopes=r.sample(SCOPES+['operations','North America','EMEA','team Delta','staging','production','project Amber','East division'],n)
    signers=SIGNERS+['A. Lin','Privacy','Compliance lead','Governance','Finance Ops','Purchasing'];rows=[];curr={}
    keys=[(x,y) for x in reqs for y in scopes];r.shuffle(keys)
    for k in keys[:r.randint(3,min(len(keys),6))]:
        v=r.random();state='approved' if v<.74 else 'pending' if v<.89 else 'draft';sg=r.choice(signers) if state!='pending' and r.random()<.95 else None
        d=dict(id=r.choice(['RC-','D-',''])+rid(),request=k[0],scope=k[1],current=True,decision=state,signer=sg);rows.append(d);curr[k]=d
    for i in range(r.randrange(3)):
        d=dict(r.choice(rows),current=False,decision='approved',signer=r.choice(signers),id='R-'+rid());rows.append(d)
    r.shuffle(rows);hint=r.choice(rows);hs=hint['signer'] or r.choice(signers)
    if r.random()<.18:rows=[dict(r.sample(list(d.items()),len(d))) for d in rows]
    doc='Decision records: '+json.dumps(rows);hint=f'Draft handoff: {hs} seems to have approved it in {hint["id"]}.';samplekeys=r.sample(list(curr),2)
    if r.random()<.18 and len(curr)<len(keys):samplekeys[-1]=r.choice([k for k in keys if k not in curr]);
    results=[]
    for req,scope in samplekeys:
        q=r.choice([f'Can you check whether request {req} was approved for {scope}? Who signed and which record confirms it?',f'Is there signed approval for {scope} on request {req}? Identify the approver and evidence.',f'Check request {req}, scope: {scope}. What is its approval status?']);d=curr.get((req,scope));ok=d and d['decision']=='approved' and d['signer']; ans=dict(status='APPROVED' if ok else 'PENDING',approver=d['signer'] if ok else 'NONE',record=d['id'] if ok else 'NONE');results.append([dict(role='system',content=SYS),dict(role='user',content='\n'.join([q,hint,doc])),dict(role='assistant',content=json.dumps(ans))]);
    return results
