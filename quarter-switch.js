/* Quarter switch: each quarter is its own page (Q1'27 is frozen in q1/). Config comes from window.QUARTER_NAV,
   set inline in each page: {active:'Q2', items:[{id:'Q2',label:"Q2'27",href:'./',note:''},{id:'Q1',label:"Q1'27",href:'./q1/',final:true}]} */
(function(){
  const cfg=window.QUARTER_NAV;if(!cfg||!Array.isArray(cfg.items))return;
  function mount(){
    if(document.getElementById('quarterSwitch'))return;
    const main=document.querySelector('main.main');if(!main)return;
    const style=document.createElement('style');
    style.textContent=`#quarterSwitch{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:0 0 10px;padding:8px 12px;background:#fff;border:1px solid #e5e7eb;border-radius:12px}
#quarterSwitch .qLabel{font-size:12px;font-weight:700;color:#6b7280;text-transform:uppercase;letter-spacing:.04em}
#quarterSwitch .qGroup{display:inline-flex;background:#f3f4f6;border-radius:9px;padding:3px}
#quarterSwitch a,#quarterSwitch span.qItem{padding:7px 14px;border-radius:7px;font:600 13px/1 inherit;color:#374151;text-decoration:none}
#quarterSwitch a:hover{background:#e5e7eb}
#quarterSwitch span.qItem.active{background:#111827;color:#fff}
#quarterSwitch .pending{color:#9ca3af;cursor:default}
#quarterSwitch .qNote{font-size:12px;color:#6b7280}`;
    document.head.appendChild(style);
    const bar=document.createElement('div');bar.id='quarterSwitch';bar.setAttribute('role','navigation');bar.setAttribute('aria-label','Quarter');
    const items=cfg.items.map(q=>{
      const label=q.label+(q.final?' · final':'');
      if(q.id===cfg.active)return `<span class="qItem active" aria-current="page">${label}</span>`;
      if(!q.href)return `<span class="qItem pending" title="${q.note||''}">${label}</span>`;
      return `<a href="${q.href}" title="Opens ${q.label}">${label}</a>`;
    }).join('');
    const activeItem=cfg.items.find(q=>q.id===cfg.active)||{};
    bar.innerHTML=`<span class="qLabel">Quarter</span><span class="qGroup">${items}</span><span class="qNote">${activeItem.note||''}</span>`;
    main.insertBefore(bar,main.firstChild);
  }
  // Stay logged in across the quarter switch. The login typed on this page is kept in memory only; when a quarter link
  // is clicked it is handed to the next page through this tab's sessionStorage, used once by the normal login check
  // (so a login only carries if it is valid on that page too) and deleted immediately. It never persists beyond the switch.
  const KEY='aptx_quarter_handoff';let creds=null;
  const field=id=>document.getElementById(id);
  const loggedIn=()=>typeof CURRENT_USER!=='undefined'&&!!CURRENT_USER;
  function wrapLogin(){
    const orig=window.retailLogin2454;if(typeof orig!=='function'||orig.__quarterWrapped)return;
    const wrapped=function(...args){
      const id=String(field('employeeLoginId')?.value||'').trim(),pw=String(field('employeeLoginPassword')?.value||'').trim();
      const out=orig.apply(this,args);if(loggedIn()){creds={id,pw};const f=field('employeeLoginPassword');if(f)f.value='';}return out;
    };
    wrapped.__quarterWrapped=true;window.retailLogin2454=wrapped;window.employeeLoginApp=wrapped;window.loginApp=wrapped;
    const out=window.logoutApp;if(typeof out==='function'&&!out.__quarterWrapped){const w=function(...a){creds=null;try{sessionStorage.removeItem(KEY)}catch(e){}return out.apply(this,a)};w.__quarterWrapped=true;window.logoutApp=w;}
  }
  function currentPage(){return document.querySelector('.navitem.active[data-page]')?.dataset.page||'dashboard';}
  document.addEventListener('click',e=>{
    const a=e.target.closest('#quarterSwitch a[href]');if(!a||!creds||!loggedIn())return;
    try{sessionStorage.setItem(KEY,JSON.stringify({...creds,page:currentPage(),at:Date.now()}));}catch(err){}
  },true);
  function resume(){
    let h=null;try{h=JSON.parse(sessionStorage.getItem(KEY)||'null');sessionStorage.removeItem(KEY);}catch(e){}
    if(!h||!h.id||!h.pw||Date.now()-h.at>120000||loggedIn())return;
    const idF=field('employeeLoginId'),pwF=field('employeeLoginPassword');if(!idF||!pwF||typeof window.retailLogin2454!=='function')return;
    idF.value=h.id;pwF.value=h.pw;
    try{window.retailLogin2454();}catch(e){}
    pwF.value='';
    if(loggedIn()&&h.page&&typeof window.navigateToPage==='function'){try{window.navigateToPage(h.page);}catch(e){}}
  }
  function init(){mount();wrapLogin();setTimeout(resume,0);}
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
