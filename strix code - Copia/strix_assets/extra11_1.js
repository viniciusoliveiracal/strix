
(function(){
  ["#mCom","#mCria","#thumbs"].forEach(function(sel){var n=document.querySelector(sel);if(n)n.remove();});
  ["tab-comunidade","tab-criacoes"].forEach(function(id){var n=document.getElementById(id);if(n)n.remove();});
  function transform(ov){
    var pasta=ov.querySelector("#pjPasta");if(!pasta||pasta.dataset.fp)return;pasta.dataset.fp="1";
    pasta.type="hidden";
    var wrap=document.createElement("div");
    wrap.innerHTML='<label style="font-size:11px;color:var(--dim)">pasta no computador</label>'
      +'<div style="display:flex;gap:8px;align-items:center;margin:6px 0 12px">'
      +'<button class="btn ghost" id="pjPick" type="button">📁 Selecionar pasta…</button>'
      +'<span id="pjPath" style="font-size:11px;color:var(--cyan);word-break:break-all">(nenhuma)</span></div>'
      +'<input type="file" id="pjDir" webkitdirectory directory multiple style="display:none">';
    pasta.parentNode.insertBefore(wrap,pasta);
    var file=wrap.querySelector("#pjDir"),pick=wrap.querySelector("#pjPick"),lab=wrap.querySelector("#pjPath");
    pick.onclick=function(){file.click();};
    file.onchange=function(){
      var fs=file.files;if(!fs||!fs.length)return;
      var rel=fs[0].webkitRelativePath||fs[0].name;var name=rel.split("/")[0];
      var samples=[];for(var i=0;i<Math.min(fs.length,5);i++){var r=fs[i].webkitRelativePath.split("/").slice(1).join("/");if(r)samples.push(r);}
      lab.textContent="resolvendo…";
      fetch("/api/projeto/resolve",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name:name,samples:samples})})
        .then(function(r){return r.json();}).then(function(j){
          if(j.pasta){pasta.value=j.pasta;lab.textContent=j.pasta;var nm=ov.querySelector("#pjNome");if(nm&&!nm.value)nm.value=name;}
          else{lab.textContent="não achei automaticamente; digite o caminho:";pasta.type="text";pasta.style.display="block";pasta.placeholder="C:\\...\\pasta";pasta.focus();}
        });
    };
  }
  new MutationObserver(function(muts){muts.forEach(function(m){m.addedNodes.forEach(function(n){if(n.nodeType===1){if(n.id==="projOv")transform(n);if(n.querySelector){var ov=n.querySelector("#projOv");if(ov)transform(ov);}}});});}).observe(document.body,{childList:true});
  var ex=document.querySelector("#projOv");if(ex)transform(ex);
})();
