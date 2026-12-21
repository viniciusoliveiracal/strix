
(function(){
  var eng=document.querySelector("#mEng");
  if(eng&&!eng.querySelector('[data-e="universal"]')){
    var b=document.createElement("button");b.dataset.e="universal";b.textContent="Universal";
    eng.prepend(b);
    b.onclick=function(){eng.querySelectorAll("button").forEach(function(x){x.classList.toggle("on",x===b);});};
  }
  var mem=document.querySelector("#tab-memoria");
  if(mem&&!mem.querySelector("#selfBox")){
    var d=document.createElement("div");d.id="selfBox";d.className="form";
    d.innerHTML='<label>memória do agente (auto — ele edita e relê todo prompt)</label><textarea id="selfTa" rows="6" style="width:100%;font-family:var(--mono);font-size:12px"></textarea><div class="row"><button class="btn gold" id="selfSave">Salvar</button><button class="btn ghost" id="selfReload">Recarregar</button></div>';
    mem.appendChild(d);
    function load(){fetch("/api/selfmem").then(function(r){return r.json();}).then(function(j){d.querySelector("#selfTa").value=j.texto||"";});}
    d.querySelector("#selfSave").onclick=function(){fetch("/api/selfmem",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({texto:d.querySelector("#selfTa").value})}).then(function(){load();});};
    d.querySelector("#selfReload").onclick=load;
    load();
  }
})();
