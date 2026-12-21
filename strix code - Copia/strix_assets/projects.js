(function(){
  function decorate(){
    const list=document.querySelector("#projList");if(!list)return;
    list.querySelectorAll(".s-proj").forEach(row=>{
      if(row.querySelector(".project-manage"))return;
      const name=row.querySelector(".p b")?.textContent ||
        row.querySelector(".p")?.firstChild?.textContent || "";
      const folder=row.querySelector(".p small")?.textContent || "";
      const button=document.createElement("button");button.type="button";button.className="project-manage";
      button.textContent="⋯";button.title="Editar ou excluir projeto";button.setAttribute("aria-label",button.title);
      button.onclick=async e=>{
        e.stopPropagation();
        try{
          const data=await fetch("/api/projetos").then(r=>r.json());
          const p=data.projs.find(p=>p.pasta===folder && p.nome===name.trim());
          if(p) open(p);
        }catch(err){toast("Não foi possível carregar o projeto.","err");}
      };
      row.appendChild(button);
    });
  }
  function open(p){
    const overlay=document.createElement("div");overlay.className="project-dialog";
    overlay.innerHTML='<form><h2>Gerenciar projeto</h2><label>Nome<input name="nome" required></label>'+
      '<label>Pasta existente<input name="pasta" required></label>'+
      '<button type="button" class="btn ghost" data-act="folder">Selecionar pasta</button>'+
      '<div class="error" role="alert"></div><div class="actions">'+
      '<button class="btn gold" type="submit">Salvar</button><button type="button" class="btn red" data-act="delete">Excluir projeto</button>'+
      '<button type="button" class="btn ghost" data-act="close">Cancelar</button></div></form>';
    const form=overlay.querySelector("form"), error=form.querySelector(".error");
    form.elements.nome.value=p.nome;form.elements.pasta.value=p.pasta;
    async function send(url,data){
      const r=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
      const j=await r.json();if(!r.ok)throw new Error(j.error||"Falha ao salvar.");
      location.reload();
    }
    form.onsubmit=async e=>{e.preventDefault();try{
      await send("/api/projeto/editar",{id:p.id,nome:form.elements.nome.value,pasta:form.elements.pasta.value});
    }catch(err){error.textContent=err.message;}};
    form.querySelector('[data-act="close"]').onclick=()=>overlay.remove();
    form.querySelector('[data-act="delete"]').onclick=async()=>{
      if(!confirm("Remover este projeto da lista? Os arquivos da pasta serão mantidos."))return;
      try{await send("/api/projeto/delete",{id:p.id});}catch(err){error.textContent=err.message;}
    };
    form.querySelector('[data-act="folder"]').onclick=async()=>{
      try{const j=await fetch("/api/pasta/selecionar",{method:"POST"}).then(r=>r.json());
        if(j.error)throw new Error(j.error);if(j.pasta)form.elements.pasta.value=j.pasta;
      }catch(err){error.textContent=err.message;}
    };
    overlay.onclick=e=>{if(e.target===overlay)overlay.remove();};
    document.body.appendChild(overlay);form.elements.nome.focus();
  }
  const list=document.querySelector("#projList");
  if(list)new MutationObserver(decorate).observe(list,{childList:true});
  decorate();
})();
