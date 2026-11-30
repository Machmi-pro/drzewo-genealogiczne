(function(){
  var tw=document.getElementById('tab-w'),tl=document.getElementById('tab-l'),pw=document.getElementById('widok-w'),pl=document.getElementById('widok-l'),hint=document.getElementById('thint');
  var sc=document.getElementById('tscroll'),sizer=document.getElementById('vsizer'),cv=document.getElementById('vcanvas'),svg=document.getElementById('vlines');
  var blocks=[].slice.call(cv.querySelectorAll('.vblock')),bands=[].slice.call(cv.querySelectorAll('.vband'));
  var S=0.35,W=0,H=0,laid=false;

  // Układ pionowy: pasy pokoleń od najstarszego (góra) do Pokolenia 1 (dół)
  function layout(){
    if(pw.hidden)return;
    var bw=blocks[0].offsetWidth,pitch=bw+28,pad=16,head=34,gap=56,y=12,maxc=0,byId={};
    blocks.forEach(function(b){byId[b.id]=b;maxc=Math.max(maxc,+b.dataset.col);});
    bands.forEach(function(band){
      var g=band.dataset.gen,hmax=0;
      band.style.top=y+'px';
      blocks.forEach(function(b){if(b.dataset.gen!==g)return;
        b.style.left=(pad+ +b.dataset.col*pitch)+'px';b.style.top=(y+head)+'px';hmax=Math.max(hmax,b.offsetHeight);});
      y+=head+hmax+gap;
    });
    W=pad*2+(maxc+1)*pitch-28;H=y;
    var d='',paths=[];
    blocks.forEach(function(b){
      var ups=(b.dataset.up||'').split(' ').filter(Boolean);
      ups.forEach(function(u,i){var p=byId['v-'+u];if(!p)return;
        var sx=p.offsetLeft+bw/2,sy=p.offsetTop+p.offsetHeight,ex=b.offsetLeft+bw/2+(ups.length>1?(i?10:-10):0),ey=b.offsetTop,my=ey-gap/2+6;
        var cls=p.classList.contains('her')?'her':p.classList.contains('his')?'his':'main';
        paths.push('<path class="'+cls+'" d="M'+sx+' '+sy+'V'+my+'H'+ex+'V'+ey+'"/>');});
    });
    svg.setAttribute('width',W);svg.setAttribute('height',H);svg.innerHTML=paths.join('');
    cv.style.width=W+'px';cv.style.height=H+'px';
    zoom(S,true);laid=true;labels();
  }
  function zoom(s,keep){
    var cx=(sc.scrollLeft+sc.clientWidth/2)/S,cy=(sc.scrollTop+sc.clientHeight/2)/S;
    S=Math.min(1.3,Math.max(0.35,Math.round(s*100)/100));
    cv.style.transform='scale('+S+')';sizer.style.width=W*S+'px';sizer.style.height=H*S+'px';
    document.getElementById('zval').textContent=Math.round(S*100)+'%';
    if(!keep){sc.scrollLeft=cx*S-sc.clientWidth/2;sc.scrollTop=cy*S-sc.clientHeight/2;}
    labels();
  }
  // Nazwy pokoleń zawsze przy lewej krawędzi widoku
  function labels(){var x=sc.scrollLeft/S+12;bands.forEach(function(b){b.firstElementChild.style.left=x+'px';});}
  sc.addEventListener('scroll',labels,{passive:true});
  document.getElementById('zin').addEventListener('click',function(){zoom(S+0.1);});
  document.getElementById('zout').addEventListener('click',function(){zoom(S-0.1);});
  function home(){var r=document.getElementById('v-zofia-i-bronislaw');if(!r)return;
    sc.scrollLeft=r.offsetLeft*S-(sc.clientWidth-r.offsetWidth*S)/2;sc.scrollTop=(r.offsetTop+r.offsetHeight)*S-sc.clientHeight+40;}

  // Zakładki: drzewo / lista
  function show(list){tw.setAttribute('aria-selected',!list);tl.setAttribute('aria-selected',list);pw.hidden=list;pl.hidden=!list;hint.hidden=list;
    if(!list&&!laid){layout();home();}
    try{localStorage.setItem('drzewo-widok',list?'l':'w');}catch(e){}}
  tw.addEventListener('click',function(){show(false);});tl.addEventListener('click',function(){show(true);});
  try{if(localStorage.getItem('drzewo-widok')==='l')show(true);}catch(e){}
  layout();if(laid)home();
  if(document.fonts&&document.fonts.ready)document.fonts.ready.then(function(){if(laid){layout();home();}});

  // „Jak czytać?” jako dymek: zamyka się kliknięciem obok albo Esc
  var help=document.getElementById('thint');
  document.addEventListener('click',function(e){if(help.open&&!help.contains(e.target))help.open=false;});
  document.addEventListener('keydown',function(e){if(e.key==='Escape')help.open=false;});

  // Dzieci: rozwijanie zmienia wysokość kafli, więc układamy drzewo od nowa
  var relay=null;
  cv.addEventListener('toggle',function(){if(relay)return;relay=requestAnimationFrame(function(){relay=null;layout();});},true);
  var kt=document.getElementById('kidtog');
  kt.addEventListener('click',function(){var on=kt.getAttribute('aria-pressed')!=='true';kt.setAttribute('aria-pressed',on);
    kt.textContent=on?'Zwiń dzieci':'Rozwiń dzieci';
    document.querySelectorAll('details.tkids,details.kd').forEach(function(d){d.open=on;});});

  // Przesuwanie drzewa myszą (na telefonie działa zwykłe przewijanie palcem)
  var down=null,moved=false;
  sc.addEventListener('pointerdown',function(e){if(e.pointerType!=='mouse'||e.button!==0)return;down={x:e.clientX,y:e.clientY,l:sc.scrollLeft,t:sc.scrollTop};moved=false;});
  window.addEventListener('pointermove',function(e){if(!down)return;var dx=e.clientX-down.x,dy=e.clientY-down.y;
    if(!moved&&Math.abs(dx)+Math.abs(dy)>5){moved=true;sc.classList.add('drag');}
    if(moved){sc.scrollLeft=down.l-dx;sc.scrollTop=down.t-dy;e.preventDefault();}});
  window.addEventListener('pointerup',function(){down=null;setTimeout(function(){sc.classList.remove('drag');},0);});
  sc.addEventListener('click',function(e){if(moved){e.preventDefault();e.stopPropagation();moved=false;}},true);
  sc.addEventListener('dragstart',function(e){e.preventDefault();});

  // Wyszukiwanie osoby (bez względu na polskie znaki), także wśród dzieci
  function norm(s){return (s||'').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/ł/g,'l');}
  var inp=document.getElementById('tfind'),cnt=document.getElementById('tcount');
  inp.addEventListener('input',function(){
    var q=norm(inp.value.trim()),first=null,n=0,list=!pl.hidden;
    document.querySelectorAll('.hit').forEach(function(x){x.classList.remove('hit');});
    if(q.length<2){cnt.textContent='';return;}
    document.querySelectorAll(list?'.litem':'.vblock').forEach(function(x){
      if(norm(x.dataset.q).indexOf(q)<0)return;
      x.classList.add('hit');n++;
      if(!list&&norm(x.dataset.c).indexOf(q)<0)x.querySelectorAll('details').forEach(function(d){d.open=true;});
      if(list){for(var d=x.parentElement;d;d=d.parentElement)if(d.tagName==='DETAILS')d.open=true;}
      if(!first)first=x;});
    cnt.textContent=n?('Znaleziono: '+n):'Brak wyników';
    if(first){if(list)first.scrollIntoView({block:'center',behavior:'smooth'});
      else{sc.scrollTo({left:first.offsetLeft*S-(sc.clientWidth-first.offsetWidth*S)/2,top:first.offsetTop*S-60,behavior:'smooth'});
        pw.scrollIntoView({block:'start',behavior:'smooth'});}}
  });
})();
