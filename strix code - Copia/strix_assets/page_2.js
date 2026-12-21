
"use strict";
const $=s=>document.querySelector(s),$$=s=>Array.from(document.querySelectorAll(s));
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let LAST=0,RUNNING=false,STATE=null,MODELS=[],muted=localStorage.getItem("bb_mute")==="1",filePath=".",fileParent=null;
const stream=$("#stream"),opsLog=$("#opsLog");
let AC=null;function ac(){if(!AC){try{AC=new (window.AudioContext||window.webkitAudioContext)()}catch(e){}}if(AC&&AC.state==="suspended")AC.resume();return AC;}
function beep(f,d,t,g){if(muted)return;const c=ac();if(!c)return;const o=c.createOscillator(),v=c.createGain();o.type=t||"sine";o.frequency.value=f;v.gain.value=g||.05;o.connect(v);v.connect(c.destination);const n=c.currentTime;v.gain.setValueAtTime(g||.05,n);v.gain.exponentialRampToValueAtTime(.0001,n+d);o.start(n);o.stop(n+d);}
const snd={send:()=>beep(1200,.07,"square",.03),ok:()=>{beep(523,.12);setTimeout(()=>beep(784,.16),110)},alert:()=>{beep(880,.1,"square",.05);setTimeout(()=>beep(660,.12,"square",.05),120)},err:()=>beep(160,.25,"sawtooth",.06)};
document.addEventListener("pointerdown",()=>ac(),{once:true});
$("#mute").onclick=()=>{muted=!muted;localStorage.setItem("bb_mute",muted?"1":"0");$("#mute").textContent=muted?"🔇":"";if(!muted)snd.ok();};
$("#mute").textContent=muted?"🔇":"";
async function api(p,o){const r=await fetch(p,o);if(!r.ok)throw new Error("HTTP "+r.status);return r.json();}
function post(p,b){return api(p,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b||{})});}
function toast(m,k,u){const t=document.createElement("div");t.className="toast "+(k||"");t.innerHTML="<span>"+esc(m)+"</span>"+(u?"<button>desfazer</button>":"");if(u)t.querySelector("button").onclick=()=>{u();t.remove()};$("#toasts").appendChild(t);setTimeout(()=>t.remove(),u?7000:3800);}
function scrollBottom(){stream.scrollTop=stream.scrollHeight;}
function renderMessageText(box,text){
  const raw=String(text??"");
  try{
    const fragment=document.createDocumentFragment();
    const lines=raw.split("\n");let code=null,lang="";
    function flush(){
      if(code===null)return;
      const card=document.createElement("div");card.className="cc";
      const head=document.createElement("div");head.className="cc-head";
      const label=document.createElement("span");label.className="cc-lang";label.textContent=lang||"código";head.appendChild(label);
      const copy=document.createElement("button");copy.className="deck-copy";copy.textContent="Copiar código";
      const source=code.join("\n");
      copy.onclick=async()=>{try{await navigator.clipboard.writeText(source);copy.textContent="Copiado";}catch(e){copy.textContent="Falha ao copiar";}};
      head.appendChild(copy);
      const pre=document.createElement("pre");pre.className="cc-code";pre.style.overflowX="auto";pre.textContent=code.join("\n");
      card.append(head,pre);fragment.appendChild(card);code=null;
    }
    function inline(el,line){
      const parts=line.split(/(\x60[^\x60]+\x60|\*\*[^*]+\*\*)/g);
      parts.forEach(p=>{
        if(p.startsWith("\x60")&&p.endsWith("\x60")&&p.length>1){const n=document.createElement("code");n.className="inl";n.textContent=p.slice(1,-1);el.appendChild(n);}
        else if(p.startsWith("**")&&p.endsWith("**")&&p.length>4){const n=document.createElement("b");n.textContent=p.slice(2,-2);el.appendChild(n);}
        else el.appendChild(document.createTextNode(p));
      });
    }
    for(const line of lines){
      const fence=line.trim().match(/^(\x60{3}|~{3})(.*)$/);
      if(fence){if(code!==null)flush();else{code=[];lang=fence[2].trim();}continue;}
      if(code!==null){code.push(line);continue;}
      const heading=line.match(/^(#{1,3})\s+(.*)$/);
      const el=document.createElement(heading?"h"+heading[1].length:"div");
      if(heading)inline(el,heading[2]);else inline(el,line);
      if(!line)el.style.minHeight="0.65em";
      fragment.appendChild(el);
    }
    flush();box.replaceChildren(fragment);
  }catch(e){box.textContent=raw;}
}
function addMsg(r,t){
  const d=document.createElement("div");d.className="msg "+r;
  if(r!=="user"){const who=document.createElement("div");who.className="who";who.textContent=r==="error"?"erro":"big boss";d.appendChild(who);}
  const box=document.createElement("div");box.className="bubble";box.dataset.md="1";
  if(r==="boss")renderMessageText(box,t);else box.textContent=String(t??"");
  d.appendChild(box);stream.appendChild(d);scrollBottom();return d;
}
function addTool(tid,n,a,ag){const d=document.createElement("details");d.className="tool";d.dataset.tid=tid;d.innerHTML="<summary><span class='spin'></span><span>"+esc(n)+"</span><span class='ag'>"+esc(ag||"")+"</span></summary><pre>"+esc(JSON.stringify(a,null,1))+"</pre>";stream.appendChild(d);scrollBottom();return d;}
function endTool(e){let d=stream.querySelector("[data-tid='"+e.tid+"']");if(!d)d=addTool(e.tid,e.name,{},e.agent);d.classList.add(e.ok?"ok":"bad");const s=d.querySelector(".spin");if(s)s.remove();d.querySelector("pre").textContent=e.result||"";scrollBottom();}
function addApproval(a){if(stream.querySelector("[data-aid='"+a.id+"']"))return;const d=document.createElement("div");d.className="approval"+(a.danger?" danger":"");d.dataset.aid=a.id;d.innerHTML="<h4>"+(a.danger?"⚠ sensível":"✋ aprovação")+" · "+esc(a.agent||"")+"</h4><div style='padding:0 0 8px;font-size:13px'>"+esc(a.msg)+"</div>"+(a.ctx&&a.ctx.length?"<pre>"+esc(a.ctx.slice(-12).join("\n"))+"</pre>":"")+"<div class='row'><button class='btn green' data-ok='1'>Aprovar</button><button class='btn red' data-ok='0'>Recusar</button></div>";d.querySelectorAll("button").forEach(b=>b.onclick=()=>{d.querySelectorAll("button").forEach(x=>x.disabled=true);post("/api/approve",{id:a.id,ok:b.dataset.ok==="1"}).catch(()=>toast("falha","err"));});stream.appendChild(d);scrollBottom();snd.alert();}
function doneApproval(e){const d=stream.querySelector("[data-aid='"+e.id+"']");if(!d)return;d.classList.add("resolved");d.querySelectorAll("button").forEach(b=>b.disabled=true);const r=document.createElement("div");r.style.cssText="font-size:11px;margin-top:8px;color:"+(e.ok?"var(--green)":"var(--red)");r.textContent=e.ok?"✓ aprovado":"✕ recusado";d.appendChild(r);}
function typing(on){let t=$("#typing");if(on&&!t){t=document.createElement("div");t.id="typing";t.className="typing";t.innerHTML="<i></i><i></i><i></i>";stream.appendChild(t);scrollBottom();}else if(!on&&t)t.remove();}
function opsLine(t){const d=document.createElement("div");d.textContent=t;opsLog.appendChild(d);while(opsLog.children.length>60)opsLog.firstChild.remove();opsLog.scrollTop=opsLog.scrollHeight;}
$("#logFilter").oninput=()=>{const q=$("#logFilter").value.toLowerCase();Array.from(opsLog.children).forEach(c=>c.style.display=c.textContent.toLowerCase().includes(q)?"":"none");};
function renderEvent(e){switch(e.kind){case "user":addMsg("user",e.text);break;case "boss":typing(false);addMsg("boss",e.text);break;case "error":typing(false);addMsg("error",e.text);toast(e.text,"err");snd.err();break;case "tool_start":typing(false);addTool(e.tid,e.name,e.args,e.agent);opsLine("→ "+e.name);break;case "tool_end":endTool(e);break;case "thinking":typing(true);break;case "approval":addApproval(e);break;case "approval_done":doneApproval(e);break;case "command":opsLine("$ "+e.text);break;case "agent_start":case "agent_end":opsLine(e.text);loadState();break;case "memory":toast("memória: "+e.text,"ok");loadState();break;case "note":opsLine(e.text);break;case "tokens":setTokens(e.total);break;case "cleared":stream.innerHTML="";welcome();break;case "refresh":loadState();break;case "done":typing(false);setRunning(false);setTokens(e.tokens);loadState();snd.ok();break;}}
function setTokens(n){n=n||0;const p=Math.min(100,n/200000*100);$("#meter").style.width=p+"%";$("#opsMeter").style.width=p+"%";$("#tokVal").textContent=n;$("#opsTok").textContent=n;$("#tokChip").textContent=(n>=1000?(n/1000).toFixed(1)+"k":n)+" tk";}
function setRunning(on){RUNNING=on;$("#led").className="led"+(on?" busy":"");$("#runVal").textContent=on?"trabalhando":"livre";$("#runVal").style.color=on?"var(--gold)":"var(--green)";$("#cancel").hidden=!on;$("#send").disabled=on;}
function renderKeys(){if(!STATE)return;const ks=STATE.keys||[];$("#keyChip").textContent="🔑"+ks.length;const h=ks.map(k=>"<div class='rowitem'><span class='dot "+(k.cool>0?"busy":"")+"'></span><span class='grow'>chave #"+k.id+"</span><span class='sub'>"+k.uses+" usos · "+k.n429+"×429"+(k.cool>0?" · "+k.cool+"s":"")+"</span></div>").join("");$("#keyList").innerHTML=h||"nenhuma";$("#opsKeys").innerHTML=h||"—";}
async function loadState(){try{STATE=await api("/api/state");$("#modelChip").textContent=STATE.model;$("#autoQuick").checked=STATE.auto;$("#setAuto").checked=STATE.auto;$("#setParalelo").value=STATE.paralelo;$("#setCtx").value=STATE.ctx;$("#setMaxout").value=STATE.maxout;$("#setCmd").value=STATE.cmdtimeout;$("#cwdLabel").textContent=STATE.cwd;setTokens(STATE.tokens);setRunning(STATE.running);renderTeam();renderOpsTeam();renderMemory();renderKeys();if(!$("#setModel").options.length)fillModelSelect([STATE.model]);}catch(e){$("#led").className="led off";}}
async function poll(){try{const d=await api("/api/events?after="+LAST);$("#led").className="led"+(d.running?" busy":"");d.events.forEach(e=>{LAST=Math.max(LAST,e.i);try{renderEvent(e);}catch(err){console.error("Falha ao renderizar evento",err);if(e.text)addMsg(e.kind==="error"?"error":"boss",String(e.text));}});d.pending.forEach(a=>addApproval(a));setRunning(d.running);setTokens(d.tokens);}catch(e){$("#led").className="led off";}setTimeout(poll,700);}
function renderTeam(){if(!STATE)return;const q=$("#teamSearch").value.toLowerCase(),s=$("#teamSort").value;let t=STATE.team.filter(a=>a.nome.toLowerCase().includes(q)||a.funcao.toLowerCase().includes(q));t.sort((a,b)=>s==="nome"?a.nome.localeCompare(b.nome):(b[s]-a[s]));$("#teamGrid").innerHTML=t.map(a=>"<div class='card' data-n='"+esc(a.nome)+"'><h4><span class='dot "+(a.status==="trabalhando"?"busy":a.status==="erro"?"err":"")+"'></span>"+esc(a.nome)+"</h4><p>"+esc(a.funcao)+"</p><div class='meta'>"+a.tarefas+" tarefas · "+a.tokens+" tk</div></div>").join("")||"nenhum agente";$$("#teamGrid .card").forEach(c=>c.onclick=()=>openAgent(c.dataset.n));}
function renderOpsTeam(){if(!STATE)return;$("#opsTeam").innerHTML=STATE.team.slice(0,6).map(a=>"<div class='rowitem'><span class='dot "+(a.status==="trabalhando"?"busy":"")+"'></span><span class='grow'>"+esc(a.nome)+"</span><span class='sub'>"+esc(a.status)+"</span></div>").join("")||"—";}
$("#teamSearch").oninput=renderTeam;$("#teamSort").onchange=renderTeam;
$("#agCreate").onclick=async()=>{const n=$("#agNome").value.trim(),f=$("#agFuncao").value.trim();if(!n||!f)return toast("preencha","err");try{await post("/api/team",{nome:n,funcao:f,ferramentas:$$(".agTool:checked").map(c=>c.value),modelo:$("#agModelo").value.trim()});$("#agNome").value=$("#agFuncao").value=$("#agModelo").value="";toast("aprove no chat","ok");switchTab("chat");}catch(e){toast("ocupado","err");}};
function openAgent(n){const a=STATE.team.find(x=>x.nome===n);if(!a)return;$("#modalTitle").textContent="agente · "+n;$("#modalBody").innerHTML="<p style='color:var(--dim);font-size:13px'>"+esc(a.funcao)+"</p><textarea id='dlgTask' rows='3' style='width:100%;margin:6px 0' placeholder='tarefa…'></textarea><div style='display:flex;gap:8px'><button class='btn gold' id='dlgGo'>Delegar</button><button class='btn red' id='dlgDel'>Demitir</button></div>";$("#modal").hidden=false;$("#dlgGo").onclick=async()=>{const t=$("#dlgTask").value.trim();if(!t)return;try{await post("/api/delegate",{agente:n,tarefa:t});$("#modal").hidden=true;switchTab("chat");}catch(e){toast("ocupado","err");}};$("#dlgDel").onclick=async()=>{try{await api("/api/team?nome="+encodeURIComponent(n),{method:"DELETE"});$("#modal").hidden=true;switchTab("chat");}catch(e){toast("ocupado","err");}};}
function renderMemory(){if(!STATE)return;const q=$("#memSearch").value.toLowerCase();const m=STATE.memory.filter(x=>x.toLowerCase().includes(q));$("#memList").innerHTML=m.map(x=>"<div class='rowitem'><span class='grow'>"+esc(x)+"</span><button class='btn red' data-x='"+esc(x)+"' style='padding:5px 10px;font-size:11px'>apagar</button></div>").join("")||"vazia";$$("#memList button").forEach(b=>b.onclick=async()=>{const x=b.dataset.x;try{const r=await api("/api/memory?trecho="+encodeURIComponent(x),{method:"DELETE"});STATE.memory=r.memory;renderMemory();toast("apagado","ok",async()=>{await post("/api/memory",{fato:x});loadState();});}catch(e){toast("erro","err");}});}
$("#memSearch").oninput=renderMemory;
$("#memAdd").onclick=async()=>{const f=$("#memInput").value.trim();if(!f)return;const r=await post("/api/memory",{fato:f});$("#memInput").value="";STATE.memory=r.memory;renderMemory();toast(r.result,"ok");};
async function loadFiles(p){filePath=p||".";try{const d=await api("/api/files?path="+encodeURIComponent(filePath)+"&q="+encodeURIComponent($("#fileFilter").value));filePath=d.path;fileParent=d.parent;$("#filePath").value=d.path;$("#fileList").innerHTML=d.items.map(it=>"<div class='rowitem' data-p='"+esc(it.path)+"' data-d='"+(it.dir?1:0)+"'><span>"+(it.dir?"🗀":"")+"</span><span class='grow'>"+esc(it.name)+"</span><span class='sub'>"+(it.dir?"":it.size+"B")+"</span></div>").join("")||"vazio";$$("#fileList .rowitem").forEach(r=>r.onclick=()=>{if(r.dataset.d==="1")loadFiles(r.dataset.p);else openFile(r.dataset.p);});}catch(e){toast("erro","err");}}
async function openFile(p){try{const d=await api("/api/file?path="+encodeURIComponent(p));$("#modalTitle").textContent=d.path;$("#modalBody").innerHTML="<pre>"+esc(d.content||d.error||"")+"</pre>";$("#modal").hidden=false;}catch(e){toast("erro","err");}}
$("#fileGo").onclick=()=>loadFiles($("#filePath").value);$("#fileUp").onclick=()=>{if(fileParent)loadFiles(fileParent);};$("#fileFilter").oninput=()=>loadFiles(filePath);
function fillModelSelect(l){MODELS=l;$("#setModel").innerHTML=l.map(m=>"<option>"+esc(m)+"</option>").join("");if(STATE)$("#setModel").value=STATE.model;}
$("#loadModels").onclick=async()=>{const d=await api("/api/models");fillModelSelect(d.models.length?d.models:[STATE.model]);toast(d.models.length+" modelos","ok");};
$("#setApply").onclick=async()=>{STATE=await post("/api/settings",{model:$("#setModel").value,auto:$("#setAuto").checked,paralelo:+$("#setParalelo").value,ctx:+$("#setCtx").value,maxout:+$("#setMaxout").value,cmdtimeout:+$("#setCmd").value});$("#modelChip").textContent=STATE.model;$("#autoQuick").checked=STATE.auto;toast("aplicado","ok");};
$("#setClear").onclick=async()=>{await post("/api/clear",{});stream.innerHTML="";welcome();toast("limpo","ok");};
$("#autoQuick").onchange=async()=>{await post("/api/settings",{auto:$("#autoQuick").checked});$("#setAuto").checked=$("#autoQuick").checked;};
function switchTab(n){$$(".nav-btn").forEach(b=>b.classList.toggle("active",b.dataset.tab===n));$$(".tab").forEach(t=>t.classList.toggle("active",t.id==="tab-"+n));if(n==="arquivos")loadFiles(filePath);}
$$(".nav-btn").forEach(b=>b.onclick=()=>switchTab(b.dataset.tab));
$("#modalClose").onclick=()=>$("#modal").hidden=true;$("#modal").onclick=e=>{if(e.target.id==="modal")$("#modal").hidden=true;};
const CMDS=[["/ajuda","comandos",0],["/agentes","equipe",0],["/memoria","memória",0],["/esquecer","apaga fato",1],["/modelos","modelos",0],["/modelo","troca modelo",1],["/auto","auto",0],["/cwd","pasta",1],["/tokens","tokens",0],["/chaves","chaves",0],["/salvar","salva md",0],["/limpar","limpa",0]];
const input=$("#input"),sug=$("#sug");
function updateSug(){const v=input.value;if(!v.startsWith("/")||v.includes(" ")){sug.classList.remove("on");return;}const m=CMDS.filter(c=>c[0].startsWith(v.toLowerCase()));if(!m.length){sug.classList.remove("on");return;}sug.innerHTML=m.map(c=>"<button data-c='"+c[0]+"' data-a='"+c[2]+"'>"+c[0]+"<small>"+c[1]+"</small></button>").join("");sug.classList.add("on");sug.querySelectorAll("button").forEach(b=>b.onclick=()=>{if(b.dataset.a==="1"){input.value=b.dataset.c+" ";input.focus();}else{input.value=b.dataset.c;send();}});}
input.addEventListener("input",()=>{input.style.height="auto";input.style.height=Math.min(140,input.scrollHeight)+"px";updateSug();});
input.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();send();}});
$("#send").onclick=send;$("#cancel").onclick=()=>post("/api/cancel",{}).catch(()=>{});
async function send(){const t=input.value.trim();if(!t)return;const isCmd=t.startsWith("/");if(!isCmd&&RUNNING)return toast("trabalhando","err");input.value="";input.style.height="auto";sug.classList.remove("on");snd.send();if(!isCmd)setRunning(true);try{await post("/api/chat",{text:t});}catch(e){if(!isCmd)setRunning(false);toast("erro","err");}}
$("#chips").innerHTML=["/ajuda","liste os arquivos","crie hello.py e teste","o que lembra de mim?"].map(c=>"<button>"+esc(c)+"</button>").join("");
$$("#chips button").forEach(b=>b.onclick=()=>{input.value=b.textContent;send();});
function welcome(){addMsg("boss","Bem-vindo. Eu sou o Big Boss. Digite / para comandos ou peça uma tarefa.");}
(async function(){await loadState();const h=(STATE&&STATE.history)||[];const tr={};h.forEach(m=>{if(m.role==="tool")tr[m.tool_call_id]=m.content;});let seeded=false;h.forEach(m=>{if(m.role==="user"){addMsg("user",m.content);seeded=true;}else if(m.role==="assistant"){if(m.content){addMsg("boss",m.content);seeded=true;}(m.tool_calls||[]).forEach(c=>{let a={};try{a=JSON.parse(c.function.arguments||"{}")}catch(e){}const d=addTool(c.id,c.function.name,a,"Big Boss");d.classList.add("ok");const s=d.querySelector(".spin");if(s)s.remove();d.querySelector("pre").textContent=tr[c.id]||"";});}});if(!seeded)welcome();poll();})();
