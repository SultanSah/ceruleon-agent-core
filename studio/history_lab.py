"""Local decision examples. Keep verdicts and feedback outside the reader packet."""
from collections import defaultdict
from datetime import date
import secrets
import subprocess
import unicodedata

from common import check, exact, tag, text


def git_index(repo):
    """Read subjects only. A commit is a lead, never a human vote."""
    args = ["git", "--no-pager", "-C", str(repo.resolve()), "log", "-100", "--no-notes",
            "--no-show-signature", "--no-decorate", "--encoding=UTF-8", "--format=%H%x00%cs%x00%s", "--"]
    p = subprocess.run(args, capture_output=True, timeout=40)
    check(p.returncode == 0, "未读到提交，请检查仓库路径、权限和历史")
    records = []
    for line in p.stdout.decode("utf8").split("\n"):
        if line:
            sha, day, title = line.split("\0", 2)
            records.append(dict(origin=sha, date=day, subject=title))
    return dict(count=len(records), leads=records, vote_count=0,
                next="核实实际取舍、拒绝项和原始依据后再编码。未证实的动机留空。")


def normalized(s):
    return "".join(unicodedata.normalize("NFKC", text(s)).casefold().split())


def pair(values):
    check(isinstance(values, list) and len(values) == 2, "必须有两个可行选项")
    check(normalized(values[0]) != normalized(values[1]), "两个选项必须不同")
    return [text(v) for v in values]


def derive(data, reserve):
    exact(data, "scope kind records", "历史")
    scope = text(data["scope"])
    check(data["kind"] in ("trial", "field"), "演练与真实记录须分开")
    records = data["records"]
    check(isinstance(records, list), "历史需为列表")
    ids, seen, unique = set(), {}, []
    for r in records:
        exact(r, "id date origin trace question options chosen why condition tags exception", "取舍")
        rid = tag(r["id"])
        check(rid not in ids, "取舍编号重复")
        ids.add(rid)
        check(date.fromisoformat(r["date"]).isoformat() == r["date"], "日期用 YYYY-MM-DD")
        check(r["chosen"] in ("A", "B"), "仅录入已经核实的二选一决策")
        tag(r["origin"])
        check(r["date"] <= date.today().isoformat(), "历史决定日期不能在未来")
        for name in ("trace", "why", "condition", "question", "exception"):
            text(r[name])
        pair(r["options"])
        pair(r["tags"])
    for r in sorted(records, key=lambda x: (x["date"], x["id"]), reverse=True):
        # One independent decision per source. Reject ambiguous aliases.
        keys = (("source", normalized(r["origin"])), ("trace", normalized(r["trace"])),
                ("case", normalized(r["question"])))
        matches = {seen[k]["id"] for k in keys if k in seen}
        check(len(matches) <= 1, "多个来源交叉重复，请先人工合并")
        if matches:
            prior = next(seen[k] for k in keys if k in seen)
            a, b = prior["chosen"] == "B", r["chosen"] == "B"
            check(prior["origin"] == r["origin"] and
                  normalized(prior["options"][a]) == normalized(r["options"][b]) and
                  normalized(prior["options"][not a]) == normalized(r["options"][not b]),
                  "疑似同源改名或同源结论冲突，请先复核")
        else:
            unique.append(r)
        for k in keys:
            seen[k] = r
    check(not reserve or len(unique) >= 5, "不足五个独立决定，无法建立盲测。可不留题单做提炼")
    hidden, training = (unique[:5], unique[5:105]) if reserve else ([], unique[:100])
    groups = defaultdict(list)
    for r in training:
        labels = tuple(sorted(normalized(x) for x in r["tags"]))
        groups[(normalized(r["condition"]), labels)].append(r)
    candidates, unresolved = [], []
    for group in groups.values():
        first = group[0]
        i = int(first["chosen"] == "B")
        yes, no = first["tags"][i], first["tags"][1-i]
        evidence = []
        for r in group:
            a = int(r["chosen"] == "B")
            evidence.append(dict(id=r["id"], origin=r["origin"], trace=r["trace"],
                                 accepted=r["options"][a], rejected=r["options"][1-a],
                                 reason=r["why"], exception=r["exception"],
                                 agrees=normalized(r["tags"][a]) == normalized(yes)))
        row = dict(rule=f"当{first['condition']}，优先{yes}，放弃{no}。依据是{first['why']}。",
                   scope=scope, exception=first["exception"], authority="candidate",
                   independent=len(group), evidence=evidence)
        if not all(v["agrees"] for v in evidence) or len(group) < 2:
            row["reason"] = "孤例" if len(group) < 2 else "存在反向选择，先拆分条件"
            unresolved.append(row)
        elif len({normalized(v["exception"]) for v in evidence}) != 1:
            row["reason"] = "例外条件不同，先核对范围"
            unresolved.append(row)
        else:
            candidates.append(row)
    candidates.sort(key=lambda x: -x["independent"])
    for i, r in enumerate(candidates, 1):
        r["id"] = f"p{i}"
    questions, key = [], {}
    for n, r in enumerate(hidden, 1):
        idx = secrets.randbelow(2)
        qid = "q"+str(n)
        questions.append(dict(id=qid, question=r["question"], A=r["options"][idx], B=r["options"][1-idx]))
        key[qid] = dict(correct="A" if idx == int(r["chosen"] == "B") else "B",
                        origin=r["origin"], trace=r["trace"], reason=r["why"])
    count = len(training)
    report = dict(scope=scope, kind=data["kind"], supplied=len(records), unique=len(unique),
                  duplicates=len(records)-len(unique), training=count, reserved=len(hidden),
                  shortfall=max(0,100-count), candidates=candidates[:5], additional=candidates[5:],
                  gaps=max(0,5-len(candidates)), unresolved=unresolved,
                  auto_apply=False, next="请核对证据、例外和相反取舍，再由本人决定是否采纳。")
    return report, questions, key


