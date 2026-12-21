
(function(){
  function kill(){
    ["#mCom","#mCria","#thumbs","#tab-comunidade","#tab-criacoes"].forEach(function(sel){var n=document.querySelector(sel);if(n)n.remove();});
    document.querySelectorAll(".s-item").forEach(function(b){var t=(b.textContent||"").trim();if(t==="Comunidade"||t==="Minha criação")b.remove();});
  }
  kill();
  const side=document.querySelector(".side");
  if(side)new MutationObserver(kill).observe(side,{childList:true});
  var os=window.switchTab;
  if(typeof os==="function"){window.switchTab=function(n){if(n==="comunidade"||n==="criacoes")n="chat";return os(n);};}
})();
