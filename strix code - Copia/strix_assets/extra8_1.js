
(function(){
  var host=document.querySelector("#rateInfo");
  if(!host){var aj=document.querySelector("#tab-ajustes");if(aj){host=document.createElement("div");host.id="rateInfo";host.className="form";aj.appendChild(host);}}
  if(host&&!host.querySelector("#rlOn")){
    var d=document.createElement("div");
    d.innerHTML='<label><input type="checkbox" id="rlOn"> ativar rate limit</label>'
      +'<div class="row"><div><label>chamadas/min</label><input id="rlCalls" type="number" min="1"></div>'
      +'<div><label>tokens/resposta</label><input id="rlTok" type="number" min="500" step="500"></div></div>'
      +'<div class="row"><button class="btn gold" id="rlSave">Salvar</button></div>';
    host.appendChild(d);
    function load(){fetch("/api/ratelimit").then(function(r){return r.json();}).then(function(j){
      d.querySelector("#rlOn").checked=j.enabled;d.querySelector("#rlCalls").value=j.calls_min;d.querySelector("#rlTok").value=j.turn_tokens;});}
    d.querySelector("#rlSave").onclick=function(){fetch("/api/ratelimit",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({enabled:d.querySelector("#rlOn").checked,calls_min:+d.querySelector("#rlCalls").value,turn_tokens:+d.querySelector("#rlTok").value})}).then(function(r){return r.json();}).then(load);};
    load();
  }
})();
