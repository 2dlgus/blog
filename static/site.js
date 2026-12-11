(function(){
  var root=document.documentElement;
  function $(s,c){return (c||document).querySelector(s)}
  function $$(s,c){return [].slice.call((c||document).querySelectorAll(s))}
  var tb=$('#theme');
  if(tb)tb.addEventListener('click',function(){
    var dark=root.dataset.theme==='dark'||(!root.dataset.theme&&matchMedia('(prefers-color-scheme: dark)').matches);
    var next=dark?'light':'dark';root.dataset.theme=next;
    try{localStorage.setItem('theme',next)}catch(e){}
    var f=$('iframe.giscus-frame');
    if(f)f.contentWindow.postMessage({giscus:{setConfig:{theme:next}}},'https://giscus.app');
  });
  // the top bar gets its line once the page has moved
  var bar=$('.topbar'),tick=0;
  function onScroll(){tick=0;if(bar)bar.classList.toggle('scrolled',scrollY>8);mark()}
  // list: find by title and tags
  var q=$('#q');
  if(q){
    var rows=$$('.pl li'),emp=$('.lemp');
    rows.forEach(function(li){li._k=li.textContent.toLowerCase()+' '+(li.dataset.k||'')});
    var run=function(){
      var w=q.value.trim().toLowerCase().split(/\s+/).filter(Boolean),n=0;
      rows.forEach(function(li){var ok=w.every(function(x){return li._k.indexOf(x)>-1});li.hidden=!ok;if(ok)n++});
      $$('.mg').forEach(function(s){s.hidden=!$('li:not([hidden])',s)});
      if(emp)emp.hidden=n>0;
    };
    q.addEventListener('input',run);
    var u=new URLSearchParams(location.search).get('q');
    if(u){q.value=u;run()}
    if(location.hash==='#q')q.focus();
  }
  // series list inside a post: show the current one
  var on=$('.serbox li.on');
  if(on)$('.serbox').addEventListener('toggle',function(){var b=on.parentNode;b.scrollTop=on.offsetTop-b.offsetTop-b.clientHeight/2+on.clientHeight/2});
  // option explanations in study posts
  document.addEventListener('click',function(e){var w=e.target.closest&&e.target.closest('.opt-wrap');if(!w||e.target.closest('.opt-detail'))return;var c=w.querySelector('.opt-chk');if(c&&e.target!==c)c.checked=!c.checked});
  // contents: follow the reading position
  var tl=$$('.rtoc a'),hs=tl.map(function(a){return document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)))}).filter(Boolean),cur=null;
  function mark(){
    if(!hs.length)return;var best=hs[0];hs.forEach(function(h){if(h.getBoundingClientRect().top<128)best=h});
    if(cur===best.id)return;cur=best.id;tl.forEach(function(a){a.classList.toggle('on',a.getAttribute('href')==='#'+cur)});
  }
  addEventListener('scroll',function(){if(!tick)tick=requestAnimationFrame(onScroll)},{passive:true});onScroll();
})();
