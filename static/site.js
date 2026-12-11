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
  // keep the current menu item, tab and list row in view
  function reveal(el,box){
    if(!el||!box)return;var r=el.getBoundingClientRect(),b=box.getBoundingClientRect();
    if(r.right>b.right||r.left<b.left)box.scrollLeft+=r.left-b.left-16;
    if(r.bottom>b.bottom||r.top<b.top)box.scrollTop+=r.top-b.top-(b.height-r.height)/2;
  }
  $$('.gnb a.on,.stabs a.on').forEach(function(a){reveal(a,a.parentNode)});
  $$('.sl-row.on').forEach(function(a){reveal(a,a.parentNode)});
  // a table row opens its post
  document.addEventListener('click',function(e){
    var t=e.target;if(!t.closest||t.closest('a,button'))return;
    var tr=t.closest('.lt tbody tr'),a=tr&&$('a',tr);if(a)location.href=a.href;
  });
  // list: keyword, series and year conditions, sorting, pages
  $$('table.lt[data-sort]').forEach(function(tbl){
    var body=tbl.tBodies[0],rows=[].slice.call(body.rows),box=tbl.parentNode,emp=$('.lemp',box),pager=box.nextElementSibling;
    if(!pager||!pager.classList.contains('pager'))pager=null;
    var per=+tbl.dataset.per||0,st=tbl.dataset.sort.split(':'),key=st[0],dir=+st[1],page=1;
    var q=$('#q'),fs=$('#fs'),fy=$('#fy'),cnt=$('#cnt'),ths=$$('.ths',tbl);
    rows.forEach(function(r,i){r._i=i;r._t=r.cells[1].textContent.toLowerCase();r._k=r._t+' '+(r.dataset.k||'')});
    function val(r){return key==='n'?+r.dataset.n:key==='d'?r.dataset.d:r._t}
    function draw(move){
      var w=q?q.value.trim().toLowerCase().split(/\s+/).filter(Boolean):[],s=fs?fs.value:'',y=fy?fy.value:'';
      var list=rows.filter(function(r){return (!s||r.dataset.s===s)&&(!y||r.dataset.d.slice(0,4)===y)&&w.every(function(x){return r._k.indexOf(x)>-1})});
      if(key!==st[0]||dir!==+st[1])list.sort(function(a,b){var x=val(a),z=val(b),c=key==='t'?x.localeCompare(z,'ko'):x<z?-1:x>z?1:0;return c?c*dir:a._i-b._i});
      var pages=per?Math.max(1,Math.ceil(list.length/per)):1;page=Math.min(page,pages);
      var show=per?list.slice((page-1)*per,page*per):list,f=document.createDocumentFragment();
      show.forEach(function(r){f.appendChild(r)});body.textContent='';body.appendChild(f);
      tbl.hidden=!list.length;if(emp)emp.hidden=!!list.length;if(cnt){cnt.textContent='조회 '+list.length+'건';if(cnt.hasAttribute('data-dup'))cnt.hidden=list.length===rows.length}
      ths.forEach(function(b){var on=b.dataset.sort===key;b.classList.toggle('asc',on&&dir>0);b.classList.toggle('desc',on&&dir<0);b.parentNode.setAttribute('aria-sort',on?(dir>0?'ascending':'descending'):'none')});
      if(pager){
        pager.innerHTML='';
        if(pages>1){
          var add=function(t,k,on,lab){var b=document.createElement('button');b.type='button';b.textContent=t;if(lab)b.setAttribute('aria-label',lab);
            if(on){b.className='on';b.setAttribute('aria-current','page')}
            if(k<1||k>pages)b.disabled=true;else if(!on)b.onclick=function(){page=k;draw(true);history.replaceState(null,'',location.pathname+location.search+'#p'+k)};
            pager.appendChild(b)};
          var a=Math.max(1,Math.min(page-2,pages-4)),z=Math.min(pages,a+4);
          add('이전',page-1,false,'이전 쪽');for(var i=a;i<=z;i++)add(i,i,i===page);add('다음',page+1,false,'다음 쪽');
        }
      }
      if(move){var top=box.getBoundingClientRect().top+scrollY-168;if(scrollY>top)scrollTo(0,Math.max(0,top))}
    }
    ths.forEach(function(b){b.addEventListener('click',function(){var k=b.dataset.sort;if(k===key)dir=-dir;else{key=k;dir=k==='t'?1:-1}page=1;draw()})});
    [q,fs,fy].forEach(function(el){if(el)el.addEventListener(el===q?'input':'change',function(){page=1;draw()})});
    var u=new URLSearchParams(location.search).get('q'),m=location.hash.match(/^#p(\d+)$/);
    if(q&&u)q.value=u;if(m)page=+m[1];
    draw();
    if(q&&location.hash==='#q')q.focus();
  });
  // post: find a title in the left list
  var slq=$('#slq');
  if(slq)slq.addEventListener('input',function(){
    var w=slq.value.trim().toLowerCase(),box=$('.sl .sl-body'),n=0;
    $$('.sl-row',box).forEach(function(a){var ok=a.textContent.toLowerCase().indexOf(w)>-1;a.hidden=!ok;if(ok)n++});
    var e=$('.lemp',box);if(e)e.hidden=n>0;
  });
  // option explanations in study posts
  document.addEventListener('click',function(e){var w=e.target.closest&&e.target.closest('.opt-wrap');if(!w||e.target.closest('.opt-detail'))return;var c=w.querySelector('.opt-chk');if(c&&e.target!==c)c.checked=!c.checked});
  // contents: follow the reading position
  var tl=$$('.rtoc a');
  if(tl.length){
    var hs=tl.map(function(a){return document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)))}).filter(Boolean),cur=null,tick=0;
    var mark=function(){tick=0;var best=hs[0];hs.forEach(function(h){if(h.getBoundingClientRect().top<128)best=h});
      if(!best||cur===best.id)return;cur=best.id;tl.forEach(function(a){var on=a.getAttribute('href')==='#'+cur;a.classList.toggle('on',on);if(on)reveal(a,a.closest('ol'))})};
    addEventListener('scroll',function(){if(!tick)tick=requestAnimationFrame(mark)},{passive:true});mark();
  }
})();
