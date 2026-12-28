/* Channel tabs: Retail + E-commerce (both), Retail only, E-commerce only.
   Works by narrowing the shared STORE_MAP in place, so every page that scopes by store
   (dashboard, commercial, product, mission, trajectory, rhythm) follows the selected channel. */
(function(){
  const MAP=window.STORE_MAP||[];
  const ALL=MAP.slice();
  window.STORE_MAP_ALL=ALL;
  const isOnline=row=>row.channel==='Online';
  const CHANNELS=[
    {id:'all',label:'Retail + E-commerce',test:()=>true},
    {id:'retail',label:'Retail',test:row=>!isOnline(row)},
    {id:'online',label:'E-commerce',test:isOnline}
  ];
  const NETWORK=['RM','Admin / HO','HO','CEO','Business Head'];
  let current='all';
  const user=()=>typeof CURRENT_USER!=='undefined'?CURRENT_USER:null;
  const q=id=>document.getElementById(id);

  function setStoreMap(id){
    const ch=CHANNELS.find(c=>c.id===id)||CHANNELS[0];
    MAP.splice(0,MAP.length,...ALL.filter(ch.test));
  }

  function fillSelect(id,allLabel,values){
    const s=q(id);if(!s||s.classList.contains('scopeLocked'))return;
    const uniq=[...new Set(values.filter(Boolean))].sort((a,b)=>String(a).localeCompare(String(b)));
    s.innerHTML=`<option>${allLabel}</option>`+uniq.map(v=>`<option>${String(v).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}</option>`).join('');
    s.value=allLabel;
  }

  function activePage(){
    return document.querySelector('.navitem.active[data-page]')?.dataset.page||'dashboard';
  }

  function refresh(){
    fillSelect('rm','All RMs',MAP.map(x=>x.rm));
    fillSelect('arm','All ARMs',MAP.map(x=>x.arm));
    fillSelect('city','All Cities',MAP.map(x=>x.city));
    fillSelect('store','All Stores',MAP.map(x=>x.store));
    const calls=[
      ()=>window.refreshV23&&window.refreshV23(),
      ()=>window.renderBusinessBriefV244&&window.renderBusinessBriefV244(),
      ()=>window.renderTrajectory&&window.renderTrajectory(),
      ()=>window.calculateOS&&window.calculateOS(),
      ()=>window.renderCommercialLevers&&window.renderCommercialLevers(),
      ()=>{const p=window.PRODUCT_INTELLIGENCE_API;if(p){p.refreshDimensions&&p.refreshDimensions('build');p.render&&p.render();}},
      ()=>{const s=q('store');if(s)s.dispatchEvent(new Event('change',{bubbles:true}));},
      ()=>window.navigateToPage&&window.navigateToPage(activePage())
    ];
    calls.forEach(fn=>{try{fn();}catch(e){console.warn('channel refresh',e);}});
    paint();
  }

  function select(id){
    if(id===current)return;
    current=id;setStoreMap(id);refresh();
  }

  function paint(){
    const bar=q('channelTabs');if(!bar)return;
    const u=user();
    bar.style.display=u&&NETWORK.includes(u.role)?'flex':'none';
    bar.querySelectorAll('button').forEach(b=>{
      const on=b.dataset.channel===current;
      b.classList.toggle('active',on);b.setAttribute('aria-pressed',on?'true':'false');
    });
    const retail=ALL.filter(r=>!isOnline(r)).length;
    const note=bar.querySelector('.channelNote');
    if(note)note.textContent=current==='online'?'E-commerce branch only (no store targets)':current==='retail'?`${retail} retail stores`:`${retail} retail stores + E-commerce`;
  }

  function mount(){
    if(q('channelTabs'))return;
    const main=document.querySelector('main.main');if(!main)return;
    const style=document.createElement('style');
    style.textContent=`#channelTabs{display:none;align-items:center;gap:10px;flex-wrap:wrap;margin:0 0 14px;padding:8px 12px;background:#fff;border:1px solid #e5e7eb;border-radius:12px;position:sticky;top:0;z-index:30}
#channelTabs .channelLabel{font-size:12px;font-weight:700;color:#6b7280;text-transform:uppercase;letter-spacing:.04em}
#channelTabs .channelGroup{display:inline-flex;background:#f3f4f6;border-radius:9px;padding:3px}
#channelTabs button{border:0;background:transparent;padding:7px 14px;border-radius:7px;font:600 13px/1 inherit;color:#374151;cursor:pointer}
#channelTabs button.active{background:#111827;color:#fff}
#channelTabs .channelNote{font-size:12px;color:#6b7280}`;
    document.head.appendChild(style);
    const bar=document.createElement('div');bar.id='channelTabs';bar.setAttribute('role','tablist');
    bar.innerHTML=`<span class="channelLabel">Channel</span><span class="channelGroup">${CHANNELS.map(c=>`<button type="button" role="tab" data-channel="${c.id}">${c.label}</button>`).join('')}</span><span class="channelNote"></span>`;
    bar.addEventListener('click',e=>{const b=e.target.closest('button[data-channel]');if(b)select(b.dataset.channel);});
    main.insertBefore(bar,main.firstChild);
    paint();
  }

  // Reset to both channels on every login/logout so role scoping always starts from the full map.
  function wrap(name){
    const fn=window[name];if(typeof fn!=='function'||fn.__channelWrapped)return;
    const w=function(...args){
      if(current!=='all'){current='all';setStoreMap('all');}
      const out=fn.apply(this,args);setTimeout(paint,0);return out;
    };
    w.__channelWrapped=true;window[name]=w;
  }

  function init(){
    mount();
    ['retailLogin2454','employeeLoginApp','loginApp','logoutApp'].forEach(wrap);
    setInterval(()=>{const bar=q('channelTabs');if(bar){const u=user();const want=u&&NETWORK.includes(u.role)?'flex':'none';if(bar.style.display!==want)paint();}},1000);
  }
  window.CHANNEL_VIEW_API={select,current:()=>current,channels:CHANNELS.map(c=>c.id)};
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
