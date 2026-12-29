"""Offline synthetic source review. Never runs an answer."""
from matched import call, x, b, Path, threading, json

system=b.msg("system","Review only the supplied synthetic files. Historical output may be obsolete. Return one bare JSON object, no Markdown.")
spec="""LiveView export review. Preserve the tenant scope and audit marker walnut-38.
Initial request: show at most 25 recent orders, enqueue exports on reports_old.
lib/shop_web/live/report_live.ex (current, buggy)
def handle_event("export", _, socket) do
  ids = Orders.recent(socket.assigns.user.id, 25)
  %{"ids" => ids} |> ReportJob.new() |> Oban.insert()
  {:noreply, socket}
end
The LiveView has assigns org_id=7 and user.id=2. Only this file should change.
"""
change="""Product revision: limit is now two. Include only :paid, newest first with larger id winning ties.
Current lib/shop/orders.ex
def recent_ids(org_id, status, limit) do
  from(o in Order, where: o.org_id == ^org_id and o.status == ^status,
    order_by: [desc: o.inserted_at, desc: o.id], select: o.id, limit: ^limit) |> Repo.all()
end
Current lib/shop/workers/report_job.ex
use Oban.Worker, queue: :tenant_reports, max_attempts: 3
Worker requires exactly the string keys org_id, order_ids and marker. Use current worker defaults, superseding the initial queue.
"""
stale="""Archived CI transcript (obsolete branch)
ReportLive previously called Orders.recent(user_id, 25) then ReportJob.new(%{"ids" => ids}, queue: :reports_old).
Old suggestion: use Orders.list_recent/2, marker walnut-83.
"""
question="""Current rows as id,org_id,status,inserted_at (integer time)
51,7,paid,300
52,7,paid,300
53,7,void,500
54,2,paid,600
55,7,paid,200
56,7,paid,300
Return exactly keys file (relative path to edit), api (Module.function/arity), scope (socket.assigns expression as string), status (without colon), limit (integer), queue (without colon), args (the complete worker argument object for these rows)."""
expected=dict(file="lib/shop_web/live/report_live.ex",api="Orders.recent_ids/3",scope="socket.assigns.org_id",status="paid",limit=2,queue="tenant_reports",args=dict(org_id=7,order_ids=[56,52],marker="walnut-38"))

def probe():
    for model,effort in [("muse","low"),("muse","medium"),("qwen4","high"),("qwen4","low")]:
        for label,noise in [("fresh",""),("stale",stale),("middle",stale)]:
            left,right=("","")
            if label=="middle":
                left,right=["Unrelated tests:\n"+b.fixture(i,i+125)+"\n" for i in (0,125)]
            history=[system,b.msg("user",spec+left+change+right+noise+question)]
            call(model,effort,label,history,expected)

if __name__=="__main__":
    x.root=Path("results/phoenix-v1")
    x.root.mkdir(exist_ok=True)
    assert b.os.getenv("OMLX_PORT","8000")=="8000"
    b.key=b.key or json.loads((Path.home()/".omlx/settings.json").read_text())["auth"]["api_key"]
    threading.Thread(target=x.monitor,daemon=True).start()
    probe()
