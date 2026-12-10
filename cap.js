(function(){
 try{
  if(!window.__mdHook){
    window.__mdHook=1; window.__mdItems={};
    window.__mdGrab=function(o,d){
      if(!o||typeof o!=='object'||d>7)return;
      try{ if(o.id&&o.author&&(o.video||o.imagePost)){ window.__mdItems[String(o.id)]=o; } }catch(e){}
      for(var k in o){ try{var v=o[k]; if(v&&typeof v==='object') window.__mdGrab(v,d+1);}catch(e){} }
    };
    try{ var of=window.fetch; if(of){ window.fetch=function(){ var p=of.apply(this,arguments);
      try{ p.then(function(r){ try{ r.clone().json().then(function(j){window.__mdGrab(j,0);},function(){}); }catch(e){} },function(){}); }catch(e){} return p; }; } }catch(e){}
    try{ var os=XMLHttpRequest.prototype.send; XMLHttpRequest.prototype.send=function(){
      try{ this.addEventListener('load',function(){ try{window.__mdGrab(JSON.parse(this.responseText),0);}catch(e){} }); }catch(e){}
      return os.apply(this,arguments); }; }catch(e){}
  }
  try{ var el=document.getElementById('__UNIVERSAL_DATA_FOR_REHYDRATION__')||document.getElementById('SIGI_STATE');
       if(el&&el.textContent&&el.textContent.length>40){ window.__mdGrab(JSON.parse(el.textContent),0); } }catch(e){}
  try{ document.querySelectorAll('video').forEach(function(v){v.muted=true;}); }catch(e){}
  try{ window.scrollBy(0, Math.max(800, window.innerHeight)); }catch(e){}
  function best(v){ if(v.downloadAddr)return v.downloadAddr; if(v.playAddr)return v.playAddr;
    var br=v.bitrateInfo||[]; for(var i=0;i<br.length;i++){var ul=((br[i].PlayAddr||{}).UrlList)||[];if(ul.length)return ul[ul.length-1];} return null; }
  var out=[]; var items=window.__mdItems||{};
  for(var id in items){ var it=items[id]; var author=((it.author||{}).uniqueId)||'';
    var ip=it.imagePost||{};
    if(ip.images&&ip.images.length){ for(var ix=0;ix<ip.images.length;ix++){ var u=((ip.images[ix].imageURL||{}).urlList)||[]; if(u.length) out.push({url:u[0],id:'tiktok_'+id+'_'+ix,kind:'image',author:author,aid:id}); } }
    else { var v=it.video||{}; var u=best(v); if(u) out.push({url:u,id:'tiktok_'+id,kind:'video',author:author,aid:id}); }
  }
  var body=(document.body.innerText||'');
  var captcha=/verify to continue|captcha|security check|slide to complete|drag the|puzzle/i.test(body);
  var login=/log in to tiktok|sign up for tiktok|log in to follow/i.test(body);
  return JSON.stringify({status:(captcha?'captcha':(out.length?'ok':'wait')),items:out,count:out.length,login:login});
 }catch(e){return JSON.stringify({status:'err',e:String(e).slice(0,90)});}
})();