def approve(history, selection):
    check(isinstance(selection, list) and 1 <= len(selection) <= 5, "需要一至五条已核对原则")
    known = {row["id"]: row for row in history["candidates"]}
    approved = []
    for item in selection:
        exact(item, "id confirmation", "人工采纳")
        k = tag(item["id"])
        check(k in known and k not in [r["id"] for r in approved], "只能选择不同且有依据的候选")
        text(item["confirmation"])
        approved.append({n: known[k][n] for n in ("id", "rule", "scope", "exception")})
    return approved


def score(packet, key, response, kind):
    exact(response, "batch fresh isolated reviewed answers", "盲测答卷")
    check(response["batch"] == packet["batch"], "试卷批次不同")
    answers = exact(response["answers"], "q1 q2 q3 q4 q5", "五题首答")
    for field in ("fresh", "isolated", "reviewed"):
        check(type(response[field]) is bool, "须声明新会话、隔离和人工复核状态")
    check(all(x in ("A", "B") for x in answers.values()), "每题限填 A 或 B")
    mistakes = [dict(id=q, predicted=answers[q], **ref) for q, ref in key.items()
                if answers[q] != ref["correct"]]
    clean = all(response[k] for k in ("fresh","isolated","reviewed"))
    eligible = kind == "field" and clean and not mistakes
    return dict(first_hits=5-len(mistakes), total=5, kind=kind, criteria_declared=clean,
                errors=mistakes, ready_for_human_review=eligible, authorized=False,
                next=("仅可提请本人审核同范围的有限委托，列出期限、撤销和抽检条件" if eligible
                      else "隔离或复核不足，换新留出集" if not clean
                      else "逐题复核原则、例外、目标和证据，保留旧版并另用五个新决定" if mistakes
                      else "演练通过，不计个人决策验证"))
