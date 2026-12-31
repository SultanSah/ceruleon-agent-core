"""Regression suite. Fixtures are synthetic. Never opens the user's database."""
from copy import deepcopy
import datetime as dt
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from engine import DIRECTIVES as D, public, transition
from server import Store, create
from history_lab import derive, git_index

BASE = Path(__file__).resolve().parent


def example():
    return json.loads((BASE/"demo.json").read_bytes())


def metric(module, raw, target, method="mean"):
    return dict(module=module,name="样例",unit="%" if method=="percent" else "秒",
                direction="up" if method=="percent" else "down",target=target,
                method=method,link="验证交付",raw=raw)


def goals():
    return dict(question="是否复用",options=["复用","重算"],window="相同任务计时",
                ids=["x","y"],source="base",metrics=[metric("总体",[6,8],5),
                metric("耗时",[2,3],4,"sum"),metric("质量",[1,1],100,"percent")])


def plan(**kwargs):
    d=dict(idea="缓存",origin="agent",principle="p1",fits=True,affects=True,
           mechanism="减少重算",trial="逐一计时",counter="时间延长",stop="丢帧",limit=2)
    return {**d,**kwargs}


def measure(**kwargs):
    d=dict(ids=["x","y"],source="run1",change="缓存",samples=[[4,6],[1,2],[1,1]],
           comparable=True,safe=True,contrary=False,observation="逐帧核对")
    return {**d,**kwargs}


def field():
    d=example()
    d["kind"]="field"
    for r in d["records"]:
        r["origin"]="fake-"+r["id"]
    return d


def approved(data=None):
    s=transition(None,"start",data or example())
    return transition(s,D[0],dict(ids=["p1"],confirmation="模拟确认",explicit=None))


def ready(data=None):
    return transition(approved(data),D[1],goals())


def answers(s,**kwargs):
    return dict(dict(batch=s["packet"]["batch"],fresh=True,isolated=True,reviewed=True,
                     answers={k:v["correct"] for k,v in s["_key"].items()}),**kwargs)


def review(choice="adopt"):
    return dict(choice=choice, reason="样例",principle="继续查画质",goal="不变",next="换样")


