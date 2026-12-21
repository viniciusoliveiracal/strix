
(function(){
  var FENCE=String.fromCharCode(96,96,96);
  var ICON={copy:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/></svg>',ok:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><path d="M4 12.5l5 5L20 6.5"/></svg>',dl:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3v12m0 0l-4-4m4 4l4-4"/><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/></svg>',chev:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M6 9l6 6 6-6"/></svg>'};
  function esc(s){return String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));}
  var KW=/\b(def|return|import|from|class|if|elif|else|for|while|try|except|finally|with|as|lambda|pass|break|continue|global|yield|raise|assert|del|in|not|and|or|is|None|True|False|function|const|let|var|new|await|async|typeof|throw|catch|switch|case|default|do|echo|print|then|fi|done|pip|python|pyinstaller)\b/g;
  function plain(t){return esc(t).replace(KW,'<span class="kw">$1</span>').replace(/\b(\d[\d_.]*)\b/g,'<span class="num">$1</span>').replace(/([A-Za-z_]\w*)(?=\()/g,'<span class="fn">$1</span>');}
  function hl(src){try{var out="",i=0,n=src.length,g=0;while(i<n&&g++<200000){var c=src[i];
    if(c==="#"||(c==="/"&&src[i+1]==="/")){var j=src.indexOf("\n",i);if(j<0)j=n;out+='<span class="com">'+esc(src.slice(i,j))+'</span>';i=j;continue;}
    if(c==="/"&&src[i+1]==="*"){var j2=src.indexOf("*/",i+2);j2=j2<0?n:j2+2;out+='<span class="com">'+esc(src.slice(i,j2))+'</span>';i=j2;continue;}
    if(c==='"'||c==="'"||c==="`"){var q=c,j3=i+1;while(j3<n&&src[j3]!==q){if(src[j3]==="\\")j3++;j3++;}j3=Math.min(j3+1,n);out+='<span class="str">'+esc(src.slice(i,j3))+'</span>';i=j3;continue;}
    var j4=i;while(j4<n&&"#'\"`/".indexOf(src[j4])<0)j4++;if(j4===i)j4=i+1;out+=plain(src.slice(i,j4));i=j4;}return out;}catch(e){return esc(src);}}
  var EXT={python:"py",py:"py",bash:"sh",sh:"sh",shell:"sh",console:"sh",powershell:"ps1",ps1:"ps1",ps:"ps1",javascript:"js",js:"js",json:"json",html:"html",css:"css",sql:"sql",yaml:"yml",text:"txt",txt:"txt"};
  function codeCard(lang,code){try{lang=(lang||"text").toLowerCase();var lines=code.replace(/\n+$/,"").split("\n");var gut=lines.map(function(_,i){return i+1;}).join("\n");var ext=EXT[lang]||"txt";
    return '<div class="cc" data-ext="'+ext+'" data-code="'+encodeURIComponent(code)+'"><div class="cc-head"><span class="cc-dot"></span><span class="cc-lang">'+esc(lang)+'</span><span class="cc-actions"><button class="cc-btn" data-act="copy" title="copiar">'+ICON.copy+'</button><button class="cc-btn" data-act="dl" title="baixar">'+ICON.dl+'</button><button class="cc-btn" data-act="fold" title="recolher">'+ICON.chev+'</button></span></div><div class="cc-body"><pre class="cc-gutter">'+gut+'</pre><pre class="cc-code">'+hl(code)+'</pre></div></div>';}catch(e){return '<pre class="cc-code">'+esc(code)+'</pre>';}}
  function md(src){var lines=src.split("\n"),out=[],inCode=false,buf=[],lang="";function flush(){if(buf.length){out.push(codeCard(lang,buf.join("\n")));buf=[];}}
    for(var i=0;i<lines.length;i++){var L=lines[i],t=L.trim();
      if(t.indexOf(FENCE)===0||t.indexOf("~~~")===0){if(inCode){flush();inCode=false;}else{inCode=true;lang=t.replace(/^(```|~~~)/,"").trim().split(/\s+/)[0]||"";}continue;}
      if(inCode){buf.push(L);continue;}
      var e=esc(L);e=e.replace(/`([^`]+)`/g,'<code class="inl">$1</code>').replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>').replace(/\[([^\]]+)\]\((https?:[^)]+)\)/g,'<a href="$2" target="_blank" rel="noopener">$1</a>');
      if(/^###\s/.test(t)){out.push('<h3>'+e.replace(/^###\s/,'')+'</h3>');continue;}
      if(/^##\s/.test(t)){out.push('<h2>'+e.replace(/^##\s/,'')+'</h2>');continue;}
      if(/^#\s/.test(t)){out.push('<h1>'+e.replace(/^#\s/,'')+'</h1>');continue;}
      if(/^[-*]\s/.test(t)){out.push('<ul><li>'+e.replace(/^[-*]\s/,'')+'</li></ul>');continue;}
      if(/^\d+\.\s/.test(t)){out.push('<ol><li>'+e.replace(/^\d+\.\s/,'')+'</li></ol>');continue;}
      out.push(e?'<div>'+e+'</div>':'<div style="height:6px"></div>');}
    flush();if(!out.length)return '<div>'+esc(src)+'</div>';return out.join("");}
  function hasContent(h){if(!h)return false;if(h.indexOf('class="cc"')>=0)return true;return h.replace(/<[^>]*>/g,"").replace(/\s/g,"").length>0;}
  function upgrade(root){root.querySelectorAll(".msg.boss .bubble").forEach(function(b){if(b.dataset.md)return;var raw=b.textContent;b.dataset.md="1";
    if(!(raw.indexOf(FENCE)>=0||raw.indexOf("~~~")>=0||/[#*`]/.test(raw)))return;
    try{var h=md(raw);if(hasContent(h))b.innerHTML=h;else b.textContent=raw;}catch(e){b.textContent=raw;}
    if(!b.textContent.trim()&&!b.querySelector(".cc"))b.textContent=raw;});}
  var st=document.getElementById("stream");
  if(st){upgrade(st);
    st.addEventListener("click",function(e){var b=e.target.closest(".cc-btn");if(!b)return;var cc=b.closest(".cc"),act=b.dataset.act;
      if(act==="fold"){cc.classList.toggle("collapsed");b.classList.toggle("flip");return;}
      var raw=decodeURIComponent(cc.dataset.code||"");
      if(act==="copy"){if(navigator.clipboard)navigator.clipboard.writeText(raw);b.classList.add("ok");b.innerHTML=ICON.ok;setTimeout(function(){b.classList.remove("ok");b.innerHTML=ICON.copy;},1200);}
      else if(act==="dl"){var blob=new Blob([raw],{type:"text/plain;charset=utf-8"});var a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="bigboss-snippet."+cc.dataset.ext;document.body.appendChild(a);a.click();a.remove();setTimeout(function(){URL.revokeObjectURL(a.href);},2000);b.classList.add("ok");setTimeout(function(){b.classList.remove("ok");},1200);}});}
  var ch=document.getElementById("chips");
  if(ch){["/desfazer","/projeto","/parar"].forEach(function(c){var b=document.createElement("button");b.textContent=c;b.onclick=function(){document.getElementById("input").value=c;document.getElementById("send").click();};ch.prepend(b);});}
  if(typeof CMDS!=="undefined"){CMDS.push(["/desfazer","restaura",0],["/backups","backups",0],["/projeto","README",0],["/orcamento","tokens",0],["/parar","para tudo",0]);}
})();
