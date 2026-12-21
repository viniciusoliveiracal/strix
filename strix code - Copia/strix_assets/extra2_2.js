
(function(){
  var mode=localStorage.getItem("bb_vmode")||"resumo";
  var VM={completo:"🗣",resumo:"🤏",mudo:"🔇"};
  function short(t){t=String(t).replace(/```[\s\S]*?```/g," código na tela. ").replace(/[#*`>_]/g," ").replace(/\s+/g," ").trim();
    var ss=t.match(/[^.!?]+[.!?]?/g)||[t];return ss.slice(0,2).join(" ").trim().slice(0,200);}
  if(window.speechSynthesis){var os=speechSynthesis.speak.bind(speechSynthesis);
    speechSynthesis.speak=function(u){if(mode==="mudo")return;if(mode==="resumo")u.text=short(u.text);os(u);};}
  var vb=document.createElement("button");vb.className="icon-btn";vb.id="vMode";vb.title="quanto o Jarvis fala";
  function paint(){vb.textContent=VM[mode];}
  paint();
  vb.onclick=function(){mode=mode==="completo"?"resumo":mode==="resumo"?"mudo":"completo";localStorage.setItem("bb_vmode",mode);paint();
    if(mode==="mudo"&&window.speechSynthesis)speechSynthesis.cancel();};
  var tr=document.querySelector(".top-right");if(tr)tr.prepend(vb);
  var nav=document.querySelector(".side");var main=document.querySelector(".main");
  if(nav&&main){
    var nb=document.createElement("button");nb.className="nav-btn";nb.dataset.tab="midia";nb.innerHTML="📺 Mídia";
    nb.onclick=function(){switchTab("midia");};
    nav.insertBefore(nb,nav.querySelector(".side-status"));
    var sec=document.createElement("section");sec.className="tab";sec.id="tab-midia";
    sec.innerHTML='<div class="panel-head"><h2>Mídia</h2><div class="sub">pesquise Google/YouTube/Twitch e assista vídeos</div></div>'
      +'<div class="meng" id="mEng"><button data-e="web" class="on">Web</button><button data-e="google">Google</button><button data-e="youtube">YouTube</button><button data-e="twitch">Twitch</button></div>'
      +'<div class="mbar"><input id="mQ" placeholder="o que pesquisar…"><button class="btn gold" id="mGo">Buscar</button></div>'
      +'<div class="mres" id="mRes"></div>'
      +'<div class="mvid"><div class="mbar"><input id="mUrl" placeholder="cole URL de vídeo (YouTube/Twitch/página)"><button class="btn ghost" id="mVer">Ver vídeo</button></div><div id="mVid"></div></div>';
    main.appendChild(sec);
    var eng="web";
    sec.querySelector("#mEng").addEventListener("click",function(e){var b=e.target.closest("button");if(!b)return;eng=b.dataset.e;
      sec.querySelectorAll("#mEng button").forEach(function(x){x.classList.toggle("on",x===b);});});
    function renderRes(txt){var box=sec.querySelector("#mRes");box.innerHTML="";
      var blocks=String(txt).split(/\n(?=\d+\.\s)/);
      blocks.forEach(function(b){var ls=b.split("\n");var t=ls[0].replace(/^\d+\.\s*/,"");var url=(ls[1]||"").trim();var sub=ls.slice(2).join(" ");
        var d=document.createElement("div");d.className="mcard";
        d.innerHTML="<div>"+t.replace(/</g,"&lt;")+"</div>"+(url.startsWith("http")?"<a href='"+url+"' target='_blank' rel='noopener'>"+url+"</a>":"")+(sub?"<div class='sub'>"+sub.replace(/</g,"&lt;")+"</div>":"");
        box.appendChild(d);});
      if(!blocks.length||!txt)box.innerHTML="<div class='sub' style='color:var(--dim)'>sem resultados</div>";}
    function doSearch(){var q=sec.querySelector("#mQ").value.trim();if(!q)return;
      sec.querySelector("#mRes").innerHTML="<div class='sub' style='color:var(--dim)'>buscando…</div>";
      fetch("/api/search?engine="+eng+"&q="+encodeURIComponent(q)).then(function(r){return r.json();}).then(function(j){renderRes(j.results);}).catch(function(){renderRes("");});}
    sec.querySelector("#mGo").onclick=doSearch;
    sec.querySelector("#mQ").addEventListener("keydown",function(e){if(e.key==="Enter")doSearch();});
    sec.querySelector("#mVer").onclick=function(){var u=sec.querySelector("#mUrl").value.trim();if(!u)return;
      var box=sec.querySelector("#mVid");box.innerHTML="<div class='sub' style='color:var(--dim)'>lendo vídeo…</div>";
      fetch("/api/video?url="+encodeURIComponent(u)).then(function(r){return r.json();}).then(function(j){
        var y=u.match(/(?:v=|youtu\.be\/|shorts\/)([A-Za-z0-9_-]{11})/);
        box.innerHTML=(y?"<iframe src='https://www.youtube.com/embed/"+y[1]+"' allowfullscreen></iframe>":"")+"<pre>"+String(j.info).replace(/</g,"&lt;")+"</pre>";
      }).catch(function(){box.innerHTML="<div class='sub' style='color:var(--red)'>erro ao ler vídeo</div>";});};
  }
})();