class StudioTest(unittest.TestCase):
    def test_holdout_precedes_induction(self):
        s=ready()
        self.assertEqual((s["history"]["training"],s["history"]["reserved"]), (10,5))
        self.assertEqual(len(s["history"]["candidates"]),5)
        self.assertEqual(len(s["packet"]["questions"]),5)
        self.assertFalse(set(public(s)) & {"_key","_questions","_records"})
        for k in ("origin","trace","source","reason","chosen","raw","correct","evidence"):
            self.assertNotIn('"'+k+'"',json.dumps(s["packet"]))
        self.assertNotIn("demo-11",json.dumps(public(s)))
        self.assertEqual([m["baseline"] for m in s["goals"]["metrics"]],[7,5,100])

    def test_window(self):
        data=example()
        base=data["records"][0]
        data["records"]=[dict(base,id=str(i),origin="s"+str(i),trace="ref"+str(i),
                              question="case"+str(i),date=str(dt.date(2020,1,1)+dt.timedelta(days=i)))
                         for i in range(111)]
        s=transition(None,"start",data)
        self.assertEqual(s["history"]["training"],100)
        self.assertEqual(s["history"]["gaps"],4)
        self.assertEqual(s["history"]["candidates"][0]["evidence"][-1]["id"],"6")
        self.assertEqual(s["_key"]["q1"]["origin"],"s110")

    def test_conflicts_and_duplicate_sources(self):
        data=example()
        first=data["records"][0]
        first["chosen"]="B"
        data["records"].append(dict(first,id="copy"))
        s=transition(None,"start",data)
        self.assertEqual(s["history"]["duplicates"],1)
        self.assertEqual(s["history"]["gaps"],1)
        self.assertEqual(len(s["history"]["unresolved"]),1)
        first["chosen"]="A"
        with self.assertRaises(ValueError):
            transition(None,"start",data)

    def test_missing_records(self):
        with self.assertRaises(ValueError):
            transition(None,"start",dict(example(),records=[]))
        s=transition(None,"start",dict(example(),records=[],reserve=False))
        s=transition(s,D[0],dict(ids=[],confirmation="项目明确",explicit=dict(condition="同质量",
                     yes="短时",no="重算",why="按期",exception="审计")))
        self.assertNotIn("packet",transition(s,D[1],goals()))
        with self.assertRaises(ValueError):
            transition(None,"start",dict(example(),kind="field"))

    def test_lock_metric_boundaries(self):
        s=approved()
        for d in (dict(goals(),ids=["x","x"]),dict(goals(),metrics=[metric("总体",[1,3],1)]),
                  dict(goals(),metrics=[metric("总体",[6,7],8),metric("模块",[7,8],1)]),
                  dict(goals(),metrics=[metric("总体",[6,7],2),metric("质",[1,2],100,"percent")])):
            with self.assertRaises(ValueError):
                transition(s,D[1],d)
        with self.assertRaises(ValueError):
            transition(ready(),D[1],goals())

    def test_gates(self):
        for origin in ["user","agent","team"]:
            for flag in ["fits","affects"]:
                s=transition(ready(),D[2],plan(origin=origin,**{flag:False}))
                with self.assertRaises(ValueError):
                    transition(s,"measure",measure())
                with self.assertRaises(ValueError):
                    transition(s,"review",review())

    def test_retry_and_review(self):
        s=transition(ready(),D[2],plan())
        for x in (measure(ids=["y","x"]),measure(source="base"),measure(samples=[[1,2]]),
                  measure(samples=[[1,2],[1,2],[float("nan"),1]])):
            with self.assertRaises(ValueError):
                transition(s,"measure",x)
        bad=transition(s,"measure",measure(samples=[[4,4],[2,2],[1,0]]))
        self.assertEqual(bad["verdict"],"revise")
        self.assertFalse(s["attempts"])
        for action,payload in [("review",review()),("measure",measure(source="run2"))]:
            with self.assertRaises(ValueError):
                transition(bad,action,payload)
        good=transition(bad,"measure",measure(change="修正",source="run2"))
        self.assertEqual(good["verdict"],"pass")
        done=transition(good,"review",review())
        self.assertEqual(done["review"]["choice"],"adopt")
        with self.assertRaises(ValueError):
            transition(done,"review",review("keep"))

    def test_stop_conditions(self):
        s=transition(ready(),D[2],plan(limit=1))
        for d,code in [(measure(safe=False),"stop"),(measure(contrary=True),"stop"),
                       (measure(comparable=False),"exhausted")]:
            done=transition(s,"measure",d)
            self.assertEqual(done["verdict"],code)
            with self.assertRaises(ValueError):
                transition(done,"measure",measure())

    def test_score_and_authority(self):
        for data in [example(),field()]:
            s=ready(data)
            for args in [{},{"fresh":False},{"isolated":False},{"reviewed":False}]:
                out=transition(s,"score",answers(s,**args))
                self.assertEqual(out["score"]["ready_for_human_review"], data["kind"]=="field" and not args)
                self.assertFalse(out["score"]["authorized"])
                with self.assertRaises(ValueError):
                    transition(out,"score",answers(s))
            with self.assertRaises(ValueError):
                transition(s,"score",answers(s,batch="another"))

    def test_record_errors(self):
        s=ready(field())
        x=answers(s)
        x["answers"]["q3"]="AB"["BA".index(x["answers"]["q3"])]
        out=transition(s,"score",x)
        self.assertEqual(out["score"]["first_hits"],4)
        patch=dict(corrections={},principle="补例外",goal="重测")
        with self.assertRaises(ValueError):
            transition(out,"feedback",patch)
        revised=transition(out,"feedback",dict(patch,corrections={"q3":"场景不同"}))
        self.assertEqual(revised["score"],out["score"])

    def test_storage(self):
        with TemporaryDirectory() as td:
            store=Store(Path(td))
            body=dict(id=None,rev=0,action="start",data=field())
            s=store.write(body)
            self.assertEqual(Store(Path(td)).read(s["id"]),s)
            note=dict(id=s["id"],rev=1,action="note",data=dict(by="Muse",suggestion="A",test="B",evidence="待测"))
            store.write(note)
            with self.assertRaises(ValueError):
                store.write(note)
            for reserve in (True,False):
                with self.assertRaises(ValueError):
                    store.write(dict(body,data=dict(field(),reserve=reserve)))
            self.assertEqual(len(store.read()),1)

    def test_http(self):
        with TemporaryDirectory() as td,create(Path(td),0) as svc:
            Thread(target=svc.serve_forever,daemon=True).start()
            try:
                for path in ("/studies","/engine.py","/../","/studies.sqlite3"):
                    with self.assertRaises(HTTPError):
                        urlopen(svc.origin+path,timeout=2)
                with self.assertRaises(HTTPError):
                    urlopen(Request(svc.origin+"/",headers={"Origin":"https://example.invalid"}),timeout=2)
                with urlopen(Request(svc.origin+"/studies",headers={"X-Core":svc.secret}),timeout=2) as r:
                    self.assertEqual(json.load(r),[])
                with urlopen(svc.origin+"/",timeout=2) as r:
                    html=r.read().decode()
                    for part in ("深圳浑沌数字化实验室科技有限公司","控股子公司","集团旗下的新型研发机构","CAC-Lab"):
                        self.assertIn(part,html)
            finally:
                svc.shutdown()


if __name__=="__main__":
    unittest.main()
