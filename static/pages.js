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
