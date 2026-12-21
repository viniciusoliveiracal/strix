(function(){
  const composer=document.querySelector(".composer-foot");
  if(!composer)return;
  const panel=document.createElement("div");panel.className="effort-picker";
  panel.innerHTML='<label for="effortMode">Esforço</label>'+
    '<select id="effortMode"><option value="baixo">Baixo</option><option value="medio">Médio</option>'+
    '<option value="alto">Alto</option><option value="extra_alto">Extra alto</option>'+
    '<option value="persistente">Persistente</option></select>';
  composer.prepend(panel);
  const select=panel.querySelector("select");
  const descriptions={
    baixo:"Tarefas rápidas, até 8 etapas.",
    medio:"Equilíbrio entre tempo e profundidade, até 16 etapas.",
    alto:"Tarefas complexas, até 25 etapas.",
    extra_alto:"Mais espaço para investigar e testar, até 60 etapas.",
    persistente:"Revisa o resultado e continua até a revisão aprovar ou você parar. Pode consumir muitos tokens e gerar custos. O limite de chamadas por minuto continua ativo."
  };
  function describe(){select.title=descriptions[select.value]||"";}
  let saved=select.value;
  fetch("/api/esforco").then(r=>r.json()).then(j=>{select.value=saved=j.mode;describe();}).catch(()=>{});
  select.onchange=async()=>{
    describe();
    try{
      const r=await fetch("/api/esforco",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({mode:select.value})});
      const j=await r.json();if(!r.ok)throw new Error(j.error||"Falha ao salvar.");
      saved=select.value;
    }catch(e){select.value=saved;describe();toast(e.message,"err");}
  };
})();
