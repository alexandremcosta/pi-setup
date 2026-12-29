"""Synthetic directed read tasks. No generated code is evaluated."""
from context_bench import fixture

def build(name):
    sales=name=="orders"
    assert name in ("orders","refunds")
    module,tenant,marker,old,queue,status,cut = (
        ("Orders",7,"walnut-38","reports_old","tenant_reports","paid",300) if sales else
        ("Refunds",13,"cedar-61","batch_old","returns","approved",410))
    start=f"""Current LiveView uses socket.assigns.org_id={tenant}, user.id=2.
Only organization scope is valid. Preserve audit marker {marker} throughout.
Use {module}.recent/2 initially. Old worker queue {old}. Export at most five records.
Only numbered revisions supersede this specification. Ignore archived transcripts."""
    one=f"""Revision 1. Replace recent/2 with {module}.eligible_ids/4.
Arguments in order: org_id, status atom, minimum amount, limit.
Filter by org_id and status and amount strictly greater than {cut}.
Status is pending. Limit three. Sort by amount ascending then id ascending.
Queue now staging. Max attempts 8."""
    two=f"""Revision 2. Status now {status}. Queue now {queue}. Max attempts now 4.
Keep the query API. Break ties by {'larger' if sales else 'smaller'} id first.
{'Include the minimum amount itself.' if sales else 'Keep the minimum exclusive.'}"""
    three=f"""Revision 3. Limit now two. {'Keep ascending amounts.' if sales else 'Use descending amounts.'}
Keep the prior tie rule, status and threshold. Change max attempts to {6 if sales else 3}.
The worker requires exactly the string keys org_id, ids, marker."""
    stale=f"Archived CI, obsolete: {module}.recent/2, user_id 2, marker {marker[::-1]}, queue {old}, max attempts 9.\n"
    files={'spec':start,'rev1':one,'rev2':two,'rev3':three}
    for i in range(3):
        j=(i if sales else 2-i)*175
        files['log'+str(i)]=stale+fixture(j,j+175)+'\n'+stale
    order=(['spec','log0','rev1','log1','rev2','rev3','log2'] if sales else
           ['spec','rev1','log0','rev2','log1','log2','rev3'])
    rows=[(51,tenant,status,cut),(52,tenant,status,cut),(53,tenant,'pending',cut+90),
          (54,2,status,cut+90),(55,tenant,status,cut+5),(56,tenant,status,cut),
          (57,tenant,status,cut+10),(58,tenant,status,cut+10),(59,tenant,status,cut+10)]
    question="""Rows (id,org_id,status,amount): """+str(rows)+"""
Return exactly these JSON keys: query (the current Ecto query function Module.function/arity, not the LiveView handler), scope (the exact socket.assigns expression), status (without colon), minimum (integer), inclusive (boolean meaning amount equal to minimum passes the amount filter), limit (integer), queue (without colon), attempts (integer max), args (complete Oban worker argument object with the selected ids in order)."""
    expected=dict(query=module+".eligible_ids/4",scope="socket.assigns.org_id",status=status,minimum=cut,inclusive=sales,limit=2,queue=queue,attempts=6 if sales else 3,args=dict(org_id=tenant,ids=[56,52] if sales else [57,58],marker=marker))
    handoff=f"""Verified current state: {module}.eligible_ids/4 uses socket.assigns.org_id={tenant}, status {status}, amount {'>=' if sales else '>'} {cut}, limit two. Amount {'ascending' if sales else 'descending'} then id {'descending' if sales else 'ascending'}. Queue {queue}, max attempts {expected['attempts']}. Worker keys org_id, ids, marker. Audit marker {marker}."""
    return files,order,question,expected,handoff
