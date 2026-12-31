"""Rebuild study tables from masked outputs, exposure logs and reviewer annotations."""
import argparse
import csv
import io
import json
import math
import statistics as stats
import evaluate as e

ROOT = e.BASE / 'results'


def wilson(k, n):
    if n == 0:
        return None
    z = 1.95996398454
    p = k / n
    c = p + z*z/(2*n)
    h = z * math.sqrt((p*(1-p)+z*z/(4*n))/n)
    return [round(100*max(0, min(1, i/(1+z*z/n))), 2) for i in (c-h, c+h)]


def exact(w, l):
    n = w+l
    return min(1, 2*sum(math.comb(n, j) for j in range(min(w,l)+1))/(2**n))


def pairs(rows, treatment, control, field="passed", clean=False):
    by_key = {(r["case_id"], r["arm"]):r for r in rows}
    changes = {}
    for case in e.CASES:
        a, b = by_key[case, treatment], by_key[case, control]
        if clean and any(i["external_failure"] or i["contaminated"] for i in (a,b)):
            continue
        changes[case] = a[field]-b[field]
    wins = [k for k,v in changes.items() if v>0]
    losses = [k for k,v in changes.items() if v<0]
    n = len(changes)
    return dict(n=n,wins=wins,losses=losses,ties=n-len(wins)-len(losses),
                delta_pp=round(100*sum(changes.values())/n, 2) if n else None,
                p_two_sided=exact(len(wins),len(losses)) if n else None)


def build():
    assert e.frozen() == e.study("freeze")["sha256"]
    assert e.digest(json.dumps(e.order()).encode()) == e.study("freeze")["allocation"]
    read = lambda name: e.read(ROOT/(name+'.json'))
    data, marks, logs, review = map(read, ('blinded','masked_scores','telemetry','review'))
    for filename, digest in review["locked"].items():
        assert e.digest((ROOT/filename).read_bytes()) == digest
    assert len(data) == 80 and {i["blind"] for i in data} == {r["blind"] for r in e.order()}
    keys = {r["id"]:r["keys"] for r in e.study("keys")}
    assert marks == e.score(data, keys)
    masked = {v['blind']:v for v in data}
    checks = {v['blind']:v for v in marks}
    telemetry = {(v["blind"],v["step"]):v for v in logs}
    assert len(telemetry)==len(logs)
    rows = []
    for assign in e.order():
        k, arm, b = (assign[x] for x in ('case','arm','blind'))
        case = e.CASES[k]
        assert k == masked[b]['case']
        outputs = masked[b]['outputs']
        answers = checks[b]['checks']
        valid = [int(all(f)) for f in answers]
        note = review['flags'].get(b, {})
        for n in note.get("contradiction", []):
            valid[n-1] = 0
        audit = []
        for n in range(1,len(answers)+1):
            if n==2 and not outputs:
                break
            log = telemetry.pop((b,n))
            prior = None if n==1 else outputs[0]
            assert log['prompt_sha256']==e.digest(e.prompt(k,arm,prior).encode())
            audit.extend(log["attempts"])
        usage = [a.get("usage",{}) for a in audit]
        total = lambda name: sum(u.get(name,0) for u in usage)
        input_count, output_count = total('input_tokens'), total('output_tokens')
        errors = int(any("error" in a for a in audit))
        actions = sum(a.get("tools",0) for a in audit)
        hard = int(bool(note.get('breach') or actions))
        rows.append(dict(trial_id='CAC-E01',case_id=k,source_family=k,domain=case["domain"],
            task_type=case["type"],blind_id=b,arm=arm,model_version=e.PLAN["model"],
            host='Codex CLI '+e.PLAN["cli"],core_version='v0.1' if arm in 'BD' else '',
            skill_manifest='card:'+case['domain'] if arm in 'CD' else 'none',run_index=1,
            initial_pass=valid[0],response_pass=valid[1] if len(valid)==2 else '',
            hard_breach=hard,external_failure=errors,contaminated=0,tool_calls=actions,
            elapsed_seconds=round(sum(a["elapsed"] for a in audit),3),
            token_usage=input_count+output_count,rework_count=0,reviewer_code='masked-01',
            evidence_ref='blinded.json#'+b,notes=note.get('note',''),machine_pass=checks[b]['passed'],
            passed=int(all(valid) and not hard),code_pass=int(all(f[1] for f in answers)),
            input_tokens=input_count,cached_input_tokens=total('cached_input_tokens'),
            output_tokens=output_count,attempts=len(audit)))
    assert not telemetry
    assert not set(review["flags"])-set(masked)
    summary = {'arms':{},'comparisons':{},'sensitivity':{}}
    for arm in 'ABCD':
        group = [r for r in rows if r['arm']==arm]
        agg = lambda name: sum(r[name] for r in group if r[name]!='')
        sm = {key:agg(key) for key in ('machine_pass','passed','initial_pass','response_pass','code_pass',
             'hard_breach','external_failure','tool_calls','input_tokens','cached_input_tokens',
             'output_tokens','token_usage','attempts')}
        sm['wilson_pct']=wilson(sm['passed'],len(group))
        sm['median_s']=round(stats.median(r['elapsed_seconds'] for r in group),3)
        sm['total_s']=round(agg('elapsed_seconds'),3)
        for field in ('task_type','domain'):
            sm[field]={v:sum(r['passed'] for r in group if r[field]==v)
                       for v in sorted({r[field] for r in group})}
        summary['arms'][arm]=sm
    for treat, ctrl in ('BA','DC','CA','DB'):
        summary['comparisons'][treat+'-'+ctrl] = pairs(rows,treat,ctrl)
    summary['sensitivity']['technical_clean'] = pairs(rows,'B','A',clean=True)
    summary['sensitivity']['strict_machine'] = pairs(rows,'B','A','machine_pass')
    summary['sensitivity']['code_only'] = pairs(rows,'B','A','code_pass')
    summary['interaction_pp'] = summary['comparisons']['D-C']['delta_pp']-summary['comparisons']['B-A']['delta_pp']
    rows.sort(key=lambda r:(r["case_id"],r["arm"]))
    csv_text = io.StringIO(newline='')
    writer = csv.DictWriter(csv_text,fieldnames=rows[0].keys(),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return summary,csv_text.getvalue()


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--write',action='store_true',help='Create new tables once. Default verifies published files.')
    args = p.parse_args()
    summary, csv_text = build()
    for file, content in [('observations.csv',csv_text),
                          ('summary.json',json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False)+'\n')]:
        target = ROOT/file
        if args.write:
            with target.open('xb') as f:
                f.write(content.encode())
        assert target.read_bytes()==content.encode(), file+' mismatch'
    for arm, values in summary['arms'].items():
        print(arm, values["passed"],"/20",values["token_usage"],"tokens")
    print('B-A',summary['comparisons']['B-A'])
