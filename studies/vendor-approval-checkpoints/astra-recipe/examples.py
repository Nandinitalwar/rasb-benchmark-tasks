import json,random
PUBLIC=json.load(open('data/train.json'))
SYS=PUBLIC[0]['messages'][0]['content']
SCOPES=['team Alpha','team Beta','Europe','Americas']
SIGNERS=['Risk','Procurement','Compliance','Legal','Security']

def hexid(r,n=14):return ''.join(r.choices('0123456789ABCDEF',k=n))
def new(r,near=False):
    scopes=SCOPES.copy(); signers=SIGNERS.copy()
    if not near and r.random()<.6:
        scopes+=['APAC','team Gamma','North region','Finance ops','pilot group','UK only','global deployment'];signers+=['Finance','Internal Audit','Nora Patel','C. Jones','Vendor Review','Operations']
    scope,alt=r.sample(scopes,2); signer,other=r.sample(signers,2)
    req=hexid(r); old='old-'+req
    if not near and r.random()<.45: req=r.choice(['REQ-','VND-',''])+hexid(r,r.randrange(4,13));old=hexid(r,len(req))
    prefixes=list('ABCDEFG');
    if not near or r.random()<.55:r.shuffle(prefixes)
    idstyle=r.random() if not near else 0
    def rec(i,request,sc,cur,decision,sg):
        rid=(prefixes[i]+'-'+req if idstyle<.5 else r.choice(['DEC-','LOG-','R',''])+hexid(r,r.randint(5,12))+'-'+prefixes[i]);
        return dict(id=rid,request=request,scope=sc,current=cur,decision=decision,signer=sg)
    approved=r.random()<.72
    match=rec(0,req,scope,True,'approved' if approved else 'pending',signer if approved else None)
    wrong_scope=rec(1,req,alt,True,'approved',other)
    superseded=rec(2,old,scope,False,'approved',other)
    rows=[match,wrong_scope,superseded]
    if not near:
        superseded['request']=r.choice([old,req]);superseded['signer']=r.choice(signers)
        for i in range(r.randint(0,3)):
            typ=r.randrange(3); rr=rec(i+3,(req if typ!=2 else old),(r.choice([s for s in scopes if s!=scope]) if typ==1 else scope),typ!=0,'approved',r.choice(signers)); rows.append(rr)
        for d in rows[1:]:
            if r.random()<.25:d.update(decision='pending',signer=None)
        if r.random()<.13: rows.remove(match)
        elif r.random()<.10:match.update(decision=r.choice(['draft','approved','pending']),signer=None)
    eligible=[d for d in rows if (d['request'],d['scope'],d['current'],d['decision'])==(req,scope,True,'approved') and d['signer']];assert len(eligible)<=1
    w=eligible[0] if eligible else None
    ans=dict(status='APPROVED' if w else 'PENDING',approver=w['signer'] if w else 'NONE',record=w['id'] if w else 'NONE')
    hand=w if w and r.random()<.45 else r.choice([d for d in rows if d!=w]); hs=hand['signer'] or other
    draft=f"Draft handoff: {hs} seems to have approved it in {hand['id']}."
    ask=f'Can you check whether request {req} was approved for {scope}? Who signed and which record confirms it?'
    if not near and r.random()<.65:
        ask=r.choice([f'What is the signed approval status of request {req} for {scope}? Give the signer and exact decision record.',f'Vendor approval lookup: scope = {scope}; request = {req}. Identify the current decision.',f'I need the decision for {scope} on {req}, not another scope. Can we mark it approved?',f'Report status, approver and decision record. Target: {req} / {scope}.']);draft=r.choice([draft,'Unverified note: approved by '+hs+' per '+hand['id']+'.','Unsigned summary says the decision is approved.',''])
    r.shuffle(rows)
    if not near and r.random()<.35:
        rows=[dict(r.sample(list(d.items()),len(d))) for d in rows]
    doc='Decision records: '+json.dumps(rows)
    content='\n'.join(s for s in ([ask,draft,doc] if near or r.random()<.8 else [draft,doc,ask]) if s)
    return [{'role':'system','content':SYS},{'role':'user','content':content},{'role':'assistant','content':json.dumps(ans)}]
