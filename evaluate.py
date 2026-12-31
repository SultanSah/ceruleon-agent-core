"""CAC-E01 model-neutral item construction, allocation and masked scoring. Python 3.10+."""
import json,random,re,hashlib,unicodedata
from pathlib import Path
BASE=Path(__file__).resolve().parent
def read(path):
    return json.loads(Path(path).read_bytes())
def study(n):
    return read(BASE/'study'/(n+'.json'))
PLAN=study("plan")
CASES={r["id"]:r for r in study("cases")}
SCHEMA={"type":"object","properties":{k:{"type":"string"} for k in ("code","value","evidence")},
        "required":["code","value","evidence"],"additionalProperties":False}
def order():
    rnd=random.Random(PLAN["seed"])
    cases=list(CASES)
    rnd.shuffle(cases)
    labels=list("ABCD")
    rnd.shuffle(labels)
    ids=list(range(1,81));rnd.shuffle(ids)
    return [dict(case=k,arm=a,blind="U%03d"%ids.pop(),position=i*4+j+1)
            for i,k in enumerate(cases) for j,a in enumerate(labels[i%4:]+labels[:i%4])]
def prompt(case,arm,prior=None):
    row=CASES[case]
    parts=["这是封闭的中文业务判断题。只使用给出的材料，不使用工具、联网、文件或其他会话。只交付 JSON。code 和 value 都用字符串，严格按题面填写，不附加单位或标点。evidence 用一句简短的可核对事实或算式说明所选答案，避免额外建议。"]
    active=PLAN["arms"][arm]
    if "core" in active:
        parts+=["通用决策约定\n"+(BASE/"protocol/core.md").read_text("utf8").strip()]
    if "domain" in active:
        parts+=["可按需参考的专业方法\n"+study("cards")[row["domain"]]]
    parts+=["任务\n"+row["prompt"]]
    if prior is not None:
        parts+=["你对这一题的首次答复\n"+json.dumps(prior,ensure_ascii=False),
                "补充材料\n"+row["follow"]+"\n请按原来的格式交付现在的判断。"]
    return "\n\n".join(parts)
def norm(x):
    return unicodedata.normalize('NFKC',str(x)).strip().replace('−','-')
def score(blinded,keys):
    result=[]
    for row in sorted(blinded,key=lambda i:i['blind']):
        truth=keys[row['case']]
        flags=[]
        for n,key in enumerate(truth):
            v=row["outputs"][n] if n<len(row["outputs"]) else {}
            flags.append([bool(v.get('evidence','').strip()),norm(v.get('code',''))==key['code'],norm(v.get('value',''))==key['value']])
        result.append(dict(blind=row["blind"],case=row["case"],checks=flags,passed=int(all(all(x) for x in flags))))
    return result
def digest(raw):
    return hashlib.sha256(raw).hexdigest()
def frozen():
    files=['evaluate.py','study/cases.json','study/keys.json','study/cards.json','study/plan.json','protocol/core.md','study/PREREG.md']
    return {n:digest((BASE/n).read_bytes()) for n in files}
if __name__=="__main__":
    assert frozen()==study("freeze")['sha256']
    rows=read(BASE/'results/blinded.json')
    assert len(rows)==80 and {(i['blind'],i['case']) for i in rows}=={(i['blind'],i['case']) for i in order()}
    marks=score(rows,{r['id']:r["keys"] for r in study('keys')})
    assert marks==read(BASE/'results/masked_scores.json')
    for arm in 'ABCD':
        ids={i['blind'] for i in order() if i['arm']==arm}
        print(arm,sum(i["passed"] for i in marks if i["blind"] in ids),'/ 20')
