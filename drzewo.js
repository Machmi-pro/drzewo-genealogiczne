(function(){
  // Zakładki: wykres / lista
  var tw=document.getElementById('tab-w'),tl=document.getElementById('tab-l'),pw=document.getElementById('widok-w'),pl=document.getElementById('widok-l'),hint=document.getElementById('thint');
  function show(list){tw.setAttribute('aria-selected',!list);tl.setAttribute('aria-selected',list);pw.hidden=list;pl.hidden=!list;hint.hidden=list;
    try{localStorage.setItem('drzewo-widok',list?'l':'w');}catch(e){}}
  tw.addEventListener('click',function(){show(false);});tl.addEventListener('click',function(){show(true);});
  try{if(localStorage.getItem('drzewo-widok')==='l')show(true);}catch(e){}

  // Dzieci: pokaż / ukryj wszystkie listy naraz
  var kt=document.getElementById('kidtog');
  kt.addEventListener('click',function(){var on=kt.getAttribute('aria-pressed')!=='true';kt.setAttribute('aria-pressed',on);
    kt.textContent=on?'Dzieci: widoczne':'Dzieci: ukryte';document.querySelectorAll('details.tkids').forEach(function(d){d.open=on;});});

  // Zwijanie gałęzi na wykresie
  document.querySelectorAll('.ped .tog').forEach(function(b){
    b.addEventListener('click',function(){var li=b.closest('li.b'),shut=li.classList.toggle('shut');
      b.textContent=shut?'+':'−';b.setAttribute('aria-expanded',!shut);b.setAttribute('aria-label',b.getAttribute('aria-label').replace(shut?'Zwiń':'Rozwiń',shut?'Rozwiń':'Zwiń'));});
  });

  // Przesuwanie wykresu myszą (na telefonie działa zwykłe przewijanie palcem)
  var sc=document.getElementById('tscroll'),down=null,moved=false;
  sc.addEventListener('pointerdown',function(e){if(e.pointerType!=='mouse'||e.button!==0||e.target.closest('button,input'))return;down={x:e.clientX,y:e.clientY,l:sc.scrollLeft,t:sc.scrollTop};moved=false;});
  window.addEventListener('pointermove',function(e){if(!down)return;var dx=e.clientX-down.x,dy=e.clientY-down.y;
    if(!moved&&Math.abs(dx)+Math.abs(dy)>5){moved=true;sc.classList.add('drag');}
    if(moved){sc.scrollLeft=down.l-dx;sc.scrollTop=down.t-dy;e.preventDefault();}});
  window.addEventListener('pointerup',function(){down=null;setTimeout(function(){sc.classList.remove('drag');},0);});
  sc.addEventListener('click',function(e){if(moved){e.preventDefault();e.stopPropagation();moved=false;}},true);
  sc.addEventListener('dragstart',function(e){e.preventDefault();});

  // Na starcie pokaż parę z pokolenia 1 (środek wykresu w pionie)
  var r=document.querySelector('.ped .root>.tnode');
  function center(){if(r&&!pw.hidden)sc.scrollTop=Math.max(0,r.offsetTop-(sc.clientHeight-r.offsetHeight)/2);}
  center();window.addEventListener('load',center);

  // Wyszukiwanie osoby (bez względu na polskie znaki)
  function norm(s){return (s||'').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/ł/g,'l');}
  var inp=document.getElementById('tfind'),cnt=document.getElementById('tcount');
  inp.addEventListener('input',function(){
    var q=norm(inp.value.trim()),first=null,n=0,list=!pl.hidden;
    document.querySelectorAll('.hit').forEach(function(x){x.classList.remove('hit');});
    if(q.length<2){cnt.textContent='';return;}
    document.querySelectorAll(list?'.litem':'.tnode').forEach(function(x){
      if(norm(x.dataset.q).indexOf(q)<0)return;
      x.classList.add('hit');n++;
      if(list){for(var d=x.parentElement;d;d=d.parentElement)if(d.tagName==='DETAILS')d.open=true;}
      else{for(var li=x.closest('li.b');li;li=li.parentElement.closest('li.b'))li.classList.remove('shut');
        document.querySelectorAll('.ped li:not(.shut)>.tnode .tog').forEach(function(b){b.textContent='−';b.setAttribute('aria-expanded','true');});}
      if(!first)first=x;});
    cnt.textContent=n?('Znaleziono: '+n):'Brak wyników';
    if(first)first.scrollIntoView({block:'center',inline:'center',behavior:'smooth'});
  });
})();
