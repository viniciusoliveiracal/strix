
(function(){
  var h1=document.querySelector(".brand h1");if(h1)h1.textContent="STRIX CODE";
  var bs=document.querySelector(".brand span");if(bs)bs.textContent="COMMAND DECK";
  document.title="Strix Code · Command Deck";
  document.querySelectorAll(".jarvis").forEach(function(n){n.remove();});
  document.querySelectorAll(".top-right .icon-btn").forEach(function(b){if(b.title==="Jarvis (voz)"||b.textContent==="🎙")b.remove();});
  if(window.speechSynthesis){var os=speechSynthesis.speak.bind(speechSynthesis);speechSynthesis.speak=function(u){try{speechSynthesis.cancel();}catch(e){}os(u);};}
  var SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  var S={enabled:false,phase:null,state:"off",wake:localStorage.getItem("bb_wake")||"jarvis",voice:true,noisy:false,cmdF:"",cmdL:"",appF:"",appL:"",rec:null,pending:false,approveId:null,safety:null,saw:false,conf:0,manual:false};
  var AU={ctx:null,an:null,stream:null,level:0,floor:0.02,margin:0.06,timer:null,cal:null};
  var box=document.createElement("div");box.className="jarvis hidden";
  box.innerHTML='<div class="j-orb" id="jOrb" data-state="off"><div class="j-core"></div></div>'
    +'<div class="j-vu"><i id="jVu"></i><span id="jGate"></span></div>'
    +'<div class="j-state" id="jState">desligado</div>'
    +'<div class="j-live" id="jLive">ligue, calibre o ruído e fale</div>'
    +'<div class="j-row"><input type="text" id="jWake" placeholder="nome (ex.: jarvis)"><label><input type="checkbox" id="jVoice" checked> voz</label></div>'
    +'<div class="j-row"><button class="btn ghost" id="jCal">Calibrar ruído</button><label>ruidoso <input type="checkbox" id="jNoisy"></label></div>'
    +'<div class="j-row"><label>sens.</label><input type="range" id="jSens" min="1" max="20" value="6"></div>'
    +'<div class="j-btns"><button class="btn gold" id="jPower">Ligar</button><button class="btn ghost" id="jHold">Segurar p/ falar</button><button class="btn red" id="jStop">PARAR</button></div>'
    +'<div class="j-hint">Fale o nome, espere o bip, fale o comando até terminar. "Segurar p/ falar" dita sem nome. PARAR mata comando travado.</div>';
  document.body.appendChild(box);
  var mic=document.createElement("button");mic.className="icon-btn";mic.id="jMic";mic.title="Jarvis (voz)";mic.textContent="🎙";
  var tr=document.querySelector(".top-right");if(tr)tr.prepend(mic);
  var nav=document.querySelector(".side");
  if(nav){var nb=document.createElement("button");nb.className="nav-btn";nb.innerHTML="🎙 Jarvis";nb.onclick=function(){box.classList.toggle("hidden");if(!box.classList.contains("hidden")&&!S.enabled)enable();};nav.insertBefore(nb,nav.querySelector(".side-status"));}
  var orb=box.querySelector("#jOrb"),stateEl=box.querySelector("#jState"),live=box.querySelector("#jLive"),wakeIn=box.querySelector("#jWake"),voiceIn=box.querySelector("#jVoice"),power=box.querySelector("#jPower"),hold=box.querySelector("#jHold"),stopB=box.querySelector("#jStop"),cal=box.querySelector("#jCal"),noisy=box.querySelector("#jNoisy"),sens=box.querySelector("#jSens"),vu=box.querySelector("#jVu"),gate=box.querySelector("#jGate");
  wakeIn.value=S.wake;
  var LABEL={off:"desligado",wake:"ouvindo o nome",active:"escutando comando",thinking:"processando",speaking:"falando",approve:"aguardando aprovação"};
  function norm(s){return String(s).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g,"");}
  function escRe(s){return s.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");}
  function wakeRe(){return new RegExp("\\b"+escRe(norm(S.wake))+"\\b");}
  function minConf(){return S.noisy?0.75:0.5;}
  function minAlnum(){return S.noisy?5:3;}
  function setState(st){S.state=st;orb.dataset.state=st;stateEl.textContent=LABEL[st]||st;}
  function chime(){try{if(typeof beep==="function"&&!(typeof muted!=="undefined"&&muted)){beep(880,.09,"sine",.05);setTimeout(function(){beep(1174,.12,"sine",.05);},100);}}catch(e){}}
  function stopRec(){try{if(S.rec)S.rec.stop();}catch(e){}S.rec=null;}
  function speechPresent(){return AU.level>(AU.floor+AU.margin);}
  function initMic(){if(AU.ctx||!navigator.mediaDevices)return;
    navigator.mediaDevices.getUserMedia({audio:{noiseSuppression:true,echoCancellation:true,autoGainControl:true}}).then(function(st){
      AU.stream=st;var AC=window.AudioContext||window.webkitAudioContext;AU.ctx=new AC();
      var src=AU.ctx.createMediaStreamSource(st);AU.an=AU.ctx.createAnalyser();AU.an.fftSize=1024;src.connect(AU.an);
      var buf=new Uint8Array(AU.an.fftSize);
      AU.timer=setInterval(function(){AU.an.getByteTimeDomainData(buf);var s=0;for(var i=0;i<buf.length;i++){var v=(buf[i]-128)/128;s+=v*v;}
        AU.level=Math.sqrt(s/buf.length);vu.style.width=Math.min(100,AU.level*320)+"%";gate.style.left=Math.min(98,(AU.floor+AU.margin)*320)+"%";
        if(S.phase==="command"&&speechPresent())S.saw=true;if(AU.cal)AU.cal.push(AU.level);},90);
    }).catch(function(){live.textContent="sem acesso ao mic para o medidor";});}
  function stopMic(){if(AU.timer)clearInterval(AU.timer);AU.timer=null;if(AU.stream){AU.stream.getTracks().forEach(function(t){t.stop();});AU.stream=null;}if(AU.ctx){try{AU.ctx.close();}catch(e){}AU.ctx=null;}AU.an=null;}
  function calibrate(){AU.cal=[];live.textContent="calibrando… fique em silêncio";
    setTimeout(function(){var a=AU.cal||[];AU.cal=null;if(a.length){AU.floor=Math.max(0.005,a.reduce(function(x,y){return x+y;},0)/a.length);live.textContent="ruído calibrado ("+AU.floor.toFixed(3)+")";}else live.textContent="não consegui medir o mic";},1500);}
  function pickVoice(){var vs=speechSynthesis.getVoices();for(var i=0;i<vs.length;i++){if(/^pt/i.test(vs[i].lang))return vs[i];}return null;}
  function ttsText(t){return String(t).replace(/```[\s\S]*?```/g," (código na tela) ").replace(/`([^`]+)`/g,"$1").replace(/[#*_>\-]/g," ").replace(/\s+/g," ").trim().slice(0,700);}
  function errHandler(ev){var e=ev.error;
    if(e==="not-allowed"||e==="service-not-allowed"){disable();live.textContent="microfone negado pelo navegador";}
    else if(e==="network"){live.textContent="reconhecimento de fala indisponível (rede)";}
    else if(e==="no-speech"&&S.phase==="command"){finishCommand();}}
  function startWake(){if(!SR||!S.enabled)return;stopRec();S.phase="wake";setState("wake");
    var r=new SR();r.lang="pt-BR";r.continuous=true;r.interimResults=true;S.rec=r;
    r.onresult=function(ev){var all="",conf=0;for(var i=0;i<ev.results.length;i++){var res=ev.results[i];all+=res[0].transcript+" ";if(res.isFinal)conf=Math.max(conf,res[0].confidence||0);}
      live.textContent=all.trim()||"ouvindo o nome…";
      if(wakeRe().test(norm(all))&&(conf>=minConf()*0.8||speechPresent()))beginCommand(false);};
    r.onend=function(){if(S.enabled&&S.phase==="wake")setTimeout(startWake,250);};
    r.onerror=errHandler;try{r.start();}catch(e){}}
  function beginCommand(manual){stopRec();S.phase="command";S.cmdF="";S.cmdL="";S.saw=false;S.conf=0;S.manual=!!manual;setState("active");if(!manual)chime();live.textContent="pode falar…";
    clearTimeout(S.safety);S.safety=setTimeout(finishCommand,25000);
    var r=new SR();r.lang="pt-BR";r.continuous=false;r.interimResults=true;S.rec=r;
    r.onresult=function(ev){var fin="",inter="";for(var i=0;i<ev.results.length;i++){var res=ev.results[i];if(res.isFinal){fin+=res[0].transcript+" ";S.conf=Math.max(S.conf,res[0].confidence||0);}else inter+=res[0].transcript+" ";}
      if(fin)S.cmdF=fin;S.cmdL=inter;live.textContent=(fin||inter).trim()||"escutando…";};
    r.onend=function(){if(S.phase==="command"&&!S.manual)finishCommand();};
    r.onerror=errHandler;try{r.start();}catch(e){if(!manual)finishCommand();}}
  function finishCommand(){if(S.phase!=="command")return;S.phase=null;clearTimeout(S.safety);stopRec();
    var cmd=(S.cmdF||S.cmdL).trim();S.cmdF="";S.cmdL="";
    var alnum=cmd.replace(/[^a-z0-9à-ú]/gi,"").length;
    if(alnum<minAlnum()||!(S.saw||S.conf>=minConf()||S.manual)){live.textContent="descartado (ruído/curto)";if(S.enabled)startWake();else setState("off");return;}
    setState("thinking");S.pending=true;live.textContent="→ "+cmd;
    fetch("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({text:cmd})}).catch(function(){if(S.enabled)startWake();else setState("off");});}
  function beginApprove(){stopRec();S.phase="approve";S.appF="";S.appL="";setState("approve");
    clearTimeout(S.safety);S.safety=setTimeout(function(){if(S.phase==="approve"){S.phase=null;if(S.enabled)startWake();}},12000);
    var r=new SR();r.lang="pt-BR";r.continuous=false;r.interimResults=true;S.rec=r;
    r.onresult=function(ev){var fin="",inter="";for(var i=0;i<ev.results.length;i++){var res=ev.results[i];if(res.isFinal)fin+=res[0].transcript+" ";else inter+=res[0].transcript+" ";}
      if(fin)S.appF=fin;S.appL=inter;live.textContent=(fin||inter).trim();};
    r.onend=function(){if(S.phase!=="approve")return;S.phase=null;clearTimeout(S.safety);stopRec();
      var t=norm(S.appF||S.appL);
      if(/aprovar|sim|pode|confirmar|autorizo/.test(t))approve(true);
      else if(/recusar|nao|nega|negar/.test(t))approve(false);
      else{live.textContent="não entendi; use os botões";if(S.enabled)startWake();}};
    r.onerror=errHandler;try{r.start();}catch(e){}}
  function approve(ok){if(S.approveId){fetch("/api/approve",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({id:S.approveId,ok:ok})});S.approveId=null;}setState("thinking");}
  function defaultAfter(){if(S.enabled){setState("wake");startWake();}else setState("off");}
  function speak(text,cb){if(!S.voice||!window.speechSynthesis){(cb||defaultAfter)();return;}
    setState("speaking");stopRec();
    var u=new SpeechSynthesisUtterance(ttsText(text));u.lang="pt-BR";var v=pickVoice();if(v)u.voice=v;
    u.onend=cb||defaultAfter;u.onerror=cb||defaultAfter;speechSynthesis.speak(u);}
  function enable(){if(!SR){box.classList.remove("hidden");live.textContent="este navegador não tem reconhecimento de fala (use Chrome/Edge)";return;}
    S.enabled=true;box.classList.add("on");power.textContent="Desligar";initMic();startWake();}
  function disable(){S.enabled=false;S.phase=null;box.classList.remove("on");power.textContent="Ligar";setState("off");stopRec();stopMic();clearTimeout(S.safety);if(window.speechSynthesis)speechSynthesis.cancel();}
  function stopAll(){fetch("/api/cancel",{method:"POST"});if(window.speechSynthesis)speechSynthesis.cancel();stopRec();clearTimeout(S.safety);S.phase=null;S.pending=false;S.approveId=null;live.textContent="parado";if(S.enabled)startWake();else setState("off");}
  power.onclick=function(){S.enabled?disable():enable();};
  mic.onclick=function(){box.classList.toggle("hidden");if(!box.classList.contains("hidden")&&!S.enabled)enable();};
  hold.addEventListener("pointerdown",function(e){e.preventDefault();if(!S.enabled)enable();beginCommand(true);});
  hold.addEventListener("pointerup",function(){if(S.phase==="command")finishCommand();});
  hold.addEventListener("pointerleave",function(){if(S.phase==="command"&&S.manual)finishCommand();});
  stopB.onclick=stopAll;cal.onclick=calibrate;
  noisy.onchange=function(){S.noisy=noisy.checked;};
  sens.oninput=function(){AU.margin=(+sens.value)/100;};
  orb.onclick=function(){if(S.state==="speaking"&&window.speechSynthesis){speechSynthesis.cancel();defaultAfter();}};
  wakeIn.onchange=function(){S.wake=wakeIn.value.trim()||"jarvis";localStorage.setItem("bb_wake",S.wake);};
  voiceIn.onchange=function(){S.voice=voiceIn.checked;};
  var orig=window.renderEvent;
  if(typeof orig==="function"){window.renderEvent=function(e){orig(e);
    if(!S.enabled)return;
    if(e.kind==="approval"){S.approveId=e.id;speak("Preciso de aprovação para "+(e.msg||"")+". Diga aprovar ou recusar.",beginApprove);}
    else if(e.kind==="approval_done"){S.approveId=null;if(S.state!=="speaking")defaultAfter();}
    else if(e.kind==="boss"&&S.pending){S.pending=false;speak(e.text);}
    else if(e.kind==="done"&&S.state==="thinking"&&!S.pending){defaultAfter();}};}
})();
