"use strict";
const $ = id => document.getElementById(id);
const app = $("app");
const token = document.querySelector("meta[name=core]").content;
const esc = v => String(v??"").replace(/[&<>"']/g, c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const D = ["/design-principles","/project-goals","/empirical-research"];
const tabs = ["定原则","定标准","做实证","五题盲测","协作与记录"];
const labels = {start:"建立研究", [D[0]]:"确认原则",[D[1]]:"锁定标准",[D[2]]:"登记试验",measure:"记录实测",review:"人工复盘",score:"盲测首答",feedback:"修订建议",note:"协作记录"};
const verdicts = {blocked:"与原则冲突，停止",no_effect:"对主目标无明确作用，停止",test:"待最小实测",stop:"触发停止线或出现反证",inconclusive:"口径不可比，须修正",revise:"未达标，须修正",pass:"全项达标，待人工判断",exhausted:"轮次用尽，停止"};
const btn=(name,action,cls="",v="")=>`<button type="button" class="${cls}" data-act="${action}" data-value="${esc(v)}">${name}</button>`;
const submit=name=>`<div class="row"><button class="main" type="submit">${name}</button></div>`;
const inp=(n,l,v="",ph="",type="text")=>`<label>${l}<input required name="${n}" maxlength="600" type="${type}" value="${esc(v)}" placeholder="${esc(ph)}" ${type==="number"?'step="any"':""}></label>`;
const sel=(n,l,opts,v="")=>`<label>${l}<select required name="${n}"><option value="">请选择</option>${Object.entries(opts).map(([k,t])=>`<option value="${esc(k)}" ${v===k?"selected":""}>${esc(t)}</option>`).join("")}</select></label>`;
const tick=(n,l,required=false)=>`<label><input type="checkbox" name="${n}" ${required?"required":""}>${l}</label>`;
const note=(t,w=false)=>`<div class="note ${w?"warn":""}">${t}</div>`;
const badge=(t,w=false)=>`<span class="badge ${w?"warn":""}">${esc(t)}</span>`;
const fields=(...a)=>`<div class="two">${a.join("")}</div>`;
const num=v=>Number.isInteger(v)?String(v):String(Number(v.toPrecision(9)));
const table=(heads,rows)=>`<div class="scroller"><table><thead><tr>${heads.map(h=>`<th>${esc(h)}</th>`).join("")}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map(c=>`<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
let state=null,tab=0,records=[],timer,busy=false;
const trial=()=>state?.kind==="trial";
const sample=t=>trial()?t:"";
function flash(t){$("msg").textContent=t;$("msg").hidden=false;clearTimeout(timer);timer=setTimeout(()=>$("msg").hidden=true,5500)}
async function api(url,data){
 const r=await fetch(url,{headers:{"X-Core":token,"Content-Type":"application/json"},method:data?"POST":"GET",body:data?JSON.stringify(data):undefined});
 const out=await r.json();if(!r.ok)throw Error(out.error||"请求失败");return out
}
function show(html){app.innerHTML=html;app.focus({preventScroll:true});window.scrollTo(0,0)}
function save(name,value){
 const a=document.createElement("a");a.download=name+".json";a.href=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:"application/json"}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
async function act(action,data,next=tab){
 const start=action==="start";
 state=await api("/action",{id:start?null:state.id,rev:start?0:state.rev,action,data});
 tab=next;render()
}
function orbit(){
 return `<svg viewBox="0 0 510 320" aria-hidden="true" class="orbits">
 <defs><pattern id="dots" width="19" height="19" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".8" fill="#aadbc7" opacity=".24"/></pattern>
 <linearGradient id="g"><stop stop-color="#5fb3a8" stop-opacity=".13"/><stop offset=".6" stop-color="#a3f6c6"/><stop offset="1" stop-color="#e3c496"/></linearGradient>
 <radialGradient id="sun" cx=".3" cy=".22" r=".8"><stop stop-color="#fff9dd"/><stop offset=".57" stop-color="#f5b564"/><stop offset="1" stop-color="#bb702e"/></radialGradient></defs>
 <rect width="510" height="320" fill="url(#dots)"/>
 <g transform="translate(247 158)" fill="none">${Array.from({length:26},(_,i)=>`<ellipse rx="${193-i*2.2}" ry="${69+i*.65}" transform="rotate(${i*4-42})" stroke="url(#g)" stroke-width=".85" opacity="${.34+Math.abs(i-12)*.035}"/>`).join("")}
 <circle r="42" stroke="#9be6ba" stroke-dasharray="2 5"/><circle r="19" fill="url(#sun)"/>
 <g fill="#b7fae0"><circle cx="133" cy="-90" r="5"/><circle cx="-110" cy="122" r="4"/><circle cx="-116" cy="-66" r="3"/></g></g></svg>`
}
async function home(){
 const list=await api("/studies");state=null;
 const cards=[
 ["M4 19h5l10-14m-4 0h4v4M9 19l5-7 5 7m-4 0h4v-4","从反复采纳和否决的记录中，找出决定取舍的理由。","先留出盲测题。核对最近 100 条独立记录，最多提炼 5 条有来源、适用范围和例外的原则。"],
 ["M4 19V5m0 14h16M8 15V9m5 6V6m5 9v-4M6 7h15","锁定一个主目标，为每个模块设置可复测的验收线。","录入同一批样本的原始数据，自动计算基线。固定目标、测量方式和观察窗口，逐轮比较。"],
 ["M9 3h6m-5 0v6L4 19q0 2 2 2h12q2 0 2-2l-6-10V3M7 14h10","先检验最小改动，再用反例和盲测校正判断。","检查原则、指标和最小对照。人工复核结论，隔离五个旧决定，只计新会话首次作答。"]];
 show(`<section class="hero">${orbit()}<div><span class="kicker">CAC-LAB　 /　DECISION STUDIO</span>
 <h1>智能体决策实验室</h1><p>让每次取舍有依据，让下一次判断经得起验证。</p>
 <div class="actions">${btn("开始样例演练　→","demo","main") + btn("导入历史决定","new")}</div></div></section>
 <section class="cards">${cards.map(([d,desc,more],i)=>`<article class="card"><div class="cardtop"><span class="emblem"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${d}"/></svg></span><span class="mono">0${i+1} / 03</span></div><h2>${tabs[i]}</h2><p>${desc}</p><code>${D[i]}</code><details><summary>查看方法</summary><p>${more}</p></details></article>`).join("")}</section>
 <section><div class="spread"><h2>本机研究　${badge(list.length)}</h2><small>独立存储 · 仅在本机保存</small></div>
 ${list.map(r=>`<button class="entry spread" data-act="open" data-value="${esc(r.id)}"><span>${badge(r.kind==="trial"?"演练":"实项",r.kind==="trial")}　${esc(r.name)}</span><small>版本 ${r.rev}　 →</small></button>`).join("")||'<div class="empty">暂无研究。用影视样片演练完整流程，或新建自己的研究。</div>'}</section>`)
}
function newStudy(){
 state=null;records=[];
 show(`<h1>新建真实研究</h1><p>仅录入已经核实的决定。用同一组策略标签和相同适用条件归纳重复取舍。</p>
 <section class="panel"><h2>历史决定</h2><p>支持导入 JSON 记录数组或逐条填写。先去重，再按日期留出最近五题。没有历史时，可直接写明本项目原则。</p>
 <div class="two"><label>导入记录<input id="file" type="file" accept=".json"></label><div class="row">${btn("下载空白模板","template")}${btn("逐条填写","manual")}</div></div>
 <form id="record" hidden><fieldset><legend>记录当时的选择</legend>
 ${fields(inp("origin","独立来源编号","","如 edit-26"),inp("date","决定日期","","","date"),inp("trace","原始依据位置"),inp("question","情境与问题（盲测可见）"),inp("a","选项 A"),inp("b","选项 B"),inp("ta","A 策略标签"),inp("tb","B 策略标签"),sel("chosen","当时采纳",{A:"A",B:"B"}),inp("why","采纳与否决的原因"),inp("condition","适用条件"),inp("exception","例外与失效条件"))}
 ${submit("加入本次导入")}</fieldset></form>
 <div id="count" class="note">已录入 0 条</div></section>
 <form class="panel" id="start">${fields(inp("name","研究名称"),inp("scope","决策适用范围"))}
 <div class="stack">${tick("reserve","先隔离五个未使用的真实决定作为盲测题")}${tick("checked","已核对记录来源，题面不包含答案、敏感信息或暗示。无历史时只使用明示原则。",true)}</div>
 ${submit("建立研究并提炼")}</form>`)
}
function principles(){
 const h=state.history;
 const items=h.candidates.map(r=>`<div class="inset"><label>${state.principles?badge(state.principles.some(p=>p.id===r.id)?"已采纳":"未采纳"):`<input type="checkbox" name="principle" value="${r.id}">`} ${esc(r.rule)}</label><p>例外 · ${esc(r.exception)}</p>
 <details><summary>核对 ${r.independent} 项取舍与来源${trial()?"（模拟数据）":""}</summary>${evidence(r)}</details></div>`).join("");
 const explicit=`<details ${!items?'open':''}><summary>改用项目负责人明确给出的原则</summary><form id="explicit"><div class="two offset">${inp("condition","适用条件")+inp("why","取舍理由")+inp("yes","优先方案")+inp("no","放弃方案")+inp("exception","例外")+inp("confirmation","人工确认依据")}</div>${submit("采用明示原则")}</form></details>`;
 return `<section class="panel"><div class="spread"><h2>从历史取舍提炼原则</h2><code>${D[0]}</code></div>
 <div class="metrics">${[[h.supplied,"输入决定"],[h.duplicates,"去重"],[h.reserved,"盲测留出"],[h.training+" / 100","归纳样本"],[h.candidates.length+" / 5","候选原则"]].map(([v,n])=>`<div><b>${v}</b><small>${n}</small></div>`).join("")}</div>
 ${h.shortfall?note(`可归纳记录比 100 条少 ${h.shortfall} 条。缺少重复依据的原则保留空缺。`):""}
 ${h.unresolved.concat(h.additional).map(r=>`<details class="inset"><summary>${esc(r.reason||"其他候选")} · ${esc(r.rule)}</summary>${evidence(r)}</details>`).join("")}
 ${state.principles?approved()+items+btn("查看项目标准 →","tab","main",1):(items?`<form id="approve"><p>展开核对采纳、否决和例外。勾选确认后方可进入下一步。</p>${items}${inp("confirmation","确认依据",sample("样例演练，按虚构交接记录核对"))}${submit("确认所选原则 →")}</form><hr>`:"")+explicit}</section>`
}
function evidence(r){return table(["原始依据","采纳","否决","原因","例外"],r.evidence.map(x=>[x.trace+" · "+x.origin,x.accepted,x.rejected,x.reason,x.exception]))}
function approved(){return state.principles.map(p=>note(esc(p.rule)+"　例外 · "+esc(p.exception))).join("")}


const examples=[
 ["总体","交付用时","分钟","down",15,"mean","缩短总等待","24,21,18","15,14,13"],
 ["预览","渲染用时","分钟","down",10,"mean","控制交付耗时","16,15,12","9,9,8"],
 ["复核","画质通过率","%","up",100,"percent","守住交付质量","1,1,1","1,1,1"]];
function metric(i){
 const [module,name,unit,dir,target,method,link,raw]=(trial()?examples[i]:null)||[];
 const first=i===0;
 return `<fieldset class="metric"><legend>${first?"主目标":"模块指标"}</legend>
 <div class="grid">${first?'<label>模块<input name="module" value="总体" readonly></label>':inp("module","模块",module)}
 ${inp("name","指标",name)}${inp("unit","单位",unit,"如 分钟 或 %")}
 ${sel("direction","达标方向",{up:"≥ 目标",down:"≤ 目标"},dir)}${inp("target","目标值",target,"","number")}
 ${sel("method","自动计算方式",{mean:"均值",sum:"合计",percent:"成功率（0 或 1）"},method)}</div>
 <div class="two offset">${inp("link","与主目标的关系",link)}${inp("raw","逐个样本的基线值",raw,"用逗号分隔")}</div>
 <div class="spread offset"><output class="muted"></output>${first?"":btn("移除此项","remove","quiet")}</div></fieldset>`
}
function preview(){
 document.querySelectorAll(".metric").forEach(el=>{
  const raw=el.querySelector('[name=raw]').value, method=el.querySelector('[name=method]').value;
  let msg="填写数据后预览基线";
  if(raw&&method)try{
   const a=nums(raw),v=a.reduce((a,b)=>a+b,0);
   msg="基线　"+num(method==="percent"?v*100/a.length:method==="mean"?v/a.length:v)+"　·　"+a.length+" 个样本"
  }catch{msg="检查原始值"}
  el.querySelector("output").textContent=msg
 })
}
function target(m){return (m.direction==="up"?"≥ ":"≤ ")+m.target+" "+m.unit}
function standards(){
 const g=state.goals;
 if(!state.principles)return need(0);
 if(g)return `<section class="panel"><h2>${esc(g.question)}</h2><p>比较 ${esc(g.options.join(" 与 "))}　·　${esc(g.window)}　·　基线依据 ${esc(g.source)}</p>
 ${table(["模块","指标","基线","标准","与主目标的关系"],g.metrics.map(m=>[m.module,m.name,num(m.baseline)+" "+m.unit,target(m),m.link]))}
 ${btn("前往实证 →","tab","main",2)}</section>`;
 return `<form class="panel" id="goals"><div class="spread"><h2>锁定项目验收标准</h2><code>${D[1]}</code></div><p>同一观察窗口，按样本顺序填写原始值。系统计算基线，锁定后只追加新观测。</p>
 ${fields(inp("question","要解决什么问题",sample(state.name)),inp("window","观察窗口与测量方法",sample("同机导出，点击导出至复核完毕，逐片计时")),inp("a","候选方案",sample("复用预览缓存")),inp("b","现状对照",sample("重新生成全部预览")),inp("ids","配对样本编号",sample("S1,S2,S3"),"如 A1,A2,A3"),inp("source","基线原始记录编号",sample("demo-baseline")))}
 <div id="metrics">${metric(0)+metric(1)+(trial()?metric(2):"")}</div>
 ${btn("＋ 新增模块指标","add")}${submit("锁定目标与基线 →")}</form>`
}
function need(i){return `<section class="panel"><p>请先完成「${tabs[i]}」。</p>${btn("前往"+tabs[i],"tab","main",i)}</section>`}
function research(){
 const p=state.plan,g=state.goals;
 if(!g)return need(1);
 if(!p)return `<form class="panel" id="plan"><div class="spread"><h2>先检查取舍，再做最小试验</h2><code>${D[2]}</code></div>
 ${approved()}<p>主目标 · ${esc(g.metrics[0].name+" "+target(g.metrics[0]))}。所有提议采用相同标准。</p>
 ${fields(inp("idea","要检验的提议",g.options[0]),sel("origin","提议来自",{user:"用户",agent:"智能体",team:"团队"},sample("team")),
 sel("principle","主导原则",Object.fromEntries(state.principles.map(x=>[x.id,x.rule])),state.principles[0].id),
 sel("fits","第一关 · 符合所有已确认原则？",{yes:"符合",no:"存在冲突或不确定"},sample("yes")),
 sel("affects","第二关 · 能带动主目标？",{yes:"有明确影响路径",no:"没有明确路径"},sample("yes")),
 inp("mechanism","依据与预期影响",sample("减少重复渲染能缩短等待，复用前须核对画质")),
 inp("trial","第三关 · 最小对照怎么做",sample("相同设备对三支样片各导出一次，对照人工复核")),
 inp("counter","什么观察会推翻判断",sample("重新校验缓存增加的时间超过渲染节省")),
 inp("stop","保护条件与停止线",sample("任一画面出现缺帧即停")),
 inp("limit","最多尝试轮次（1 至 10）",3,"","number"))}
 ${submit("登记试验并核对条件")}</form>`;
 const n=state.attempts.length;
 return `<section class="panel"><div class="spread"><h2>${esc(p.idea)}</h2>${badge(state.review?"已复盘":verdicts[state.verdict],state.verdict!=="pass")}</div>
 <p>${esc(p.mechanism)}。${esc(p.trial)}</p>
 ${note("反证 · "+esc(p.counter)+"<br>停止线 · "+esc(p.stop)+"　｜　已用 "+n+" / "+p.limit+" 轮")}
 ${state.attempts.map((x,i)=>`<details class="inset" open><summary>第 ${i+1} 轮 · ${verdicts[x.verdict]} · ${esc(x.source)}</summary>
 ${table(["指标","基线","实测","标准","结果"],x.results.map((r,j)=>{const m=g.metrics[j];return [m.module+" · "+m.name,num(m.baseline),num(r.value),target(m),r.passed?"通过":"未达标"]}))}
 <p>${esc(x.change)}　·　${esc(x.observation)}</p></details>`).join("")}</section>
 ${!state.review&&["test","revise","inconclusive"].includes(state.verdict)?`<form class="panel" id="measure"><h2>第 ${n+1} 轮实测</h2>
 <p>使用原样本顺序与口径　${esc(g.ids.join(", "))}　·　${esc(g.window)}</p>
 ${fields(inp("ids","实际样本编号",trial()?g.ids.join(","):""),inp("source","本轮原始记录编号",sample("demo-test-"+(n+1))),inp("change","本轮改动",sample(n?"修正缓存校验 "+n:"开启预览缓存")),inp("observation","实测观察与反例检查",sample("演练数据，未观察到缺帧")),
 ...g.metrics.map((m,i)=>inp("sample","实测 · "+esc(m.name)+"（"+esc(m.unit)+"）",sample(examples[i]?.[8]||""),"按顺序用逗号分隔")),
 sel("comparable","样本与方法可比？",{yes:"已核对可比",no:"不可比"},sample("yes")),
 sel("safe","保护条件与停止线",{yes:"均满足，可继续",no:"触发或无法确认"},sample("yes")),
 sel("contrary","发现推翻预期的反证？",{yes:"有",no:"未发现"},sample("no")))}
 ${submit("计算结果并验收")}</form>`:""}
 ${state.review?`<section class="panel"><h2>人工结论 · ${choices[state.review.choice]}</h2><p>${esc(state.review.reason)}</p>${changes(state.review)}${btn("前往盲测","tab","main",3)}</section>`:
 `<form class="panel" id="review"><h2>人工复盘</h2><p>任一指标未过线都不能采纳。提前保留现状或暂缓也会结束本轮。</p>
 ${fields(sel("choice","决定",state.verdict==="pass"?choices:{keep:choices.keep,defer:choices.defer},sample(state.verdict==="pass"?"adopt":"keep")),inp("reason","判断依据",sample("依据当前样片的验收结果")),inp("principle","原则的保留或修正",sample("画质达标且缓存可核对时才复用")),inp("goal","标准的保留或修正",sample("继续保持画质全部通过")),inp("next","复查时点和范围",sample("下个样片批次检查跨设备结果")))}
 ${submit("保存人工结论并结束本轮")}</form>`}`
}
const choices={adopt:"在验证范围内采纳",keep:"保留现状",defer:"暂缓"};
function changes(x){return note("原则 · "+esc(x.principle)+"<br>标准 · "+esc(x.goal)+(x.next?"<br>回访 · "+esc(x.next):""))}
function blind(){
 if(!state.history.reserved)return note("本研究未留出五个决定。新建研究时先隔离五个独立决定，演练和旧题不能转为真实盲测。");
 if(!state.packet)return need(1);
 const r=state.score,f=state.feedback;
 if(r)return `<section class="panel"><h2>首次命中 ${r.first_hits} / 5　${badge(r.ready_for_human_review?"可提请人工复核":"未放权",true)}</h2>
 ${note(esc(r.next))}<p>结果只适用于本组题目。系统不会自动授予执行权限。</p>
 ${table(["编号","情境","首答","历史决定","错误依据"],state.packet.questions.map(q=>{const err=r.errors.find(e=>e.id===q.id),a=state.submission.answers[q.id];return [q.id,q.question,q[a],q[err?.correct||a],err?err.reason+" · "+err.trace:"匹配"]}))}
 ${f?changes(f):`<form id="feedback"><h3>把结果写入下一版建议</h3><div class="stack">
 ${r.errors.map(e=>inp(e.id,esc(e.id)+" 误判原因与纠正")).join("")}
 ${inp("principle","原则与例外如何修正") + inp("goal","标准与测法如何修正")}</div>${submit("保存修订记录")}</form>`}</section>`;
 return `<section class="panel"><h2>隔离五个旧决定</h2>
 <p>下载题包，检查题面无暗示后交给全新会话。只交付这个文件，逐题收回答案。不要提供历史、答案、旧对话或完整研究记录。</p>
 <details class="inset"><summary>给答题者的任务和返回格式</summary><p>请只依据题包中的原则和目标，对五题逐一选择 A 或 B。不要检索其他资料。保留批次编号，按下列格式填写首答。</p><pre>${esc(JSON.stringify({batch:state.packet.batch,answers:{q1:"",q2:"",q3:"",q4:"",q5:""}},null,2))}</pre></details>
 ${btn("下载盲测题包","packet","main")}<details class="inset"><summary>检查题包与批次</summary><pre>${esc(JSON.stringify(state.packet,null,2))}</pre></details>
 <form id="score"><label>导入新会话的 JSON 答卷，或按原答手工转录<input type="file" id="response" accept=".json"></label>
 ${state.packet.questions.map(q=>`<div class="inset">${sel(q.id,esc(q.id+" · "+q.question),{A:"A　"+q.A,B:"B　"+q.B})}</div>`).join("")}
 <div class="stack">${tick("fresh","答题者处于全新会话")+tick("isolated","只看了已确认原则、标准和五道题")+tick("reviewed","本人核过题面、独立性和首答归属") +tick("lock","确认锁定本批首答。未满足隔离条件的结果保留记录，不能获得委托资格。",true)}</div>
 ${submit("锁定首答并评分")}</form></section>`
}
function versionButtons(){
 return state.review||state.feedback? `<div class="row">${btn("导出原则修订稿","principles-file")}${btn("导出目标修订稿","goals-file")}</div>`:""
}
function versionDraft(which){
 const {id,scope,rev,kind,review,feedback,goals,principles,log}=state;
 const revisions=log.filter(e=>e.action==="review"||e.action==="feedback").map(e=>({
   revision:e.rev,at:e.at,source:labels[e.action],proposal:(e.action==="review"?review:feedback)[which]
 }));
 const base=which==="principle"?principles:{window:goals.window,metrics:goals.metrics.map(({raw,...m})=>m)};
 save((which==="principle"?"design-principles-":"project-goals-")+rev,
   {id,scope,kind,rev,base,revisions,status:"需另行核准。新研究先核对范围与基线，旧版继续保留。"})
}
function log(){
 return `<section class="panel"><div class="spread"><h2>CAC-Lab 协作记录</h2>${btn("导出协作摘要","brief")}</div>
 <p>在本机登记 Muse、其他协作者或自己的建议。摘要包含本轮原则、指标、结论和全部协作留言，分享前请检查文字。页面不会发送消息。</p>
 ${versionButtons()}
 ${state.notes.map(n=>`<div class="inset"><b>${esc(n.by)} · ${esc(n.suggestion)}</b><p>验证方法 · ${esc(n.test)}<br>结果 · ${esc(n.evidence)}</p><small>${n.at}</small></div>`).join("")}
 <form id="note">${fields(inp("by","来源代号","","如 Muse"),inp("suggestion","建议及原因"),inp("test","如何验证"),inp("evidence","结果与证据","","尚无实测时填写待验证"))}${submit("追加协作记录")}</form></section>
 <section class="panel"><h2>研究版本</h2>${table(["版本","操作","本地时间"],state.log.map(e=>[e.rev,labels[e.action],new Date(e.at).toLocaleString()]))}
 ${state.review?changes(state.review):""}${state.feedback?changes(state.feedback):""}
 <details><summary>查看本机研究记录</summary><pre>${esc(JSON.stringify(state,null,2))}</pre></details></section>`
}
function render(){
 const pages=[principles,standards,research,blind,log];
 show(`<div class="spread"><div><div class="kicker">CAC-LAB　/　STUDY　·　REV ${state.rev}</div><h1>${esc(state.name)}</h1></div>${badge(trial()?"演练 · 虚构数据":"真实研究 · 本机",trial())}</div>
 <p>${esc(state.scope)}</p><nav class="tabbar">${tabs.map((t,i)=>btn((i+1)+"　"+t,"tab",i===tab?"active":"",i)).join("")}</nav>
 ${pages[tab]()}`);preview()
}

function split(v){
 const a=v.split(/[,，]/).map(s=>s.trim());
 if(a.some(s=>!s))throw Error("请检查分隔符和空值");return a
}
function nums(v){
 return split(v).map(s=>{
  if(!/^[+-]?(\d+(\.\d*)?|\.\d+)(e[+-]?\d+)?$/i.test(s)||!Number.isFinite(+s))throw Error("请填写用逗号分隔的数值");
  return Number(s)
 })
}
async function run(fn){
 if(busy)return;busy=true;$("msg").hidden=true;
 try{await fn()}catch(e){flash(e.message)}finally{busy=false}
}
document.addEventListener("click",e=>{
 const b=e.target.closest("button[data-act]");if(!b)return;
 run(async()=>{
 const {act:cmd,value:v}=b.dataset;
 switch(cmd){
 case "home":await home();break;
 case "new":newStudy();break;
 case "demo":await act("start",await api("/demo.json"),0);break;
 case "manual":$("record").hidden=!$("record").hidden;break;
 case "template":save("decision-template",[{id:"",date:"",origin:"",trace:"",question:"",options:["",""],chosen:"",why:"",condition:"",tags:["",""],exception:""}]);break;
 case "open":state=await api("/studies/"+v);tab=state.score?3:state.goals?2:state.principles?1:0;render();break;
 case "tab":tab=Number(v);render();break;
 case "add":$("metrics").insertAdjacentHTML("beforeend",metric(-1));break;
 case "remove":b.closest("fieldset").remove();break;
 case "packet":save("blind-"+state.packet.batch,state.packet);break;
 case "principles-file":versionDraft("principle");break;
 case "goals-file":versionDraft("goal");break;
 case "brief":{
  const {name,scope,kind,rev,principles,goals,verdict,review,feedback,notes}=state;
  const metrics=goals?.metrics.map(({raw,...m})=>m);
  const updates=feedback?{principle:feedback.principle,goal:feedback.goal}:undefined;
  save("CAC-Lab-rev-"+rev,{name,scope,kind,rev,principles,metrics,verdict,review,updates,notes});break}
 }
 })
});
app.addEventListener("input",e=>{if(e.target.closest(".metric"))preview()});
app.addEventListener("change",e=>{
 const input=e.target;
 if(!input.files?.length)return;
 run(async()=>{
  const file=input.files[0];input.value="";
  if(file.size>2000000)throw Error("文件须小于 2 MB");
  const data=JSON.parse(await file.text());
  if(input.id==="file"){
   if(!Array.isArray(data))throw Error("请导入 JSON 数组");
   if(data.some(r=>/^demo-\d+$/.test(r?.origin)))throw Error("样例不能导入真实研究");
   records=records.concat(data);count()
  }else{
   if(data.batch!==state.packet.batch||!data.answers||Object.keys(data.answers).sort().join()!=="q1,q2,q3,q4,q5"||Object.values(data.answers).some(a=>!["A","B"].includes(a)))throw Error("批次或答案格式不符");
   for(const [k,v] of Object.entries(data.answers))$("score").elements[k].value=v
  }
 })
});
function count(){$("count").textContent="已录入 "+records.length+" 条，保存后检查独立性。"}
app.addEventListener("submit",e=>{
 e.preventDefault();const form=e.target,fd=new FormData(form),x=Object.fromEntries(fd),yes=k=>x[k]==="yes",on=k=>fd.has(k);
 run(async()=>{
 switch(form.id){
 case "record":{
 const {a,b,ta,tb,...r}=x;
 records.push({...r,id:r.origin,options:[a,b],tags:[ta,tb]});count();form.reset();flash("已加入待保存记录");break}
 case "start":await act("start",{name:x.name,scope:x.scope,kind:"field",records,reserve:on("reserve")},0);break;
 case "approve":await act(D[0],{ids:fd.getAll("principle"),confirmation:x.confirmation,explicit:null},1);break;
 case "explicit":{const {confirmation,...explicit}=x;await act(D[0],{ids:[],confirmation,explicit},1);break}
 case "goals":{
 const metrics=Array.from(form.querySelectorAll(".metric"),el=>{
 const m=Object.fromEntries(Array.from(el.querySelectorAll("[name]"),f=>[f.name,f.value]));
 m.target=Number(m.target);m.raw=nums(m.raw);return m});
 const {question,window,source}=x;
 await act(D[1],{question,window,source,ids:split(x.ids),options:[x.a,x.b],metrics},2);break}
 case "plan":await act(D[2],{...x,fits:yes("fits"),affects:yes("affects"),limit:Number(x.limit)});break;
 case "measure":{
 const {source,change,observation}=x;
 await act("measure",{source,change,observation,ids:split(x.ids),samples:fd.getAll("sample").map(nums),safe:yes("safe"),comparable:yes("comparable"),contrary:yes("contrary")});break}
 case "review":case "note":await act(form.id,x);break;
 case "score":await act("score",{batch:state.packet.batch,fresh:on("fresh"),isolated:on("isolated"),reviewed:on("reviewed"),answers:Object.fromEntries(state.packet.questions.map(q=>[q.id,x[q.id]]))});break;
 case "feedback":{const {principle,goal,...corrections}=x;await act("feedback",{principle,goal,corrections});break}
 }
 })
});
run(home);
