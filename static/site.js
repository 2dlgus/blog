(function(){
  var root=document.documentElement;
  var tb=document.getElementById('theme');
  if(tb)tb.addEventListener('click',function(){
    var dark=root.dataset.theme==='dark'||(!root.dataset.theme&&matchMedia('(prefers-color-scheme: dark)').matches);
    var next=dark?'light':'dark';root.dataset.theme=next;
    try{localStorage.setItem('theme',next)}catch(e){}
    var f=document.querySelector('iframe.giscus-frame');
    if(f)f.contentWindow.postMessage({giscus:{setConfig:{theme:next}}},'https://giscus.app');
  });
  var mb=document.getElementById('menu'),dr=document.getElementById('drawer');
  if(mb&&dr)mb.addEventListener('click',function(){var on=dr.classList.toggle('open');mb.setAttribute('aria-expanded',on)});
  var segOn=document.querySelector('.seg a.on');
  if(segOn&&segOn.parentNode.scrollWidth>segOn.parentNode.clientWidth)segOn.parentNode.scrollLeft=segOn.getBoundingClientRect().left-segOn.parentNode.getBoundingClientRect().left-16;
  // keep the current item of a long side list in view
  [].forEach.call(document.querySelectorAll('.lnb .rsl .on, .lnb .nv a.on'),function(el){
    var box=el.closest('.rsl')||el.closest('.lnb');if(!box)return;
    var r=el.getBoundingClientRect(),b=box.getBoundingClientRect();
    if(r.bottom>b.bottom||r.top<b.top)box.scrollTop+=r.top-b.top-(b.height-r.height)/2;
  });
  // list paging
  [].forEach.call(document.querySelectorAll('tbody[data-page]'),function(tb){
    var per=+tb.dataset.page,items=[].slice.call(tb.children),pages=Math.ceil(items.length/per),pnl=tb.closest('.pnl'),pager=pnl&&pnl.querySelector('.pager');
    if(pages<2||!pager)return;
    function show(n,move){
      items.forEach(function(tr,i){tr.hidden=Math.floor(i/per)!==n-1});
      pager.innerHTML='';
      var add=function(t,k,on,lab){var b=document.createElement('button');b.type='button';b.textContent=t;if(lab)b.setAttribute('aria-label',lab);
        if(on){b.className='on';b.setAttribute('aria-current','page')}
        if(k<1||k>pages)b.disabled=true;else if(!on)b.onclick=function(){show(k,true);history.replaceState(null,'','#p'+k)};
        pager.appendChild(b)};
      var s=Math.max(1,Math.min(n-2,pages-4)),e=Math.min(pages,s+4);
      add('이전',n-1,false,'이전 쪽');for(var i=s;i<=e;i++)add(i,i,i===n);add('다음',n+1,false,'다음 쪽');
      if(move){var y=pnl.getBoundingClientRect().top+scrollY-96;scrollTo(0,Math.max(0,y))}
    }
    var m=location.hash.match(/^#p(\d+)$/);show(m?Math.min(+m[1],pages):1);
  });
  // option explanations in study posts
  document.addEventListener('click',function(e){var w=e.target.closest&&e.target.closest('.opt-wrap');if(!w||e.target.closest('.opt-detail'))return;var c=w.querySelector('.opt-chk');if(c&&e.target!==c)c.checked=!c.checked});
  // contents: follow the reading position
  var tl=[].slice.call(document.querySelectorAll('.rtoc a'));
  if(tl.length){
    var hs=tl.map(function(a){return document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)))}).filter(Boolean),cur=null,tick=0;
    var mark=function(){tick=0;var best=hs[0];hs.forEach(function(h){if(h.getBoundingClientRect().top<128)best=h});
      if(!best||cur===best.id)return;cur=best.id;tl.forEach(function(a){a.classList.toggle('on',a.getAttribute('href')==='#'+cur)})};
    addEventListener('scroll',function(){if(!tick)tick=requestAnimationFrame(mark)},{passive:true});mark();
  }
  // search
  var q=document.getElementById('q'),res=document.getElementById('results');
  if(q&&res){
    var data=null,esc=function(s){return String(s).replace(/[&<>"]/g,function(m){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[m]})};
    var msg=function(t){res.innerHTML='<tr class="emp"><td colspan="4">'+t+'</td></tr>'};
    fetch('/search.json').then(function(r){return r.json()}).then(function(d){data=d;var u=new URLSearchParams(location.search).get('q');if(u){q.value=u;run()}});
    function run(){
      if(!data)return;var w=q.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      if(!w.length){msg('제목, 요약, 태그에서 찾습니다');return}
      var hit=data.filter(function(p){var s=(p.t+' '+p.e+' '+p.g.join(' ')+' '+p.c).toLowerCase();return w.every(function(x){return s.indexOf(x)>-1})}).slice(0,50);
      if(!hit.length){msg('결과 없음');return}
      res.innerHTML=hit.map(function(p,i){return '<tr><td class="cn">'+(i+1)+'</td><td class="ct"><a href="/'+p.i+'/"><b>'+esc(p.t)+'</b><span class="ex">'+esc(p.e)+'</span></a></td><td class="cc">'+esc(p.c)+'</td><td class="cd">'+p.d+'</td></tr>'}).join('');
    }
    q.addEventListener('input',run);q.focus();
  }
})();
