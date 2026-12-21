
(function(){
  var provSel=document.querySelector("#setProvider");
  if(provSel){var row=provSel.closest(".row");if(row)row.remove();}
  var ms=document.querySelector("#setModel");
  function paintGrouped(){
    fetch("/api/models_all").then(function(r){return r.json();}).then(function(j){
      if(!ms)return;
      ms.innerHTML="";
      Object.keys(j.models).forEach(function(prov){
        var og=document.createElement("optgroup");og.label=prov.toUpperCase()+" ("+(j.models[prov].length||0)+" modelos)";
        (j.models[prov].length?j.models[prov]:[DEFAULTS_FALLBACK(prov)]).forEach(function(m){
          var o=document.createElement("option");o.value=prov+":"+m;o.textContent=m;og.appendChild(o);});
        ms.appendChild(og);});
      ms.value=j.current;
      var chip=document.querySelector("#modelChip");if(chip)chip.textContent=j.current;
    });
  }
  function DEFAULTS_FALLBACK(p){return p==="groq"?"openai/gpt-oss-20b":p==="openai"?"gpt-4o-mini":"claude-sonnet-4-5";}
  if(ms){ms.onchange=function(){fetch("/api/settings",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({model:ms.value})}).then(function(r){return r.json();}).then(function(j){var chip=document.querySelector("#modelChip");if(chip)chip.textContent=j.provider+" · "+j.model;});};}
  var ap=document.querySelector("#setApply");
  if(ap){ap.onclick=function(){fetch("/api/settings",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({model:ms?ms.value:undefined,auto:document.querySelector("#setAuto").checked,paralelo:+document.querySelector("#setParalelo").value,ctx:+document.querySelector("#setCtx").value,maxout:+document.querySelector("#setMaxout").value,cmdtimeout:+document.querySelector("#setCmd").value})}).then(function(r){return r.json();}).then(function(j){var chip=document.querySelector("#modelChip");if(chip)chip.textContent=j.provider+" · "+j.model;paintGrouped();});};}
  var aj=document.querySelector("#tab-ajustes");
  if(aj&&!aj.querySelector("#rateInfo")){
    var d=document.createElement("div");d.id="rateInfo";d.className="form";
    d.innerHTML='<label>rate limits</label><div style="font-family:var(--mono);font-size:12px;color:var(--dim)" id="rateTxt">…</div>';
    aj.appendChild(d);
    setInterval(function(){fetch("/api/rate").then(function(r){return r.json();}).then(function(j){
      d.querySelector("#rateTxt").textContent="chamadas/min: "+j.calls_last_min+"/"+j.max+" · tokens desta resposta: "+j.turn_tokens+"/"+j.max_turn;});},2000);
  }
  paintGrouped();
})();
