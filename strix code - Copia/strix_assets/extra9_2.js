
(function(){
  var side=document.querySelector(".side"),main=document.querySelector(".main"),top=document.querySelector(".top-right");
  var tok=side.querySelector(".side-status");
  var TABS=[["equipe","⚉","Equipe"],["memoria","🧠","Memória"],["arquivos","🗀","Arquivos"],["ajustes","⚙","Ajustes"],["midia","📺","Mídia"]];
  side.innerHTML='<div class="s-menu">'
    +'<button class="s-item" id="mNova"><span class="ic">＋</span>Nova Conversa</button>'
    +'<button class="s-item" id="mSearch"><span class="ic">🔍</span>Pesquisar Conversas</button>'
                +'<button class="s-item" id="mCoder"><span class="ic">▣</span>Coder</button>'
    +'<button class="s-item" id="mCriar"><span class="ic">✦</span>Criar</button>'
    +'</div>'
    +'<div class="s-sec" id="secProj"><header>Projetos <span class="chev">⌄</span></header><div class="s-body"><div id="projList"></div><button class="s-add" id="addProj">＋ Novo Projeto</button></div></div>'
    +'<div class="s-sec" id="secConv"><header>Todas as conversas <span class="chev">⌄</span></header><div class="s-body"><div id="convList"></div></div></div>'
    +'<div class="s-nav" id="sNav"></div>';
  if(tok)side.appendChild(tok);
  var nav=side.querySelector("#sNav");
  TABS.forEach(function(t){var b=document.createElement("button");b.className="nav-btn";b.dataset.tab=t[0];b.innerHTML='<span class="ic">'+t[1]+'</span>'+t[2];b.onclick=function(){switchTab(t[0]);closeSide();};nav.appendChild(b);});
  var jb=document.createElement("button");jb.className="nav-btn";jb.innerHTML='<span class="ic">🎙</span>Jarvis';jb.onclick=function(){var p=document.querySelector(".jarvis");if(p){p.classList.toggle("hidden");}closeSide();};nav.appendChild(jb);
  var hb=document.createElement("button");hb.className="icon-btn";hb.id="hamb";hb.textContent="☰";hb.onclick=function(){side.classList.toggle("open");};
  var brand=document.querySelector(".brand");if(brand)brand.parentNode.insertBefore(hb,brand);
  function closeSide(){if(window.innerWidth<=900)side.classList.remove("open");}
  ["secProj","secConv"].forEach(function(id){var sec=side.querySelector("#"+id);var key="bb_sec_"+id;
    if(localStorage.getItem(key)==="1")sec.classList.add("closed");
    sec.querySelector("header").onclick=function(){sec.classList.toggle("closed");localStorage.setItem(key,sec.classList.contains("closed")?"1":"0");};});
  function grad(str){var h=0;for(var i=0;i<str.length;i++)h=(h*31+str.charCodeAt(i))>>>0;var a=h%360,b=(a+70)%360;return "linear-gradient(135deg,hsl("+a+",70%,45%),hsl("+b+",70%,35%))";}
  function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c];});}
  function api(p,o){return fetch(p,o).then(function(r){return r.json();});}
  function post(p,b){return api(p,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b||{})});}
  function renderHistory(msgs){var st=document.querySelector("#stream");st.innerHTML="";var tr={};
    msgs.forEach(function(m){if(m.role==="tool")tr[m.tool_call_id]=m.content;});
    msgs.forEach(function(m){if(m.role==="user")addMsg("user",m.content);
      else if(m.role==="assistant"){if(m.content)addMsg("boss",m.content);
        (m.tool_calls||[]).forEach(function(c){var a={};try{a=JSON.parse(c.function.arguments||"{}");}catch(e){}var d=addTool(c.id,c.function.name,a,"Big Boss");d.classList.add("ok");var sp=d.querySelector(".spin");if(sp)sp.remove();d.querySelector("pre").textContent=tr[c.id]||"";});}});
    if(!msgs.length)addMsg("boss","Nova conversa. Peça uma tarefa ou digite / para comandos.");}
  function loadConvs(){api("/api/conversas").then(function(j){
    var list=side.querySelector("#convList");list.innerHTML="";
    var groups={};var now=Date.now()/1000;
    j.convs.forEach(function(c){var age=now-c.atualizado;var g=age<86400&&new Date(c.atualizado*1000).getDate()===new Date().getDate()?"Hoje":age<172800?"Ontem":age<86400*30?"Últimos 30 dias":new Date(c.atualizado*1000).toLocaleDateString("pt-BR",{month:"long"});
      (groups[g]=groups[g]||[]).push(c);});
    Object.keys(groups).forEach(function(g){var d=document.createElement("div");d.className="s-date";d.textContent=g;list.appendChild(d);
      groups[g].forEach(function(c){var it=document.createElement("div");it.className="s-conv"+(c.id===j.active?" on":"");
        it.innerHTML='<span class="t">'+esc(c.titulo)+'</span><button class="dots">…</button>';
        it.onclick=function(e){if(e.target.classList.contains("dots"))return;post("/api/conversa/ativar",{id:c.id}).then(function(r){renderHistory(r.msgs);loadConvs();switchTab("chat");closeSide();});};
        it.querySelector(".dots").onclick=function(e){e.stopPropagation();convMenu(c,e);};
        list.appendChild(it);});});
    if(!j.convs.length)list.innerHTML='<div class="s-date">sem conversas</div>';});}
  function loadProjs(){api("/api/projetos").then(function(j){
    var list=side.querySelector("#projList");list.innerHTML="";
    j.projs.forEach(function(pr){var it=document.createElement("div");it.className="s-proj"+(pr.id===j.active?" on":"");
      it.innerHTML='<span>🗀</span><span class="p">'+esc(pr.nome)+'<small>'+esc(pr.pasta)+'</small></span>';
      it.onclick=function(){post("/api/projeto/ativar",{id:pr.id}).then(function(r){renderHistory(r.msgs||[]);loadProjs();loadConvs();switchTab("chat");closeSide();});};
      list.appendChild(it);});});}
  function loadThumbs(){api("/api/criacoes").then(function(j){var t=side.querySelector("#thumbs");if(!t)return;t.innerHTML="";
    var items=j.cria.slice(-3);if(!items.length)items=[{nome:"projeto A"},{nome:"projeto B"},{nome:"projeto C"}];
    items.forEach(function(c){var i=document.createElement("i");i.style.background=grad(c.nome||c.path||"x");i.title=c.nome||"";i.onclick=function(){switchTab("criacoes");closeSide();};t.appendChild(i);});});}
  function convMenu(c,e){closePop();var pop=document.createElement("div");pop.className="pop";pop.id="pop";
    pop.innerHTML='<button data-a="ren">Renomear</button><button data-a="exp">Exportar .md</button><button data-a="del" class="danger">Excluir</button>';
    document.body.appendChild(pop);var r=e.target.getBoundingClientRect();pop.style.top=Math.min(window.innerHeight-140,r.bottom+4)+"px";pop.style.left=Math.min(window.innerWidth-190,r.left)+"px";
    pop.onclick=function(ev){var a=ev.target.dataset.a;closePop();
      if(a==="ren"){var t=prompt("Novo título:",c.titulo);if(t)post("/api/conversa/rename",{id:c.id,titulo:t}).then(loadConvs);}
      else if(a==="exp"){api("/api/conversa?id="+c.id).then(function(j){var md=j.msgs.map(function(m){return "## "+m.role+"\n"+(m.content||"");}).join("\n\n");var b=new Blob([md],{type:"text/markdown"});var a2=document.createElement("a");a2.href=URL.createObjectURL(b);a2.download=c.titulo.replace(/\W+/g,"-")+".md";a2.click();});}
      else if(a==="del"){if(confirm("Excluir conversa \""+c.titulo+"\"?"))post("/api/conversa/delete",{id:c.id}).then(function(j){loadConvs();if(j.removed)toast("conversa excluída","ok",function(){post("/api/conversa/nova",{});/* undo simplificado */});});}};
    setTimeout(function(){document.addEventListener("click",closePop,{once:true});},0);}
  function closePop(){var p=document.querySelector("#pop");if(p)p.remove();}
  side.querySelector("#mNova").onclick=function(){post("/api/conversa/nova",{}).then(function(){renderHistory([]);loadConvs();switchTab("chat");closeSide();});};
  side.querySelector("#mSearch").onclick=function(){searchOv.hidden=false;searchIn.value="";renderSearch("");searchIn.focus();};
  var _mc=side.querySelector("#mCria");if(_mc)_mc.onclick=function(){switchTab("criacoes");loadCria();closeSide();};
  var _mo=side.querySelector("#mCom");if(_mo)_mo.onclick=function(){switchTab("comunidade");loadCom();closeSide();};
  side.querySelector("#mCoder").onclick=function(){switchTab("coder");closeSide();};
  side.querySelector("#mCriar").onclick=function(e){closePop();var pop=document.createElement("div");pop.className="pop";pop.id="pop";
    pop.innerHTML='<button data-a="proj">Novo Projeto</button><button data-a="conv">Nova Conversa</button><button data-a="ag">Novo Agente</button><button data-a="nota">Nova Nota</button>';
    document.body.appendChild(pop);var r=e.currentTarget.getBoundingClientRect();pop.style.top=(r.bottom+4)+"px";pop.style.left=(r.left)+"px";
    pop.onclick=function(ev){var a=ev.target.dataset.a;closePop();
      if(a==="proj")projModal();else if(a==="conv")side.querySelector("#mNova").click();else if(a==="ag"){switchTab("equipe");closeSide();}else{switchTab("memoria");closeSide();}};
    setTimeout(function(){document.addEventListener("click",closePop,{once:true});},0);};
  side.querySelector("#addProj").onclick=projModal;
  function projModal(){closePop();var ov=document.createElement("div");ov.className="overlay";ov.id="projOv";
    ov.innerHTML='<div class="box"><header><b>Novo Projeto</b></header><div class="list" style="padding:14px"><label style="font-size:11px;color:var(--dim)">nome</label><input id="pjNome" placeholder="Meu projeto" style="width:100%;margin:6px 0 12px"><label style="font-size:11px;color:var(--dim)">pasta no computador</label><input id="pjPasta" placeholder="C:\\Users\\voce\\projeto" style="width:100%;margin:6px 0 12px"><div style="display:flex;gap:8px"><button class="btn gold" id="pjOk">Criar e abrir</button><button class="btn ghost" id="pjNo">Cancelar</button></div></div></div>';
    document.body.appendChild(ov);
    ov.querySelector("#pjNo").onclick=function(){ov.remove();};
    ov.querySelector("#pjOk").onclick=function(){post("/api/projeto/novo",{nome:ov.querySelector("#pjNome").value,pasta:ov.querySelector("#pjPasta").value}).then(function(j){ov.remove();if(j.error){toast(j.error,"err");return;}renderHistory([]);loadProjs();loadConvs();switchTab("chat");});};}
  var searchOv=document.createElement("div");searchOv.className="overlay";searchOv.hidden=true;
  searchOv.innerHTML='<div class="box"><header><input id="searchIn" placeholder="pesquisar conversas…"></header><div class="list" id="searchList"></div></div>';
  document.body.appendChild(searchOv);var searchIn=searchOv.querySelector("#searchIn");
  searchOv.onclick=function(e){if(e.target===searchOv)searchOv.hidden=true;};
  searchIn.oninput=function(){renderSearch(searchIn.value);};
  function renderSearch(q){api("/api/conversas").then(function(j){var l=searchOv.querySelector("#searchList");l.innerHTML="";
    j.convs.filter(function(c){return c.titulo.toLowerCase().includes(q.toLowerCase());}).forEach(function(c){var it=document.createElement("div");it.className="s-conv";it.innerHTML='<span class="t">'+esc(c.titulo)+'</span>';
      it.onclick=function(){post("/api/conversa/ativar",{id:c.id}).then(function(r){renderHistory(r.msgs);loadConvs();switchTab("chat");searchOv.hidden=true;});};l.appendChild(it);});});}
  function sec(id,title,sub){if(id==="criacoes"||id==="comunidade"){var dd=document.createElement("div");dd.id="tab-"+id;dd.innerHTML='<div id="bd-'+id+'"></div>';return dd;}var s=document.createElement("section");s.className="tab";s.id="tab-"+id;s.innerHTML='<div class="panel-head"><h2>'+title+'</h2><div class="sub">'+sub+'</div></div><div id="bd-'+id+'"></div>';main.appendChild(s);return s;}
  var coder=sec("coder","Coder · cmd","comandos na pasta do projeto (Big Boss pede autorização; você roda direto)");
  coder.querySelector("#bd-coder").innerHTML='<div id="cmdLog"></div><div class="mbar" style="display:flex;gap:8px;margin-top:10px"><input id="cmdIn" placeholder="comando cmd… (ex.: dir)" style="flex:1"><button class="btn gold" id="cmdGo">Executar</button></div>';
  function clog(txt,cls){var l=coder.querySelector("#cmdLog");var d=document.createElement("div");if(cls)d.className=cls;d.textContent=txt;l.appendChild(d);l.scrollTop=l.scrollHeight;}
  coder.querySelector("#cmdGo").onclick=function(){var c=coder.querySelector("#cmdIn").value.trim();if(!c)return;coder.querySelector("#cmdIn").value="";clog("> "+c,"c");
    post("/api/cmd",{comando:c}).then(function(j){clog(j.saida||"(sem saída)","o");if(j.exit!==0)clog("exit="+j.exit,"e");});};
  coder.querySelector("#cmdIn").addEventListener("keydown",function(e){if(e.key==="Enter")coder.querySelector("#cmdGo").click();});
  var cria=sec("criacoes","Minha criação","arquivos que o Big Boss criou/editou");
  function loadCria(){api("/api/criacoes").then(function(j){var b=cria.querySelector("#bd-criacoes");b.className="cgrid";b.innerHTML="";
    j.cria.slice().reverse().forEach(function(c){var d=document.createElement("div");d.className="ccard";d.innerHTML='<div class="th" style="background:'+grad(c.nome)+'"></div><div class="bd"><b>'+esc(c.nome)+'</b><p>'+esc(c.path)+'</p></div>';d.onclick=function(){openFile(c.path);};b.appendChild(d);});
    if(!j.cria.length)b.innerHTML='<div class="sub" style="color:var(--dim)">nada criado ainda — peça ao Big Boss para criar um arquivo.</div>';});}
  var com=sec("comunidade","Comunidade","modelos prontos para usar");
  function loadCom(){api("/api/comunidade").then(function(j){var b=com.querySelector("#bd-comunidade");b.className="cgrid";b.innerHTML="";
    j.itens.forEach(function(it){var d=document.createElement("div");d.className="ccard";d.innerHTML='<div class="th" style="background:'+grad(it.titulo)+'"></div><div class="bd"><b>'+esc(it.titulo)+'</b><p>'+esc(it.desc)+'</p></div>';
      d.onclick=function(){document.querySelector("#input").value=it.prompt;switchTab("chat");};b.appendChild(d);});});}
  var origRE=window.renderEvent;
  if(typeof origRE==="function"){window.renderEvent=function(e){origRE(e);
    if(e.kind==="tool_start"&&e.name==="rodar_comando")clog("> "+(e.args&&e.args.comando||""),"c");
    if(e.kind==="tool_end"&&e.name==="rodar_comando")clog(e.result||"","o");};}
  loadConvs();loadProjs();
})();
