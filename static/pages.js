(()=>{const nodes=document.querySelectorAll('.reveal');if(!('IntersectionObserver'in window)){nodes.forEach(n=>n.classList.add('is-visible'));return}const io=new IntersectionObserver(entries=>entries.forEach(e=>{if(e.isIntersecting){e.target.classList.add('is-visible');io.unobserve(e.target)}}),{threshold:.12});nodes.forEach(n=>io.observe(n))})();
(()=> {
  const viewport=document.querySelector('[data-latest-gallery]');
  const track=document.querySelector('[data-latest-track]');
  if(!viewport||!track)return;
  const cards=[...track.querySelectorAll('.latest-card')];
  const progress=document.querySelector('[data-gallery-progress]');
  const previous=document.querySelector('[data-gallery-prev]');
  const next=document.querySelector('[data-gallery-next]');
  if(!cards.length)return;
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let timer=null,paused=false;
  const step=()=>cards[0].getBoundingClientRect().width+parseFloat(getComputedStyle(track).gap||'0');
  const max=()=>Math.max(0,viewport.scrollWidth-viewport.clientWidth);
  const update=()=>{
    const end=max(),ratio=end?viewport.scrollLeft/end:1;
    if(progress)progress.style.width=(ratio*100)+'%';
  };
  const move=direction=>{
    const end=max(),target=viewport.scrollLeft+direction*step();
    if(direction>0&&target>=end-4)viewport.scrollTo({left:0,behavior:reduced?'auto':'smooth'});
    else if(direction<0&&viewport.scrollLeft<=4)viewport.scrollTo({left:end,behavior:reduced?'auto':'smooth'});
    else viewport.scrollBy({left:direction*step(),behavior:reduced?'auto':'smooth'});
  };
  const stop=()=>{if(timer){clearInterval(timer);timer=null;}};
  const start=()=>{stop();if(reduced||paused||cards.length<2||document.hidden)return;timer=setInterval(()=>move(1),3200);};
  previous?.addEventListener('click',()=>{move(-1);start();});
  next?.addEventListener('click',()=>{move(1);start();});
  viewport.addEventListener('scroll',update,{passive:true});
  viewport.addEventListener('mouseenter',()=>{paused=true;stop();});
  viewport.addEventListener('mouseleave',()=>{paused=false;start();});
  viewport.addEventListener('focusin',()=>{paused=true;stop();});
  viewport.addEventListener('focusout',()=>{paused=false;start();});
  viewport.addEventListener('touchstart',stop,{passive:true});
  viewport.addEventListener('touchend',()=>{setTimeout(start,1800);},{passive:true});
  document.addEventListener('visibilitychange',start);
  window.addEventListener('resize',update);
  update();start();
})();

(()=>{
  const REQUIRED_CLICKS=7, WINDOW_MS=15000;
  let clicks=0, resetTimer=null;
  let notice=null;
  const getNotice=()=>{
    if(notice)return notice;
    notice=document.createElement('div');
    notice.setAttribute('role','status');
    notice.setAttribute('aria-live','polite');
    Object.assign(notice.style,{position:'fixed',left:'50%',bottom:'22px',transform:'translateX(-50%)',zIndex:'9999',padding:'12px 18px',borderRadius:'12px',background:'#10233f',color:'#fff',font:'600 14px system-ui',boxShadow:'0 8px 28px rgba(0,0,0,.2)',maxWidth:'calc(100% - 32px)',textAlign:'center'});
    document.body.appendChild(notice);
    return notice;
  };
  document.addEventListener('click',event=>{
    const link=event.target.closest('a[href="/admin"]');
    if(!link)return;
    event.preventDefault();
    clicks++;
    clearTimeout(resetTimer);
    if(clicks>=REQUIRED_CLICKS){
      getNotice().textContent='Accès administrateur autorisé. Ouverture…';
      window.location.assign('/admin');
      return;
    }
    getNotice().textContent='Accès privé : '+clicks+'/'+REQUIRED_CLICKS+' clics. Continuez.';
    resetTimer=setTimeout(()=>{clicks=0;if(notice)notice.textContent='Séquence réinitialisée. Recommencez les 7 clics.';},WINDOW_MS);
  });
})();
