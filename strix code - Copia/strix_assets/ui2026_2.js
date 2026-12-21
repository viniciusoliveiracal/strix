
(function(){
 const q=s=>document.querySelector(s), stream=q("#stream"), input=q("#input");
 if(!stream||!input)return;
 const brand=q(".brand");if(brand)brand.setAttribute("aria-label","Strix Code");
 const paths={
  "mNova":"M12 5v14M5 12h14","mSearch":"M21 21l-5-5M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0",
  "mCoder":"M4 5h16v14H4zM7 9l3 3-3 3m5 0h5","mCriar":"M12 2l2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5z",
  "equipe":"M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2m12-18a4 4 0 0 1 0 8m4 8v-2a4 4 0 0 0-3-4M14 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0",
  "memoria":"M5 4h14v16H5zM8 8h8m-8 4h8m-8 4h5",
  "arquivos":"M3 6h7l2 2h9v12H3z","ajustes":"M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2",
  "midia":"M3 5h18v14H3zM10 9l5 3-5 3z"
 };
 document.querySelectorAll(".s-item,.nav-btn").forEach(b=>{
  const icon=b.querySelector(".ic"),path=paths[b.id]||paths[b.dataset.tab];
  if(!icon||!path)return;
  icon.innerHTML='<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+path+'"/></svg>';
  icon.style.display="grid";icon.style.placeItems="center";
 });
 const cards=[
  ["⌘","Criar código","Descreva uma funcionalidade nova.","Crie uma funcionalidade para "],
  ["⌕","Explorar projeto","Entenda os arquivos e a arquitetura.","Analise a estrutura deste projeto e explique os principais arquivos."],
  ["◇","Revisar código","Encontre problemas e melhorias.","Revise o código do projeto e identifique problemas e melhorias."],
  ["▷","Executar testes","Verifique o funcionamento do projeto.","Identifique e execute os testes disponíveis no projeto."]
 ];
 function home(){
  if(stream.querySelector(".deck-home"))return;
  const d=document.createElement("div");d.className="deck-home";
  d.innerHTML='<div class="deck-kicker">Strix Code · Workspace</div><h2>Em que vamos trabalhar?</h2><p>Peça ao Big Boss para criar, investigar ou revisar seu projeto. Você acompanha cada etapa por aqui.</p><div class="deck-cards"></div><div class="deck-context">Projeto local · '+ "" +'</div>';
  const grid=d.querySelector(".deck-cards");
  cards.forEach(c=>{const b=document.createElement("button");b.className="deck-card";
   const icon=document.createElement("i");icon.textContent=c[0];const text=document.createElement("span");
   const title=document.createElement("b");title.textContent=c[1];const sub=document.createElement("small");sub.textContent=c[2];
   text.append(title,sub);b.append(icon,text);b.onclick=()=>{input.value=c[3];input.dispatchEvent(new Event("input"));input.focus();};grid.appendChild(b);});
  const cwd=q("#cwdLabel");if(cwd&&cwd.textContent!=="…")d.querySelector(".deck-context").textContent=cwd.textContent;
  stream.appendChild(d);
 }
 function decorate(){
  const messages=stream.querySelectorAll(".msg,.tool,.approval");
  if(messages.length===1&&messages[0].classList.contains("boss")&&
     /^(Bem-vindo\. Eu sou o Big Boss|Nova conversa\. Peça uma tarefa)/.test(messages[0].querySelector(".bubble")?.textContent||"")){
    messages[0].remove();home();
  }else if(messages.length){const h=stream.querySelector(".deck-home");if(h)h.remove();}
  else home();
  stream.querySelectorAll(".msg.boss").forEach(m=>{
   if(m.querySelector(".deck-copy"))return;
   const b=document.createElement("button");b.className="deck-copy";b.textContent="Copiar resposta";
   b.onclick=async()=>{try{await navigator.clipboard.writeText(m.querySelector(".bubble").innerText);toast("Resposta copiada","ok");}catch(e){toast("Não foi possível copiar","err");}};
   m.appendChild(b);
  });
 }
 new MutationObserver(decorate).observe(stream,{childList:true});decorate();
 const latest=document.createElement("button");latest.className="deck-latest";latest.textContent="↓ Última mensagem";latest.hidden=true;
 q(".main").appendChild(latest);
 stream.addEventListener("scroll",()=>{latest.hidden=stream.scrollHeight-stream.scrollTop-stream.clientHeight<100;});
 latest.onclick=()=>{stream.scrollTo({top:stream.scrollHeight,behavior:"smooth"});latest.hidden=true;};
 const mute=q("#mute");if(mute){mute.title="Alternar sons";mute.setAttribute("aria-label","Alternar sons");}
 const sendButton=q("#send");if(sendButton){sendButton.title="Enviar (Enter)";sendButton.setAttribute("aria-label","Enviar mensagem");}
 document.addEventListener("keydown",e=>{
  if(e.key==="Escape"){const side=q(".side");if(side)side.classList.remove("open");const ov=q(".overlay:not([hidden])");if(ov&&!ov.id)ov.hidden=true;}
  if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="k"){e.preventDefault();const b=q("#mSearch");if(b)b.click();}
  if((e.ctrlKey||e.metaKey)&&e.shiftKey&&e.key.toLowerCase()==="o"){e.preventDefault();const b=q("#mNova");if(b)b.click();}
 });
 document.addEventListener("click",async e=>{
  const b=e.target.closest("#pjPick");if(!b)return;
  e.preventDefault();e.stopImmediatePropagation();b.disabled=true;
  const ov=q("#projOv");if(!ov){b.disabled=false;return;}
  const label=ov.querySelector("#pjPath");
  try{
   const r=await fetch("/api/pasta/selecionar",{method:"POST"});const j=await r.json();
   if(j.error)throw new Error(j.error);
   if(j.pasta){ov.querySelector("#pjPasta").value=j.pasta;if(label)label.textContent=j.pasta;
    const name=ov.querySelector("#pjNome");if(name&&!name.value)name.value=j.pasta.split(/[\\/]/).pop();}
  }catch(err){toast(err.message||"Seletor indisponível","err");const p=ov.querySelector("#pjPasta");if(p){p.type="text";p.style.display="block";p.focus();}}
  finally{b.disabled=false;}
 },true);
})();
