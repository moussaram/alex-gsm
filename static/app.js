'use strict';
let category='Tous',cart={};
try{const saved=JSON.parse(localStorage.getItem('alexgsm-cart')||'{}');if(saved&&typeof saved==='object'&&!Array.isArray(saved))cart=Object.fromEntries(Object.entries(saved).filter(([k,v])=>/^\\d+$/.test(k)&&Number.isInteger(v)&&v>0&&v<=20))}catch{cart={}}
const money=n=>new Intl.NumberFormat('fr-FR').format(Number(n)||0)+' FCFA';
function products(){return [...document.querySelectorAll('.product')].map(el=>({id:+el.dataset.id,name:el.dataset.name,category:el.dataset.category,price:+el.dataset.price,image:el.dataset.image,stock:+el.dataset.stock}))}
function setCategory(c,btn){category=c;document.querySelectorAll('.filter').forEach(x=>x.classList.remove('active'));btn.classList.add('active');renderProducts()}
function renderProducts(){let q=(document.getElementById('search')?.value||'').toLowerCase(),shown=0;document.querySelectorAll('.product').forEach(el=>{let ok=(category==='Tous'||el.dataset.category===category)&&el.dataset.name.toLowerCase().includes(q);el.hidden=!ok;if(ok)shown++});const empty=document.getElementById('empty');if(empty)empty.hidden=shown>0}
function save(){try{localStorage.setItem('alexgsm-cart',JSON.stringify(cart))}catch{}const count=document.getElementById('cart-count');if(count)count.textContent=Object.values(cart).reduce((a,b)=>a+b,0);renderCart()}
function addToCart(id){let p=products().find(x=>x.id===id);if(!p)return;if((cart[id]||0)>=p.stock){toast('Stock insuffisant');return}cart[id]=(cart[id]||0)+1;save();toast('Produit ajouté au panier')}
function changeQty(id,d){let p=products().find(x=>x.id===id),next=(cart[id]||0)+d;if(next<=0)delete cart[id];else if(!p||next>p.stock){toast('Stock insuffisant');return}else cart[id]=next;save()}
function renderCart(){let el=document.getElementById('cart-items');if(!el)return;let ps=products(),total=0;el.replaceChildren();Object.entries(cart).forEach(([id,qty])=>{let p=ps.find(x=>x.id===+id);if(!p)return;total+=p.price*qty;let row=document.createElement('div');row.className='cart-row';let img=document.createElement('img');img.src=p.image;img.alt='';let info=document.createElement('div'),name=document.createElement('b'),price=document.createElement('small'),qtyBox=document.createElement('div');name.textContent=p.name;price.textContent=money(p.price);qtyBox.className='qty';const minus=document.createElement('button'),amount=document.createElement('span'),plus=document.createElement('button');minus.type=plus.type='button';minus.textContent='−';plus.textContent='＋';amount.textContent=qty;minus.onclick=()=>changeQty(+id,-1);plus.onclick=()=>changeQty(+id,1);qtyBox.append(minus,amount,plus);info.append(name,price,qtyBox);let subtotal=document.createElement('strong');subtotal.textContent=money(p.price*qty);row.append(img,info,subtotal);el.append(row)});if(!el.children.length){let p=document.createElement('p');p.className='muted';p.textContent='Votre panier est vide.';el.append(p)}const totalEl=document.getElementById('cart-total');if(totalEl)totalEl.textContent=money(total)}
function toggleCart(){document.getElementById('cart')?.classList.toggle('open');renderCart()}
function toast(t){let e=document.getElementById('toast');if(e){e.textContent=t;e.classList.add('show');setTimeout(()=>e.classList.remove('show'),2600)}}
async function refreshDeliveryQuote(){
 const method=document.getElementById('delivery-method')?.value;
 const box=document.getElementById('delivery-fee-info');
 const accept=document.getElementById('accept-delivery-fee');
 if(!box)return;
 if(method==='pickup'){
  box.textContent='Retrait en boutique : aucun frais de livraison.';
  box.dataset.configured='true';
  if(accept){accept.checked=false;accept.required=false;accept.closest('label').hidden=true}
  return;
 }
 if(accept){accept.required=true;accept.closest('label').hidden=false}
 const city=document.getElementById('customer-city')?.value.trim()||'';
 const district=document.getElementById('customer-district')?.value.trim()||'';
 if(!city||!district){box.textContent='Les frais de livraison sont à la charge du client. Ils dépendent de la distance et du quartier ; renseignez votre ville et votre quartier pour afficher le tarif.';box.dataset.configured='false';return}
 box.textContent='Calcul des frais de livraison…';box.dataset.configured='false';
 try{
  const url='/api/delivery/quote?'+new URLSearchParams({city,district});
  const response=await fetch(url,{headers:{'Accept':'application/json'}});
  const data=await response.json();
  if(!response.ok)throw Error(data.detail||'Impossible de calculer les frais.');
  if(data.configured){
   box.textContent='Frais de livraison à payer par le client : '+money(data.delivery_fee)+'. ALEX GSM assure la livraison.';
   box.dataset.configured='true';
  }else{
   box.textContent=data.message||'Tarif à confirmer avec la boutique avant de commander.';
   box.dataset.configured='false';
  }
 }catch(error){box.textContent='Tarif de livraison indisponible. Contactez ALEX GSM pour le faire confirmer avant de commander.';box.dataset.configured='false'}
}
function deliveryFields(){const method=document.getElementById('delivery-method'),fields=document.getElementById('delivery-fields'),district=document.getElementById('customer-district'),street=document.getElementById('customer-street');if(!method||!fields)return;const delivery=method.value==='delivery';fields.hidden=!delivery;if(district)district.required=delivery;if(street)street.required=delivery;refreshDeliveryQuote()}
async function checkout(e){e.preventDefault();const form=e.currentTarget,items=Object.entries(cart).map(([id,quantity])=>({id:Number(id),quantity}));if(!items.length){toast('Votre panier est vide');return}const payload={name:document.getElementById('customer-name').value.trim(),phone:document.getElementById('customer-phone').value.trim(),second_phone:document.getElementById('customer-second-phone').value.trim(),city:document.getElementById('customer-city').value.trim(),district:document.getElementById('customer-district').value.trim(),street:document.getElementById('customer-street').value.trim(),delivery_method:document.getElementById('delivery-method').value,payment_method:document.getElementById('payment-method').value,payment_reference:document.getElementById('payment-reference').value.trim(),notes:document.getElementById('customer-notes').value.trim(),accept_terms:document.getElementById('accept-terms').checked,accept_delivery_fee:document.getElementById('accept-delivery-fee')?.checked===true,items};const button=form.querySelector('button[type="submit"]');if(button)button.disabled=true;try{const r=await fetch('/api/orders',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});const data=await r.json();if(!r.ok)throw Error(data.detail||'Impossible d’enregistrer la commande');cart={};save();form.reset();deliveryFields();toggleCart();alert('Commande enregistrée : '+data.tracking_code+'\nTotal : '+money(data.total)+'\nConservez votre référence et votre téléphone pour suivre la commande.');const track=document.getElementById('track-code');if(track)track.value=data.tracking_code;document.getElementById('suivi')?.scrollIntoView({behavior:'smooth'})}catch(err){toast(err.message)}finally{if(button)button.disabled=false}}
async function trackOrder(e){e.preventDefault();const code=document.getElementById('track-code').value.trim(),phone=document.getElementById('track-phone').value.trim(),out=document.getElementById('track-result');if(!out)return;out.textContent='Recherche en cours…';try{const url='/api/orders/track?'+new URLSearchParams({code,phone});const r=await fetch(url);const data=await r.json();if(!r.ok)throw Error(data.detail||'Commande introuvable');const date=new Date(data.created_at);out.textContent='Commande '+data.tracking_code+' — '+data.status+' · Paiement : '+data.payment_status+' · Total : '+money(data.total)+' · '+(Number.isNaN(date.getTime())?'':date.toLocaleString('fr-FR'))}catch(err){out.textContent=err.message}}
document.addEventListener('DOMContentLoaded',()=>{deliveryFields();save();['customer-city','customer-district'].forEach(id=>{const field=document.getElementById(id);field?.addEventListener('change',refreshDeliveryQuote);field?.addEventListener('blur',refreshDeliveryQuote)});document.getElementById('delivery-method')?.addEventListener('change',refreshDeliveryQuote)});save();
