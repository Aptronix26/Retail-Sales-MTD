/* Sales Plan tab: shows sales-plan/ inside the dashboard and passes it the stores the logged-in person may see.
   Enterprise roles see the whole account and the Plan summary; ARMs, store managers and staff see their own stores only.
   Like the rest of this site, this is a display control, not real access protection. */
(function(){
  const VERSION='20261231-1',ENTERPRISE=['RM','Admin / HO','HO','CEO','Business Head'];
  const q=id=>document.getElementById(id),user=()=>typeof CURRENT_USER!=='undefined'?CURRENT_USER:null;
  let shownFor=null;
  // The plan has its own filters, so the dashboard's filter blocks are hidden while this tab is open.
  const css=document.createElement('style');
  css.textContent='body.salesPlanOpen :is(#channelTabs,.topbar,.governance-shell,#reportDownloadBar,.gridExplorerBar){display:none!important}#salesplan{padding:0;background:none;border:0;box-shadow:none}';
  document.head.appendChild(css);
  const key=u=>u?[u.role,u.user,u.employeeId].join('|'):null;
  function scope(){
    const u=user();if(!u)return null;
    if(ENTERPRISE.includes(u.role))return{all:true};
    const map=window.STORE_MAP_ALL||window.STORE_MAP||[];
    const mine=u.role==='ARM'?map.filter(r=>r.arm===u.user):map.filter(r=>r.store===u.user);
    return{all:false,stores:mine.map(r=>r.store==='Aptronix E-commerce'?'Ecom-TL':r.store)};
  }
  function load(){
    const u=user(),box=q('salesPlanFrame');if(!box||!u||shownFor===key(u))return;
    shownFor=key(u);box.innerHTML='';
    const f=document.createElement('iframe');f.title='Sales Plan: target vs achievement';f.src='./sales-plan/?v='+VERSION;
    f.style.cssText='display:block;width:100%;border:0;border-radius:14px;height:1200px';box.appendChild(f);
  }
  function clear(){shownFor=null;const b=q('salesPlanFrame');if(b)b.innerHTML='';}
  window.addEventListener('message',e=>{
    const f=document.querySelector('#salesPlanFrame iframe');if(!f||e.source!==f.contentWindow||!e.data)return;
    if(e.data.salesPlan==='ready'){const s=scope();if(s)f.contentWindow.postMessage({salesPlanScope:s},'*');}
    if(e.data.salesPlan==='height'&&e.data.height>0)f.style.height=Math.ceil(e.data.height)+'px';
  });
  function sync(){document.body.classList.toggle('salesPlanOpen',!!q('salesplan')?.classList.contains('active'));}
  const page=q('salesplan');if(page)new MutationObserver(sync).observe(page,{attributes:true,attributeFilter:['class']});sync();
  setInterval(()=>{
    if(!user()){if(shownFor)clear();return;}
    if(q('salesplan')?.classList.contains('active'))load();
  },400);
})();
