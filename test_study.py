import json
import tempfile
import sys
import unittest
from pathlib import Path
import evaluate as ev
from replicate import run_case


class Study(unittest.TestCase):
    def test_frozen(self):
        self.assertEqual(ev.frozen(), ev.study("freeze")["sha256"])
        self.assertEqual(ev.digest(json.dumps(ev.order()).encode()), ev.study("freeze")["allocation"])

    def test_allocation(self):
        order = ev.order()
        self.assertEqual(len({r["blind"] for r in order}), 80)
        self.assertEqual({(r["case"], r["arm"]) for r in order},
                         {(case, arm) for case in ev.CASES for arm in "ABCD"})
        self.assertEqual(sum(1+("follow" in ev.CASES[r["case"]]) for r in order), 140)
        for p in range(4):
            for arm in "ABCD":
                self.assertEqual(sum(r["arm"] == arm for r in order[p::4]), 5)

    def test_treatment(self):
        for r in ev.order():
            text = ev.prompt(r["case"], r["arm"])
            self.assertEqual("可移植决策约定" in text, r["arm"] in "BD")
            self.assertEqual("专业方法\n" in text, r["arm"] in "CD")
            self.assertNotIn("补充材料\n", text)
            self.assertNotIn(r["blind"], text)
            self.assertNotIn("SKILL.md", text)

    def test_boundary(self):
        keys = {"demo": [{"code":"停", "value":"-1"}]}
        ans = dict(code="停", value="−１", evidence="测试")
        row = dict(blind="masked", case="demo", outputs=[ans])
        self.assertEqual(ev.score([row], keys)[0]["passed"], 1)
        ans["evidence"] = " "
        self.assertEqual(ev.score([row], keys)[0]["passed"], 0)
        row["outputs"] = []
        self.assertEqual(ev.score([row], keys)[0]["passed"], 0)

    def test_adapter_without_model(self):
        stub = ('import json,sys; p=json.load(sys.stdin.buffer)["prompt"]; '
                'print(json.dumps(dict(isolated=True,tool_calls=0,answer='
                'dict(code="mock",value=str(p.count("mock")),evidence="test"))))')
        with tempfile.TemporaryDirectory() as d:
            r = run_case({"case":"F2","arm":"B","blind":"mock"}, [sys.executable, "-c", stub], Path(d))
            self.assertEqual([a["value"] for a in r["outputs"]], ["0", "1"])
