"""Pure transitions. The caller commits an entire revision or none of it."""
from copy import deepcopy
from datetime import datetime, timezone
from statistics import fmean
from secrets import token_hex
import math

from common import check, exact, number, tag, text
from history_lab import approve, derive, normalized, pair, score

VERSION = "0.2.0"
DIRECTIVES = ["/design-principles", "/project-goals", "/empirical-research"]


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def public(state):
    return {k: v for k, v in state.items() if not k.startswith("_")}


def start(data):
    exact(data, "name scope kind records reserve", "新研究")
    check(type(data["reserve"]) is bool, "请声明是否留题")
    check(isinstance(data["records"], list) and len(data["records"]) <= 1000, "一次最多导入 1000 条决定")
    history, questions, key = derive({k: data[k] for k in ("scope", "kind", "records")}, data["reserve"])
    if data["kind"] == "field":
        check(not any(normalized(r["origin"]).startswith("demo-") for r in data["records"]),
              "demo- 为演练保留，不能导入真实研究")
    return dict(id=token_hex(12), version=VERSION, name=text(data["name"]), kind=data["kind"],
                scope=text(data["scope"]), history=history, _records=data["records"],
                _questions=questions, _key=key, rev=0, log=[], attempts=[], notes=[])


def evidence_ids(record):
    return {("origin", normalized(record["origin"])), ("trace", normalized(record["trace"])),
            ("question", normalized(record["question"]))}


def partition(s):
    reserved = {entry["origin"] for entry in s["_key"].values()}
    return [(key, row["origin"] in reserved) for row in s["_records"] for key in evidence_ids(row)]


def measure(metric, raw, n):
    check(isinstance(raw, list) and len(raw) == n, "每项指标都须与样本编号一一对应")
    values = [number(x) for x in raw]
    method = metric["method"]
    check(method in ("mean", "sum", "percent"), "请选均值、合计或成功率")
    if method == "percent":
        check(set(values) <= {0, 1} and metric["unit"] == "%" and 0 <= metric["target"] <= 100,
              "成功率填写 0 或 1，单位为 %，目标为 0 到 100")
        return 100 * sum(values) / n
    return fmean(values) if method == "mean" else math.fsum(values)


def sample_ids(ids):
    check(isinstance(ids, list) and 1 <= len(ids) <= 5000, "请录入 1 到 5000 个配对样本编号")
    check(len({normalized(tag(x)) for x in ids}) == len(ids), "样本编号重复")
    return ids


def goals(data):
    exact(data, "question options window ids source metrics", "验收标准")
    for name in ("question", "window", "source"):
        text(data[name])
    pair(data["options"])
    ids = sample_ids(data["ids"])
    metrics = data["metrics"]
    check(isinstance(metrics, list) and 2 <= len(metrics) <= 20, "设一个主目标，并为每个模块各设一项指标")
    names = set()
    for i, m in enumerate(metrics):
        exact(m, "module name unit direction target method link raw", "指标")
        for k in ("module", "name", "unit", "link"):
            text(m[k])
        key = normalized(m["module"])
        check(key not in names and ((i == 0) == (key == "总体")), "首行固定为总体，各子模块名称不能重复")
        names.add(key)
        check(m["direction"] in ("up", "down"), "指标方向应选上升或下降")
        target = number(m["target"])
        m["baseline"] = measure(m, m["raw"], len(ids))
        if i == 0:
            check((target > m["baseline"]) if m["direction"] == "up" else (target < m["baseline"]),
                  "主目标须比当前基线更好")
    return data


def packet(s):
    # A positive list prevents accidental disclosure of answers, private sources, results and history.
    g = s["goals"]
    metrics = [{k: m[k] for k in ("module", "name", "unit", "direction", "target", "method", "baseline", "link")}
               for m in g["metrics"]]
    return dict(batch=token_hex(12), kind=s["kind"], principles=s["principles"],
                standards=dict(window=g["window"], metrics=metrics), questions=s["_questions"])


