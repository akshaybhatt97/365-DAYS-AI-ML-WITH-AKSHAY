import asyncio
from copy import deepcopy
import unittest
from experiment import evaluate, APPROVED, approved_plan, ask
from unittest.mock import AsyncMock
from types import SimpleNamespace

class TestPlans(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = asyncio.run(evaluate())
        cls.by_mode = {s["mode"]:s for s in data["summary"]}
        cls.p004 = {s["mode"]:s for s in data["rows"] if s["pid"]=="P004"}

    def test_original(self):
        for policy in ("baseline","checked"):
            self.assertEqual(self.by_mode["original"][policy]["correct"],8)
        self.assertEqual(self.p004["original"]["checked"]["action"],"Reused")

    def test_rebinding(self):
        row = self.p004["updated"]
        self.assertEqual(row["baseline"]["raw"],row["checked"]["raw"])
        self.assertEqual(row["baseline"]["result"],"Complete")
        self.assertEqual(row["checked"]["result"],"Pending")
        self.assertEqual(row["checked"]["action"],"Rebuilt")
        self.assertEqual(self.by_mode["updated"]["checked"]["wrong"],0)
        self.assertEqual(self.by_mode["updated"]["baseline"]["wrong"],4)

    def test_unknown(self):
        checked = self.by_mode["unknown"]["checked"]
        self.assertEqual((checked["withheld"],checked["calls"]),(8,0))

    def test_silent_limit(self):
        self.assertEqual(self.by_mode["silent"]["checked"]["wrong"],4)

    def test_contract_changed_same_version(self):
        for key in ("inputSchema","outputSchema"):
            changed = deepcopy(APPROVED[0]["tool"])
            changed[key]["additionalProperties"] = True
            self.assertIsNone(approved_plan(changed))

    def test_mismatched_id(self):
        client = AsyncMock()
        client.call_tool.return_value = SimpleNamespace(isError=False, structuredContent={"payment_id":"P003","status":"Complete"})
        self.assertEqual(asyncio.run(ask(client,"P004",False,APPROVED[0]))["result"],"Withheld")

    def test_missing_tool(self):
        client = AsyncMock()
        client.list_tools.return_value = SimpleNamespace(tools=[])
        state = asyncio.run(ask(client,"P004",True,APPROVED[0]))
        self.assertEqual(state["result"],"Withheld")
        client.call_tool.assert_not_awaited()

if __name__=="__main__":
    unittest.main()
