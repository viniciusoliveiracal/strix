
(function(){
  var SEARCH={"pesquisar_web":1,"pesquisar_google":1,"pesquisar_youtube":1,"pesquisar_twitch":1,"pesquisar_universal":1};
  var agg=null,count=0,pending=new Map(),results=[];
  function aggRow(){
    if(agg){count++;agg.querySelector(".cnt").textContent="×"+count;return agg;}
    count=1;results=[];var d=document.createElement("details");d.className="tool search-group";
    d.innerHTML='<summary><span class="spin"></span><span>Pesquisa</span><span class="cnt"></span><span class="ag">Big Boss</span></summary><pre></pre>';
    d.querySelector(".cnt").textContent="×1";
    document.querySelector("#stream").appendChild(d);agg=d;return d;}
  var orig=window.renderEvent;
  window.renderEvent=function(e){
    if(e.kind==="tool_start"&&SEARCH[e.name]){
      var d=aggRow();pending.set(e.tid,{row:d,name:e.name});
      if(!d.querySelector(".spin")){var sp=document.createElement("span");sp.className="spin";d.querySelector("summary").prepend(sp);}
      document.querySelector("#stream").scrollTop=1e9;return;
    }
    if(e.kind==="tool_end"&&SEARCH[e.name]){
      var item=pending.get(e.tid);if(!item){orig(e);return;}
      pending.delete(e.tid);var row=item.row;
      var sp=row.querySelector(".spin");if(sp&&!Array.from(pending.values()).some(x=>x.row===row))sp.remove();
      row.classList.add(e.ok?"ok":"bad");
      row.querySelector("pre").textContent+=(row.querySelector("pre").textContent?"\n\n":"")+item.name+"\n"+(e.result||"(sem resultado)");
      return;
    }
    if(e.kind!=="tokens"&&e.kind!=="thinking"){agg=null;count=0;}
    orig(e);};
  var DECOR=[["Hoje",[["Melhorar código Python",1],["Análise Estilo Video 3D",0]]],["Ontem",[["Rodar GTA 6 no PC",0]]],["Últimos 30 dias",[["HTML Vídeos Personagens",0],["Prompt Ultra Sofisticado",0]]],["Novembro",[["Conectar Notion ao Qwen",0]]]];
  function paintDecor(){var list=document.querySelector("#convList");if(!list)return;list.innerHTML="";
    DECOR.forEach(function(g){var d=document.createElement("div");d.className="s-date";d.textContent=g[0];list.appendChild(d);
      g[1].forEach(function(c){var it=document.createElement("div");it.className="s-conv"+(c[1]?" on":"");it.innerHTML='<span class="t">'+c[0]+'</span>';
        it.onclick=function(){toast("lista decorativa (aparência)","ok");};list.appendChild(it);});});}
  paintDecor();
  var nova=document.querySelector("#mNova");if(nova)nova.onclick=function(){fetch("/api/conversa/nova",{method:"POST"}).then(function(){var st=document.querySelector("#stream");st.innerHTML="";addMsg("boss","Nova conversa. Peça uma tarefa ou digite / para comandos.");paintDecor();});};
  var si=document.querySelector("#searchIn");if(si){si.oninput=function(){var q=si.value.toLowerCase();var l=document.querySelector("#searchList");l.innerHTML="";
    DECOR.forEach(function(g){g[1].forEach(function(c){if(c[0].toLowerCase().includes(q)){var it=document.createElement("div");it.className="s-conv";it.innerHTML='<span class="t">'+c[0]+'</span>';it.onclick=function(){toast("lista decorativa (aparência)","ok");document.querySelector(".overlay").hidden=true;};l.appendChild(it);}});});};}
  var dots=document.querySelectorAll(".s-conv .dots");dots.forEach(function(d){d.onclick=function(e){e.stopPropagation();toast("lista decorativa (aparência)","ok");};});
})();
