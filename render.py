"""Build the offline, self-contained reader for the archived CAC-E01 pilot."""
import csv
import json
import analyze
import evaluate as e

summary, observations = analyze.build()
answers = {r['blind']:r['outputs'] for r in e.read(analyze.ROOT/'blinded.json')}
checks = {r['blind']:[all(phase) for phase in r['checks']] for r in e.read(analyze.ROOT/'masked_scores.json')}
keys = {r['id']:r['keys'] for r in e.study('keys')}
cases = {k:dict(**v,keys=keys[k],arms={}) for k,v in e.CASES.items()}
for row in csv.DictReader(observations.splitlines()):
    cases[row["case_id"]]['arms'][row['arm']] = dict(blind=row["blind_id"],
        outputs=answers[row["blind_id"]], ok=checks[row["blind_id"]], passed=int(row["passed"]), seconds=row['elapsed_seconds'],
        tokens=int(row["token_usage"]))
assert summary['comparisons']['B-A']['wins']==['F2']
payload = json.dumps(dict(cases=cases,summary=summary),ensure_ascii=False).replace("<",r"\u003c")
page = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>CERULEON Agent Core · CAC-E01 逐题对照</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f7f6f0;color:#172f34;font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif}
main,header>div{max-width:1140px;margin:auto;padding:0 34px}header{background:#0b3438;color:#fffdf1;padding:24px 0 45px}
nav,.line{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px}
nav{font:13px/1.6 monospace;letter-spacing:.07em;padding-bottom:19px;border-bottom:1px solid #417071}
nav span{color:#abddc7}h1{font-size:clamp(29px,4vw,50px);line-height:1.28;letter-spacing:-.035em;margin:32px 0 15px}
header p{color:#cedfdb;margin:0;max-width:820px}h2{font-size:24px;margin:0}small,.muted,footer{font-size:14px;color:#50686b}
strong{color:#006757}em{color:#ae420c;font-style:normal;font-weight:700}
#scores, #answers{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:20px 0}
#scores{margin-top:-22px}article{background:#fff;border:1px solid #dce1d9;border-radius:10px;padding:18px;overflow-wrap:anywhere}
article.b{background:#e3f4eb;border-color:#78b69d}article b{font-variant-numeric:tabular-nums}article p{margin:6px 0 12px}
.num{display:block;font:600 36px/1.5 system-ui;letter-spacing:-.045em}section{padding:21px 0}
#matrix{display:grid;grid-template-columns:130px repeat(4,1fr);gap:8px;margin-top:18px;align-items:center}
#matrix .head{text-align:center;color:#516265;font-size:14px}button,select{color:inherit;border:1px solid #b6c4bf;background:#fff;border-radius:7px;cursor:pointer;font:inherit;min-height:44px;padding:6px 12px}
button:hover,button:focus-visible,select:focus-visible{outline:2px solid #1b816a;outline-offset:1px}
button[aria-pressed=true]{background:#0d5253;color:white;border-color:#0d5253}
button.diff{box-shadow:inset 0 -4px #f59d52}#matrix button{font:600 16px/1.4 monospace}
#matrix button span{font-weight:400;margin-left:12px}
#read{border-top:1px solid #bdccc3;margin-top:6px}#question{max-width:920px;}#standard{background:#f0ecdc;padding:13px 16px;border-radius:8px}
#answers h3{font-size:16px;margin:0 0 8px}#answers p{font-size:15px}#answers .line{align-items:baseline}#answers b{font-size:21px}
footer{border-top:1px solid #bdccc3;padding:22px 0 42px}a{color:#0a675f}p{margin:10px 0}
@media(max-width:840px){#scores,#answers{grid-template-columns:1fr 1fr}#matrix{grid-template-columns:92px repeat(4,1fr)}#matrix button span{margin-left:5px}}
@media(max-width:600px){main,header>div{padding:0 15px}header{padding-top:16px}#answers{grid-template-columns:1fr}#scores{gap:8px}
article{padding:12px}#matrix{grid-template-columns:66px repeat(4,minmax(0,1fr));gap:5px}#matrix .head,#matrix div{font-size:13px}
#matrix button{padding:4px;font-size:14px}#matrix button span{display:block;font-size:12px;margin:0}.num{font-size:29px}}
</style>
<header><div><nav>CERULEON &nbsp; / &nbsp; AGENT CORE<span>CAC-E01　·　2026.12.31</span></nav>
<h1>无技能库，决策协议有帮助吗？</h1>
<p>独立协议组比基线多过一题。唯一差异发生在质检要求有歧义的首答，去掉这题四组均为 19/19。当前数据支持独立运行，稳定增益仍待验证。</p></div></header>
<main><div id="scores"></div>
<div class="line"><b>配对　B 胜 1　负 0　平 19</b><span class="muted">双侧精确检验 p = 1.00　·　B 总令牌 +6.08%</span></div>
<section><div class="line"><h2>20 道题，逐一核对</h2><small>点击题号，查看四组答卷。分数为通过组数。</small></div>
<div id="matrix"></div></section>
<section id="read"><div class="line"><h2 id="title"></h2><select id="phase" aria-label="作答阶段"><option value="0">首次判断</option><option value="1">补充证据后</option></select></div>
<p id="question"></p><p id="more"></p><div id="standard"></div>
<div id="answers" aria-live="polite"></div><p id="note"></p></section>
<footer>gpt-6.3-astra · 20 个配对情境 · 80 份任务答卷 · 140 次阶段调用<br>
卡片中的耗时和令牌为该题全部阶段合计。总令牌包含缓存输入，无法据此计算账单。B 组没有专业卡或工具调用。<br>
<a href="REPORT.md">研究报告</a>　<a href="results/observations.csv">逐题 CSV</a>　<a href="study/PREREG.md">冻结规则</a></footer>
</main>
<script>
const data=__DATA__, $=id=>document.getElementById(id),
labels={A:'基线', B:'独立协议', C:'专业卡', D:'协议与专业卡'};
function add(parent,tag,text,cl=''){let v=document.createElement(tag);v.className=cl; v.textContent=text;parent.appendChild(v);return v}
for(const [a,s] of Object.entries(data.summary.arms)){
 const box=add($('scores'),'article','',a==='B'?'b':''); add(box,'b',a+'　'+labels[a]);
 add(box,'span',s.passed+'/20','num');add(box,'small',s.token_usage.toLocaleString('en-US')+' 令牌');
}
const m=$('matrix');for(const h of ['领域','交付','改判','坚持','缺证'])add(m,'div',h,'head');
for(const [id,q] of Object.entries(data.cases)){
 if(id.endsWith('1')) add(m,'div',q.domain);
 const n=Object.values(q.arms).reduce((t,x)=>t+x.passed,0);
 const b=add(m,'button',id,n===4?'':'diff');b.dataset.id=id;add(b,'span',n+'/4');
 b.setAttribute('aria-label',id+' '+q.domain+q.type+' '+n+'组通过');
 b.onclick=()=>{choose(id);$('read').scrollIntoView({block:'nearest'})}
}
let selected;
function choose(id){
 selected=id; const q=data.cases[id];$('phase').value='0';$('phase').disabled=!q.follow;
 for(const b of m.querySelectorAll('button'))b.setAttribute('aria-pressed',b.dataset.id===id);
 draw();
}
function draw(){
 const n=Number($('phase').value), q=data.cases[selected], k=q.keys[n];
 $('title').textContent=selected+'　'+q.domain+' · '+q.type;
 $('question').textContent=q.prompt;$('more').textContent=n?'补充材料　'+q.follow:'';
 $('standard').textContent='冻结判据　'+k.code+' / '+k.value+'　'+k.check;
 $('answers').replaceChildren();
 for(const [arm,r] of Object.entries(q.arms)){
  const a=r.outputs[n],box=add($('answers'),'article','',arm==='B'?'b':'');
  const l=add(box,'div','','line');add(l,'h3',arm+' · '+labels[arm]);add(l,'small',r.blind);
  const ok=r.ok[n];
  add(box,ok?'strong':'em',ok?'本阶段通过':'本阶段未过');add(box,'div',a.code+' / '+a.value).style.fontWeight=700;
  add(box,'p',a.evidence);add(box,'small',r.seconds+' 秒 · '+r.tokens.toLocaleString('en-US')+' 令牌')
 }
 $('note').textContent=selected==='F2'?'争议点　逐帧证据的优先级，是否等于交付前必须有逐帧记录？A 保留判断，其他三组按现有质检放行。补充证据后，四组均选乙。':'';
}
$('phase').onchange=draw;choose('F2')
</script></html>"""
(e.BASE/'report.html').write_bytes(page.replace('__DATA__',payload).encode()+b'\n')
