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
      return `<a href="${q.href}" title="Opens ${q.label}; you will be asked to log in again">${label}</a>`;
    }).join('');
    const activeItem=cfg.items.find(q=>q.id===cfg.active)||{};
    bar.innerHTML=`<span class="qLabel">Quarter</span><span class="qGroup">${items}</span><span class="qNote">${activeItem.note||''}</span>`;
    main.insertBefore(bar,main.firstChild);
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',mount);else mount();
})();
