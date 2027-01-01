"""A local, read-only MCP server. Each connection models one deployment."""
import json
from pathlib import Path
from mcp.server.lowlevel import Server
from mcp.types import Tool

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "payments.json").read_text())
NAME = "lookup_payment"
MODES = {
    "original": "Original tool",
    "updated": "Approved update",
    "unknown": "Unapproved update",
    "silent": "Undeclared change",
}

def object_schema(fields):
    return {"type": "object", "properties": fields, "required": list(fields),
            "additionalProperties": False}

def contract(version):
    payment_id = {"type": "string", "pattern": "^P[0-9]{3}$"}
    status = {"type": "string", "enum": ["Complete", "Pending"]}
    fields = {"payment_id": payment_id, "status": status}
    description = "status reports settlement."
    if version == 2:
        fields["settlement_status"] = status
        description = "status reports capture. settlement_status reports settlement."
    elif version == 3:
        fields["settlement"] = object_schema({"state": status})
        description = "status reports capture. settlement.state reports settlement."
    return Tool(name=NAME, description=description,
                inputSchema=object_schema({"payment_id": payment_id}),
                outputSchema=object_schema(fields),
                **{"_meta": {"demo.local/contractVersion": version}})

def make_server(mode):
    version = {"original": 1, "updated": 2, "unknown": 3, "silent": 1}[mode]
    app = Server("payments-lab")
    @app.list_tools()
    async def tools():
        return [contract(version)]

    @app.call_tool()
    async def lookup(name, arguments):
        pid = arguments["payment_id"]
        if name != NAME or pid not in DATA:
            raise ValueError("Invalid lookup")
        record = DATA[pid]
        out = {"payment_id": pid, "status": record["settlement"]}
        if mode != "original":
            out["status"] = record["capture"]
        if version == 2:
            out["settlement_status"] = record["settlement"]
        if version == 3:
            out["settlement"] = {"state": record["settlement"]}
        return out
    return app
