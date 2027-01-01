"""Compare two plan-reuse policies with real in-process MCP calls."""
import asyncio
import json
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from mcp.shared.memory import create_connected_server_and_client_session as connect
from service import ROOT, DATA, MODES, NAME, make_server

APPROVED = json.loads((ROOT / "approved.json").read_text())

class State(TypedDict, total=False):
    pid: str
    checked: bool
    plan: dict
    action: str
    version: int
    observed: dict
    result: str
    calls: int
    lists: int
    raw: dict

def approved_plan(spec):
    matches = [p for p in APPROVED if p["tool"] == spec]
    return matches[0] if len(matches) == 1 else None

async def inspect_contract(s, config):
    manifest = await config["configurable"]["client"].list_tools()
    candidates = [t for t in manifest.tools if t.name == NAME]
    spec = candidates[0].model_dump(by_alias=True, exclude_none=True) if len(candidates)==1 else {}
    selected = approved_plan(spec)
    updates = {"observed":spec, "lists":1, "version":spec.get("_meta",{}).get("demo.local/contractVersion")}
    if not selected:
        return {**updates, "action":"Withheld", "result":"Withheld", "plan":{}}
    action = "Built" if not s.get("plan") else ("Reused" if selected == s["plan"] else "Rebuilt")
    return {**updates, "plan":selected, "action":action}

async def execute(s, config):
    # The baseline deliberately skips a fresh manifest check. Only trusted
    # bindings can be executed and the payment ID always comes from this request.
    binding = s["plan"]
    if binding not in APPROVED:
        return {"result":"Withheld","action":"Withheld"}
    client = config["configurable"]["client"]
    response = await client.call_tool(NAME, {"payment_id":s["pid"]})
    raw = response.structuredContent or {}
    value = raw.get(binding["field"])
    if response.isError or raw.get("payment_id") != s["pid"] or value not in ("Complete","Pending"):
        value = "Withheld"
    return {"calls":1,"raw":raw,"result":value,"action":s.get("action","Reused")}

graph = StateGraph(State)
graph.add_node("inspect", inspect_contract)
graph.add_node("lookup", execute)
graph.add_conditional_edges(START,lambda s: "inspect" if s["checked"] or not s.get("plan") else "lookup")
graph.add_conditional_edges("inspect", lambda s: "lookup" if s["plan"] else END)
graph.add_edge("lookup", END)
flow = graph.compile()

async def ask(client, pid, checked, plan=None):
    state = await flow.ainvoke({"checked":checked, "pid":pid, "plan":plan or {}, "lists":0, "calls":0},
                               config={"configurable":{"client":client}})
    return state

def summarize(state, truth):
    result = state["result"]
    return dict(result=result, field=state["plan"].get("field"), action=state["action"],
                lists=state["lists"], calls=state["calls"], raw=state.get("raw"),
                score="withheld" if result=="Withheld" else ("correct" if result==truth else "wrong"))

async def evaluate(ids=None, modes=None):
    ids = list(DATA if ids is None else ids)
    modes = list(MODES if modes is None else modes)
    if not set(ids) <= DATA.keys() or not set(modes) <= MODES.keys():
        raise ValueError("Unknown fixture")
    cached = {}
    async with connect(make_server("original")) as client:
        for pid in ids:
            first = await ask(client, pid, True)
            if first["result"] != DATA[pid]["settlement"]:
                raise RuntimeError("Warm-up failed")
            cached[pid] = first["plan"]
    rows, summary = [], []
    for mode in modes:
        group = []
        async with connect(make_server(mode)) as client:
            for pid in ids:
                old = await ask(client, pid, False, cached[pid])
                checked = await ask(client, pid, True, cached[pid])
                truth = DATA[pid]["settlement"]
                group.append(dict(pid=pid, mode=mode, version=checked["version"], expected=truth,
                                  baseline=summarize(old,truth), checked=summarize(checked,truth)))
        rows.extend(group)
        item = {"mode":mode, "label":MODES[mode], "count":len(group)}
        for key in ("baseline","checked"):
            item[key] = {k:sum(row[key]["score"]==k for row in group)
                         for k in ("correct","wrong","withheld")}
            for k in ("calls","lists"):
                item[key][k] = sum(row[key][k] for row in group)
        summary.append(item)
    return {"summary":summary, "rows":rows}

if __name__ == "__main__":
    report = asyncio.run(evaluate())
    (ROOT / "results.json").write_text(json.dumps(report, indent=2))
    for case in report["summary"]:
        print(case["label"],case["baseline"],case["checked"])
