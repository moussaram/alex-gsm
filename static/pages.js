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

(()=> {
  const root=document.querySelector('[data-google-reviews]');
  if(!root)return;
  const ratingNode=root.querySelector('[data-google-rating]');
  const countNode=root.querySelector('[data-google-count]');
  const list=root.querySelector('[data-google-review-list]');
  const allLink=root.querySelector('[data-google-all]');
  const endpoint='/api/google-reviews';
  const make=(tag,className,text)=>{
    const node=document.createElement(tag);
    if(className)node.className=className;
    if(text!==undefined)node.textContent=text;
    return node;
  };
  const renderReview=review=>{
    const card=make('article','google-review-card');
    const top=make('div','google-review-top');
    const stars=make('span','google-review-stars','★'.repeat(Math.max(0,Math.min(5,review.rating||0))));
    stars.setAttribute('aria-label',(review.rating||0)+' sur 5');
    top.append(stars,make('span','google-review-date',review.published||''));
    const body=make('p','google-review-text',review.text||'Le client a laissé une note positive sans commentaire.');
    const footer=make('div','google-review-author');
    if(review.author_url){
      const author=make('a','',review.author||'Client Google');
      author.href=review.author_url;author.target='_blank';author.rel='noopener';
      footer.append(author);
    }else footer.append(make('span','',review.author||'Client Google'));
    footer.append(make('span','google-review-source','Avis Google'));
    card.append(top,body,footer);
    return card;
  };
  const load=async()=>{
    try{
      const response=await fetch(endpoint,{headers:{'Accept':'application/json'},cache:'no-store'});
      if(!response.ok)throw new Error('Google reviews unavailable');
      const data=await response.json();
      if(!data.configured){
        ratingNode.textContent='Google';
        countNode.textContent='La synchronisation des avis sera activée après configuration de la fiche Google.';
        list.replaceChildren(make('p','google-reviews-empty','Les avis clients Google apparaîtront ici dès que la connexion sera configurée.'));
        return;
      }
      if(!data.available){
        countNode.textContent=data.message||'Avis momentanément indisponibles.';
        if(!list.children.length)list.replaceChildren(make('p','google-reviews-empty','Impossible de charger les avis pour le moment. Réessayez plus tard.'));
        return;
      }
      ratingNode.textContent=data.rating==null?'—/5':Number(data.rating).toFixed(1).replace('.',',')+'/5';
      countNode.textContent=(data.total_reviews||0)+' avis Google au total · avis positifs affichés';
      if(data.google_url)allLink.href=data.google_url;
      const reviews=Array.isArray(data.reviews)?data.reviews:[];
      list.replaceChildren();
      if(!reviews.length)list.append(make('p','google-reviews-empty','Aucun avis positif avec commentaire n’est disponible dans les avis transmis par Google pour le moment.'));
      else reviews.forEach(review=>list.append(renderReview(review)));
      if(data.updated_at){
        const stamp=new Date(data.updated_at);
        if(!Number.isNaN(stamp.getTime()))countNode.textContent+=' · actualisé à '+stamp.toLocaleTimeString('fr-FR',{hour:'2-digit',minute:'2-digit'});
      }
    }catch(error){
      countNode.textContent='Les avis Google ne sont pas disponibles actuellement.';
      if(!list.children.length)list.replaceChildren(make('p','google-reviews-empty','Veuillez réessayer dans quelques instants.'));
    }
  };
  load();
  window.setInterval(()=>{if(!document.hidden)load();},30*60*1000);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)load();});
})();