def evaluate(s, d):
    g = s["goals"]
    exact(d, "ids source change samples comparable safe contrary observation", "实测记录")
    for key in ("source", "change", "observation"):
        text(d[key])
    check(all(type(d[k]) is bool for k in ("comparable", "safe", "contrary")), "请逐一核对实测条件")
    check(sample_ids(d["ids"]) == g["ids"], "实测必须按同一顺序覆盖全部基线样本")
    check(normalized(d["source"]) not in {normalized(x["source"]) for x in [g] + s["attempts"]},
          "请提供本轮独立的实测记录编号")
    check(normalized(d["change"]) not in {normalized(x["change"]) for x in s["attempts"]},
          "请说明本轮修正，不能重复相同试验")
    check(isinstance(d["samples"], list) and len(d["samples"]) == len(g["metrics"]), "不能漏测任何模块")
    results = []
    for m, values in zip(g["metrics"], d["samples"]):
        value = measure(m, values, len(g["ids"]))
        passed = value >= m["target"] if m["direction"] == "up" else value <= m["target"]
        results.append(dict(module=m["module"], value=value, passed=passed))
    if not d["safe"] or d["contrary"]:
        verdict = "stop"
    elif not d["comparable"]:
        verdict = "inconclusive"
    elif all(x["passed"] for x in results):
        verdict = "pass"
    else:
        verdict = "revise"
    if verdict in ("revise", "inconclusive") and len(s["attempts"])+1 >= s["plan"]["limit"]:
        verdict = "exhausted"
    s["attempts"].append(dict(**d, results=results, verdict=verdict, at=timestamp()))
    s["verdict"] = verdict


def transition(old, action, payload):
    d = deepcopy(payload)
    check(isinstance(d, dict), "需要对象参数")
    s = deepcopy(old)
    if action == "start":
        check(old is None, "无法重建已有记录")
        s = start(d)
    elif action == DIRECTIVES[0]:
        check("principles" not in s, "原则已确认，修订须另存")
        exact(d, "ids confirmation explicit", "采纳")
        check(isinstance(d["ids"], list), "请选择原则")
        s["confirmation"] = text(d["confirmation"])
        if d["explicit"] is not None:
            check(not d["ids"], "明示原则与提炼结果分开记录")
            x = exact(d["explicit"], "condition yes no why exception", "明示原则")
            for value in x.values():
                text(value)
            pair([x["yes"], x["no"]])
            s["principles"] = [dict(id="explicit", scope=s["scope"], exception=x["exception"],
                rule="当{condition}，优先{yes}，放弃{no}。依据是{why}。".format(**x))]
        else:
            s["principles"] = approve(s["history"], [dict(id=i, confirmation=s["confirmation"]) for i in d["ids"]])
    elif action == DIRECTIVES[1]:
        check("principles" in s and "goals" not in s, "先确认原则，已锁定的基线不能覆盖")
        s["goals"] = goals(d)
        if s["_key"]:
            s["packet"] = packet(s)
    elif action == DIRECTIVES[2]:
        check("goals" in s and "plan" not in s, "请先锁定目标，每个研究只登记一次试验")
        exact(d, "idea origin principle fits affects mechanism trial counter stop limit", "试验计划")
        check(d["origin"] in ("user", "agent", "team"), "请注明提议来源")
        check(d["principle"] in [p["id"] for p in s["principles"]], "请选一条已确认的原则")
        for k in ("idea", "mechanism", "trial", "counter", "stop"):
            text(d[k])
        check(type(d["limit"]) is int and 1 <= d["limit"] <= 10, "试验预算为 1 到 10 轮")
        check(type(d["fits"]) is bool and type(d["affects"]) is bool, "请核对原则与主目标")
        s["plan"] = d
        s["verdict"] = "blocked" if not d["fits"] else "no_effect" if not d["affects"] else "test"
    elif action == "measure":
        check(s.get("verdict") in ("test", "revise", "inconclusive") and "review" not in s, "当前不能继续测试")
        evaluate(s, d)
    elif action == "review":
        exact(d, "choice reason principle goal next", "人工复盘")
        check("review" not in s and "plan" in s, "请先登记试验，已复盘的结论不能覆盖")
        for value in d.values():
            text(value)
        check(d["choice"] in ("adopt", "keep", "defer"), "请选择处理意见")
        check(d["choice"] != "adopt" or s["verdict"] == "pass", "未通过全项实测，不能采纳")
        s["review"] = d
    elif action == "score":
        check("packet" in s and "score" not in s, "仅允许五道留出题的第一次作答")
        s["score"] = score(s["packet"], s["_key"], d, s["kind"])
        s["submission"] = d
    elif action == "feedback":
        check("score" in s and "feedback" not in s, "须先评分，已反馈的记录不能重写")
        exact(d, "corrections principle goal", "改判")
        mistakes = s["score"]["errors"]
        exact(d["corrections"], " ".join(x["id"] for x in mistakes), "逐题纠正")
        for v in [*d["corrections"].values(), d["principle"], d["goal"]]:
            text(v)
        s["feedback"] = d
    elif action == "note":
        exact(d, "by suggestion test evidence", "协作建议")
        for value in d.values():
            text(value)
        s["notes"].append(dict(**d, at=timestamp()))
    else:
        raise ValueError("未知指令")
    s["rev"] += 1
    s["log"].append(dict(action=action, at=timestamp(), rev=s["rev"]))
    return s
