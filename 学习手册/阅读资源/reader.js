(() => {
  const root = document.documentElement;
  const handbook = new URL('../', document.currentScript.src);
  const key = 'pcb-way-reading-theme';
  const guide = document.currentScript.hasAttribute('data-guide');
  let theme = 'light';
  try {
    if (localStorage.getItem(key) === 'dark') theme = 'dark';
  } catch {}
  root.dataset.theme = theme;

  document.addEventListener('DOMContentLoaded', () => {
    const host = document.querySelector('main') || document.body;
    const bar = document.createElement('div');
    bar.className = 'reader-bar';
    const label = document.createElement('label');
    label.append('阅读主题');
    const choice = document.createElement('select');
    choice.id = 'reading-theme';
    choice.add(new Option('深色', 'dark'));
    choice.add(new Option('浅色', 'light'));
    choice.value = theme;
    choice.addEventListener('change', () => {
      root.dataset.theme = choice.value;
      try { localStorage.setItem(key, choice.value); } catch {}
    });
    label.append(choice);
    if (guide) {
      const links = host.querySelector(':scope > nav:first-child');
      if (links) bar.append(links);
      else bar.classList.add('theme-only');
      bar.append(label);
      host.prepend(bar);
      return;
    }
    const route = document.createElement('a');
    route.href = document.querySelector('script[data-route-home]').dataset.routeHome;
    const routePage = decodeURIComponent(new URL(route.href).pathname.split('/').pop());
    route.textContent = routePage.replace(/\.html$/, '');
    const navigation = document.createElement('nav');
    navigation.setAttribute('aria-label', '站点导航');
    const library = document.createElement('a');
    library.href = new URL('工程与资料库.html', handbook).href;
    library.textContent = '工程与资料库';
    const home = document.createElement('a');
    home.href = new URL('../index.html', handbook).href;
    home.textContent = '手册首页';
    navigation.append(home, route, library);
    bar.append(navigation, label);
    host.prepend(bar);
  });
})();

function revealReadingSection() {
  let target;
  try { target = document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch { return; }
  if (!target) return;
  let expanded = false;
  for (let node = target; node; node = node.parentElement) {
    if (node.matches('details:not([open])')) {
      node.open = true;
      expanded = true;
    }
  }
  if (expanded) target.scrollIntoView();
}
window.addEventListener('hashchange', revealReadingSection);
document.addEventListener('DOMContentLoaded', revealReadingSection);
// Page outline and reading position for long chapters.
document.addEventListener('DOMContentLoaded', () => {
 const main = document.querySelector('main') || document.body;
 if (main.querySelector('.open-outline')) return;
 const sections = [...main.querySelectorAll('h2')].filter(h=>h.textContent.trim() && !h.closest('template,dialog,[hidden]'));
 if (sections.length < 2) return;
 const rail = document.createElement('div');
 rail.className = 'read-position';
 rail.setAttribute('aria-hidden','true');
 const button = document.createElement('button');
 button.className = 'open-outline';
 button.type = 'button';
 button.textContent = '本页目录';
 const caption=document.createElement('span');
 caption.className='outline-current';
 caption.setAttribute('aria-hidden','true');
 button.prepend(caption);
 button.setAttribute('aria-haspopup','dialog');
 const dialog = document.createElement('dialog');
 dialog.className='reader-outline';
 dialog.setAttribute('aria-label','本页目录');
 const panel=document.createElement('div');
 const heading=document.createElement('strong');
 heading.textContent='本页目录';
 const close=document.createElement('button');
 close.type='button';close.textContent='关闭';
 close.onclick=()=>dialog.close();
 panel.append(heading,close);
 const nav=document.createElement('nav');
 nav.setAttribute('aria-label','各节标题');
 const entries=[main,...sections].map((el,i)=>{
   if(!el.id && i)el.id='reading-section-'+i;
   const a=document.createElement('a');
   a.textContent=i ? el.textContent.trim().replace(/\s+/g,' ').replace(/^(0\d)(?=[一-鿿])/,'$1　') : '回到页首';
   a.href=i ? '#'+encodeURIComponent(el.id) : '#';
   a.onclick=event=>{
     event.preventDefault();dialog.close();
     if(!i){location.hash='';window.scrollTo(0,0);return}
     for(let n=el.parentElement;n;n=n.parentElement)if(n.tagName==='DETAILS')n.open=true;
     if(location.hash!==a.hash)location.hash=a.hash;
     el.tabIndex=-1;el.focus({preventScroll:true});el.scrollIntoView({block:'start'});
   };
   nav.append(a);return a;
 });
 dialog.append(panel,nav);
 document.body.append(rail,button,dialog);
 button.onclick=()=>{
   let ix=0;
   sections.forEach((s,i)=>{if(s.getClientRects().length && s.getBoundingClientRect().top<innerHeight*.4)ix=i+1});
   entries.forEach((a,i)=>{if(i===ix)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current')});
   dialog.showModal();
   entries[ix].scrollIntoView({block:'nearest'});
 };
 dialog.onclick=e=>{if(e.target===dialog)dialog.close()};
 let waiting=false;
 const update=()=>{
   if(waiting)return;
   waiting=true;
   requestAnimationFrame(()=>{
     const max=document.documentElement.scrollHeight-innerHeight;
     rail.style.transform='scaleX('+(max>0?Math.min(1,Math.max(0,scrollY/max)):0)+')';
     button.hidden=max<400 || scrollY<275 || max-scrollY<64;
     if (!button.hidden && innerWidth<=1120) {
       let current=-1;
       sections.forEach((h,i)=>{if(h.getClientRects().length && h.getBoundingClientRect().top<innerHeight*.35)current=i});
       const title=current>=0 ? entries[current+1].textContent : main.querySelector('h1')?.textContent || '';
       if (caption.textContent!==title) caption.textContent=title;
     }
     waiting=false;
   });
 };
 window.addEventListener('scroll',update,{passive:true});
 window.addEventListener('resize',update);
 document.addEventListener('toggle',update,true);
 update();
 if(location.hash.startsWith('#reading-section-'))revealReadingSection();
});
