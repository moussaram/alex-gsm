import os, secrets, json, re, hmac, time
import cloudinary
import cloudinary.uploader
from io import BytesIO
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict, deque
from uuid import uuid4
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from itsdangerous import URLSafeSerializer, BadSignature
from sqlalchemy import String, Integer, Boolean, Text, update
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from app.database import DATABASE_URL, engine, SessionLocal

BASE = Path(__file__).resolve().parent.parent
load_dotenv(BASE / '.env')
SECRET_KEY = os.getenv('SECRET_KEY', 'dev-only-change-me')
BUSINESS_PHONE = os.getenv('BUSINESS_PHONE', '+229 97 71 05 90')
WHATSAPP_NUMBER = re.sub(r'[^0-9]', '', os.getenv('WHATSAPP_NUMBER') or BUSINESS_PHONE)
BUSINESS_ADDRESS = os.getenv('BUSINESS_ADDRESS', '8JWH+G2C, RNIE2, Parakou, Bénin')
GOOGLE_PLACE_ID = 'ChIJoaOB--obMhAR8ahMmVyWJko'
BUSINESS_MAPS_URL = 'https://www.google.com/maps/search/?api=1&query=Alex%20GSM&query_place_id=ChIJoaOB--obMhAR8ahMmVyWJko'
signer = URLSafeSerializer(SECRET_KEY, salt='alexgsm-admin')
app = FastAPI(title='ALEX GSM — Boutique en ligne')
app.mount('/static', StaticFiles(directory=str(BASE/'static')), name='static')
templates = Jinja2Templates(directory=str(BASE/'templates'))
login_attempts = defaultdict(deque)

class Base(DeclarativeBase): pass
class Product(Base):
    __tablename__ = 'products'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(140))
    category: Mapped[str] = mapped_column(String(80), default='Accessoires')
    subcategory: Mapped[str] = mapped_column(String(100), default='')
    brand: Mapped[str] = mapped_column(String(80), default='')
    description: Mapped[str] = mapped_column(Text, default='')
    price: Mapped[int] = mapped_column(Integer, default=0)
    sale_price: Mapped[int] = mapped_column(Integer, default=0)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    image_url: Mapped[str] = mapped_column(Text, default='')
    featured: Mapped[bool] = mapped_column(Boolean, default=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
class Order(Base):
    __tablename__ = 'orders'
    id: Mapped[int] = mapped_column(primary_key=True)
    tracking_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    customer_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(40))
    second_phone: Mapped[str] = mapped_column(String(40), default='')
    city: Mapped[str] = mapped_column(String(80), default='Parakou')
    district: Mapped[str] = mapped_column(String(120), default='')
    street: Mapped[str] = mapped_column(String(180), default='')
    delivery_method: Mapped[str] = mapped_column(String(30), default='delivery')
    payment_method: Mapped[str] = mapped_column(String(30), default='cash')
    payment_status: Mapped[str] = mapped_column(String(30), default='À vérifier')
    payment_reference: Mapped[str] = mapped_column(String(100), default='')
    items: Mapped[str] = mapped_column(Text)
    total: Mapped[int] = mapped_column(Integer)
    delivery_fee: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(40), default='Nouvelle')
    created_at: Mapped[str] = mapped_column(String(40), default='')
    notes: Mapped[str] = mapped_column(Text, default='')

class AdminNotification(Base):
    __tablename__ = 'admin_notifications'
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(Integer, index=True)
    title: Mapped[str] = mapped_column(String(180))
    message: Mapped[str] = mapped_column(Text, default='')
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[str] = mapped_column(String(40), default='')

Base.metadata.create_all(engine)

def db():
    s=SessionLocal()
    try: yield s
    finally: s.close()

def admin_payload(request: Request):
    token=request.cookies.get('alexgsm_session')
    if not token: return None
    try:
        data=signer.loads(token)
        return data if data.get('admin') is True and data.get('csrf') else None
    except BadSignature: return None

def admin_ok(request: Request): return admin_payload(request) is not None

def require_admin(request: Request):
    if not admin_ok(request): raise HTTPException(401, 'Authentification administrateur requise')

def require_csrf(request: Request, token: str):
    data=admin_payload(request)
    if not data or not hmac.compare_digest(str(data.get('csrf','')), str(token or '')):
        raise HTTPException(403, 'Jeton de sécurité invalide. Rechargez la page.')

def save_product_image(image_file: UploadFile | None) -> str | None:
    if not image_file or not image_file.filename:
        return None
    allowed = {'image/jpeg', 'image/png', 'image/webp', 'image/gif'}
    if image_file.content_type not in allowed:
        raise HTTPException(400, 'Format image non accepté. Utilisez JPG, PNG, WEBP ou GIF.')
    content = image_file.file.read(5 * 1024 * 1024 + 1)
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(400, 'Image trop volumineuse : maximum 5 Mo.')
    if not content:
        raise HTTPException(400, 'Le fichier image est vide.')

    cloud_name = os.getenv('CLOUDINARY_CLOUD_NAME', '').strip()
    api_key = os.getenv('CLOUDINARY_API_KEY', '').strip()
    api_secret = os.getenv('CLOUDINARY_API_SECRET', '').strip()
    if not all((cloud_name, api_key, api_secret)):
        raise HTTPException(503, 'Stockage des images non configuré. Vérifiez les variables Cloudinary sur Render.')

    try:
        cloudinary.config(
            cloud_name=cloud_name,
            api_key=api_key,
            api_secret=api_secret,
            secure=True
        )
        result = cloudinary.uploader.upload(
            BytesIO(content),
            folder='alex-gsm/products',
            public_id=uuid4().hex,
            resource_type='image'
        )
        secure_url = result.get('secure_url')
        if not secure_url or not secure_url.startswith('https://'):
            raise RuntimeError('Cloudinary n’a pas retourné une URL HTTPS.')
        return secure_url
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(502, 'Impossible d’enregistrer cette image sur Cloudinary. Réessayez dans un instant.')

def delivery_fee_for(city: str, district: str):
    try:
        fee_map=json.loads(os.getenv('DELIVERY_FEES_JSON','{}'))
    except json.JSONDecodeError:
        raise HTTPException(503,'Configuration des frais de livraison invalide.')
    keys=[f"{city}|{district}".lower(),f"*|{district}".lower(),f"{city}|*".lower()]
    configured_fee=next((fee_map[k] for k in keys if k in fee_map),None)
    if configured_fee is None:
        return None
    try:
        fee=int(configured_fee)
    except (TypeError,ValueError):
        raise HTTPException(503,'Configuration des frais de livraison invalide.')
    if fee<0 or fee>50000:
        raise HTTPException(503,'Configuration des frais de livraison invalide.')
    return fee

@app.get('/api/delivery/quote')
def delivery_quote(city: str, district: str):
    city=city.strip()[:80]; district=district.strip()[:120]
    if not city or not district:
        raise HTTPException(400,'Indiquez la ville et le quartier pour estimer les frais.')
    fee=delivery_fee_for(city,district)
    if fee is None:
        return {'configured':False,'message':'Les frais dépendent de la distance et de votre quartier. Contactez ALEX GSM pour obtenir le montant avant de commander.'}
    return {'configured':True,'delivery_fee':fee,'message':'Les frais de livraison sont à la charge du client.'}

def current_price(p): return p.sale_price if p.sale_price and p.sale_price > 0 else p.price
def admin_context(request, **extra):
    data=admin_payload(request) or {}
    return {'csrf_token':data.get('csrf',''), **extra}

@app.get('/', response_class=HTMLResponse)
def home(request: Request, s: Session=Depends(db)):
    products=s.query(Product).filter_by(active=True).order_by(Product.featured.desc(), Product.id.desc()).all()
    latest_products=s.query(Product).filter_by(active=True).order_by(Product.id.desc()).limit(10).all()
    cats=s.query(Product.category).filter_by(active=True).distinct().all()
    return templates.TemplateResponse(request=request, name='index.html', context={'products':products,'latest_products':latest_products,'categories':[c[0] for c in cats], 'whatsapp':WHATSAPP_NUMBER})

@app.get('/boutique', response_class=HTMLResponse)
def boutique(request: Request, s: Session=Depends(db)):
    products=s.query(Product).filter_by(active=True).order_by(Product.featured.desc(), Product.id.desc()).all()
    cats=s.query(Product.category).filter_by(active=True).distinct().all()
    return templates.TemplateResponse(request=request, name='boutique.html', context={'products':products,'categories':[c[0] for c in cats],'whatsapp':WHATSAPP_NUMBER})

@app.get('/produit/{pid}', response_class=HTMLResponse)
def product_page(pid:int, request:Request, s:Session=Depends(db)):
    product=s.query(Product).filter_by(id=pid,active=True).first()
    if not product: raise HTTPException(404,'Produit introuvable')
    return templates.TemplateResponse(request=request, name='product.html', context={'product':product,'whatsapp':WHATSAPP_NUMBER})

def render_info(request:Request, title:str, intro:str, content:str):
    context={'title':title,'intro':intro,'content':content,'description':intro,'whatsapp':WHATSAPP_NUMBER,'business_phone':BUSINESS_PHONE,'business_address':BUSINESS_ADDRESS,'maps_url':BUSINESS_MAPS_URL}
    return templates.TemplateResponse(request=request, name='page.html', context=context)

@app.get('/a-propos', response_class=HTMLResponse)
def about(request:Request):
    content = f"""
    <div class="about-intro">
      <span class="eyebrow">TÉLÉPHONIE · ACCESSOIRES · PARAKOU</span>
      <h2>ALEX GSM, votre adresse mobile sur la RNIE2</h2>
      <p>ALEX GSM est une boutique de téléphonie mobile située à Parakou, au Bénin. La boutique est référencée dans le secteur RNIE2 et accompagne les personnes qui recherchent des téléphones, des accessoires GSM et des solutions liées à leurs équipements mobiles.</p>
      <p>Les informations publiques et les avis disponibles mentionnent également des accessoires pour téléphones, des équipements informatiques et l'expertise de techniciens GSM. Le catalogue en ligne évolue : contactez directement l'équipe pour confirmer le modèle, le prix et la disponibilité avant de vous déplacer.</p>
    </div>
    <div class="info-grid">
      <article class="info-card"><b>Téléphones & GSM</b><p>Un point de vente dédié à l'univers de la téléphonie mobile et aux besoins GSM du quotidien.</p></article>
      <article class="info-card"><b>Accessoires & équipements</b><p>Accessoires pour téléphones et quelques équipements informatiques sont mentionnés dans les informations publiques disponibles.</p></article>
      <article class="info-card"><b>Conseil & assistance</b><p>Les avis publics soulignent la présence de techniciens GSM. Écrivez à la boutique pour vérifier si votre besoin peut être pris en charge.</p></article>
    </div>
    <section class="google-reviews" data-google-reviews aria-live="polite">
      <div class="google-reviews-heading"><div><span class="eyebrow">ILS NOUS FONT CONFIANCE</span><h2>Les avis de nos clients</h2><p>Les retours positifs publiés sur notre fiche Google.</p></div><span class="google-rating" data-google-rating>—/5</span></div>
      <div class="google-reviews-meta"><span data-google-count>Chargement des avis Google…</span><a data-google-all href="{BUSINESS_MAPS_URL}" target="_blank" rel="noopener">Lire les avis sur Google ↗</a></div>
      <div class="google-review-list" data-google-review-list><p class="google-reviews-loading">Chargement des avis clients…</p></div>
      <small class="google-reviews-footnote">Avis provenant de Google. Les avis affichés dépendent des données mises à disposition par Google.</small>
    </section>
    <div class="about-location">
      <div class="about-location-copy"><span class="eyebrow">NOUS TROUVER</span><h2>À Parakou, le long de la RNIE2</h2><p>{BUSINESS_ADDRESS}</p><p class="maps-helper">Consultez notre position et lancez votre itinéraire directement dans Google Maps.</p></div>
      <a class="maps-cta" href="{BUSINESS_MAPS_URL}" target="_blank" rel="noopener">
        <svg class="google-maps-mark" viewBox="0 0 48 48" role="img" aria-label="Google Maps"><path fill="#34A853" d="M10 6 4 16l10 7 7-11z"/><path fill="#4285F4" d="m21 12 7-10 11 7-8 12z"/><path fill="#FBBC04" d="m14 23 10 7 7-9-10-9z"/><path fill="#EA4335" d="m31 21 8-12 7 11-14 18-8-8z"/><path fill="#4285F4" d="m4 16 10 7-8 13-5-11z"/><circle cx="24" cy="22" r="7" fill="#fff"/><circle cx="24" cy="22" r="3.5" fill="#4285F4"/></svg>
        <span><strong>Google Maps</strong><b>Voir l’itinéraire</b><small>Ouvrir notre localisation</small></span><span class="maps-arrow">↗</span>
      </a>
    </div>
    <p class="about-note">Les produits, tarifs, stocks, horaires et conditions de garantie doivent être confirmés directement auprès de la boutique avant tout achat.</p>
    <section class="about-catalog-cta"><div><span class="eyebrow">ALEX GSM · PARAKOU</span><h2>Un produit vous intéresse ?</h2><p>Parcourez notre catalogue et découvrez les téléphones et accessoires disponibles.</p></div><a class="catalog-cta-link" href="/boutique">Explorer le catalogue <span>→</span></a></section>
    """
    return render_info(request,'À propos de ALEX GSM','Votre boutique de téléphonie mobile et d’accessoires à Parakou, Bénin.',content)
@app.get('/livraison', response_class=HTMLResponse)
def delivery_page(request:Request):
    return render_info(request,'Livraison ou retrait en boutique','La livraison est assurée par ALEX GSM ; les frais de déplacement sont payés par le client.', '<div class="info-grid"><article class="info-card"><b>Livraison à domicile — frais à la charge du client</b><p>Le client paie les frais de livraison. Leur montant dépend de la distance et du quartier de destination. Lorsqu’un tarif est disponible pour votre zone, il est affiché avant la validation de la commande. Si le tarif n’est pas encore configuré, contactez la boutique pour le faire confirmer avant de commander. ALEX GSM assure l’acheminement de votre commande.</p></article><article class="info-card"><b>Retrait en boutique — sans frais de livraison</b><p>Vous pouvez choisir de récupérer votre commande directement à la boutique ; aucun frais de livraison ne s’applique au retrait.</p></article><article class="info-card"><b>Suivi de commande</b><p>Utilisez votre référence de commande et le numéro de téléphone communiqué lors de l’achat.</p></article></div>')
@app.get('/faq', response_class=HTMLResponse)
def faq_page(request:Request):
    content = """
    <div class="faq-item"><details><summary>Dois-je créer un compte pour commander ?</summary><p>Non. La commande se fait sans compte client.</p></details></div>
    <div class="faq-item"><details><summary>Quels modes de réception ?</summary><p>La livraison est assurée par ALEX GSM, mais ses frais sont à la charge du client et varient selon la distance et le quartier. Le tarif applicable est affiché avant la validation lorsqu'il est configuré. Le retrait en boutique n'entraîne pas de frais de livraison.</p></details></div>
    <div class="faq-item"><details><summary>Comment payer ?</summary><p>Paiement à la livraison/retrait ou Mobile Money. Un paiement Mobile Money reste en attente jusqu’à vérification.</p></details></div>
    <div class="faq-item"><details><summary>Comment suivre ma commande ?</summary><p>Saisissez votre référence et le téléphone associé depuis l’accueil.</p></details></div>
    """
    return render_info(request, 'Questions fréquentes', 'Les informations utiles pour parcourir la boutique et préparer une commande.', content)
@app.get('/contact', response_class=HTMLResponse)
def contact_page(request:Request):
    content = f"""
    <div class="contact-grid">
      <article class="contact-card"><span class="contact-icon">☎</span><h2>Téléphone</h2><p>{BUSINESS_PHONE}</p><a class="btn contact-action-btn" href="tel:+22997710590"><span class="contact-action-title">Appeler maintenant</span><small>Appuyez ici pour joindre ALEX GSM</small></a></article>
      <article class="contact-card contact-whatsapp"><span class="contact-icon">◉</span><h2>WhatsApp</h2><p>Écrivez-nous pour demander un prix, vérifier un stock ou poser une question sur une commande.</p><a class="btn" href="https://wa.me/{WHATSAPP_NUMBER}?text=Bonjour%20ALEX%20GSM%2C%20je%20vous%20contacte%20depuis%20votre%20site." target="_blank" rel="noopener"><span class="contact-action-title">Écrire sur WhatsApp ↗</span><small>Appuyez ici pour envoyer votre message</small></a></article>
      <article class="contact-card"><span class="contact-icon">⌖</span><h2>Adresse</h2><p>{BUSINESS_ADDRESS}</p><a class="text-link" href="{BUSINESS_MAPS_URL}" target="_blank" rel="noopener">Voir l'itinéraire ↗</a></article>
    </div>
    <div class="contact-help"><h2>Que souhaitez-vous savoir ?</h2><p>Pour gagner du temps, précisez le nom du téléphone ou de l'accessoire recherché, votre budget éventuel et votre quartier si vous demandez des informations sur la livraison.</p><a class="btn" href="https://wa.me/{WHATSAPP_NUMBER}?text=Bonjour%20ALEX%20GSM%2C%20je%20souhaite%20un%20renseignement%20sur%20un%20produit." target="_blank" rel="noopener"><span class="contact-action-title">Demander un renseignement ↗</span><small>Appuyez ici pour envoyer votre demande sur WhatsApp</small></a></div>
    """
    return render_info(request,'Contactez ALEX GSM','Appelez-nous ou écrivez-nous directement sur WhatsApp pour vos questions et commandes.',content)
@app.get('/conditions', response_class=HTMLResponse)
def terms_page(request:Request):
    return render_info(request,'Conditions de vente','Informations contractuelles à compléter et faire valider par le commerçant.', '<p>Cette démonstration ne constitue pas des conditions de vente définitives. Identité légale, prix, paiement, livraison, retours et garanties doivent être validés avant ouverture.</p>')
@app.get('/confidentialite', response_class=HTMLResponse)
def privacy_page(request:Request):
    return render_info(request,'Confidentialité','Protection des informations nécessaires au traitement des commandes.', '<p>Les coordonnées sont utilisées pour traiter la commande. L’accès doit être limité aux personnes autorisées et le site de production doit utiliser HTTPS, une politique de conservation et les mentions légales applicables.</p>')

@app.get('/admin', response_class=HTMLResponse)
def admin(request: Request, s: Session=Depends(db)):
    if not admin_ok(request): return templates.TemplateResponse(request=request, name='login.html', context={'error':None})
    return templates.TemplateResponse(request=request, name='admin.html', context=admin_context(request,products=s.query(Product).order_by(Product.id.desc()).all(),orders=s.query(Order).order_by(Order.id.desc()).limit(150).all(),unread_notifications=s.query(AdminNotification).filter_by(is_read=False).count()))

@app.get('/admin/notifications', response_class=HTMLResponse)
def admin_notifications(request: Request, s: Session=Depends(db)):
    if not admin_ok(request):
        return RedirectResponse('/admin', status_code=303)
    rows=s.query(AdminNotification).order_by(AdminNotification.id.desc()).limit(100).all()
    entries=[]
    for notification in rows:
        order=s.get(Order, notification.order_id)
        if order:
            entries.append({'notification':notification,'order':order,'items':json.loads(order.items or '[]')})
    unread=s.query(AdminNotification).filter_by(is_read=False).count()
    return templates.TemplateResponse(request=request,name='notifications.html',context=admin_context(request,entries=entries,unread_notifications=unread))

@app.post('/admin/notifications/{notification_id}/read')
def mark_notification_read(notification_id:int, request:Request, csrf_token:str=Form(...), s:Session=Depends(db)):
    require_admin(request); require_csrf(request,csrf_token)
    notification=s.get(AdminNotification,notification_id)
    if notification:
        notification.is_read=True
        s.commit()
    return RedirectResponse('/admin/notifications',status_code=303)

@app.post('/admin/notifications/read-all')
def mark_all_notifications_read(request:Request, csrf_token:str=Form(...), s:Session=Depends(db)):
    require_admin(request); require_csrf(request,csrf_token)
    s.query(AdminNotification).filter_by(is_read=False).update({'is_read':True})
    s.commit()
    return RedirectResponse('/admin/notifications',status_code=303)

@app.get('/api/admin/notifications/unread-count')
def admin_unread_notification_count(request:Request, s:Session=Depends(db)):
    require_admin(request)
    return {'unread':s.query(AdminNotification).filter_by(is_read=False).count()}

@app.post('/admin/login')
def login(request: Request, username: str=Form(...), password: str=Form(...)):
    ip=request.client.host if request.client else 'unknown'; now=time.time(); attempts=login_attempts[ip]
    while attempts and now-attempts[0]>900: attempts.popleft()
    if len(attempts)>=8: raise HTTPException(429,'Trop de tentatives. Réessayez dans 15 minutes.')
    expected_user=os.getenv('ADMIN_USERNAME'); expected_pass=os.getenv('ADMIN_PASSWORD')
    if not expected_user or not expected_pass or SECRET_KEY=='dev-only-change-me' or expected_pass=='change-this-before-deploy':
        return templates.TemplateResponse(request=request,name='login.html',context={'error':'Configurez les secrets de production avant utilisation.'},status_code=503)
    if secrets.compare_digest(username,expected_user) and secrets.compare_digest(password,expected_pass):
        attempts.clear(); token=signer.dumps({'admin':True,'csrf':secrets.token_urlsafe(32)})
        r=RedirectResponse('/admin',status_code=303); r.set_cookie('alexgsm_session',token,httponly=True,secure=request.url.scheme=='https',samesite='strict',max_age=28800); return r
    attempts.append(now)
    return templates.TemplateResponse(request=request,name='login.html',context={'error':'Identifiants incorrects'},status_code=401)

@app.post('/admin/logout')
def logout(request:Request, csrf_token:str=Form(...)):
    require_admin(request); require_csrf(request,csrf_token)
    r=RedirectResponse('/admin',status_code=303); r.delete_cookie('alexgsm_session'); return r

@app.post('/admin/products')
def add_product(request:Request, csrf_token:str=Form(...), name:str=Form(...), category:str=Form(...), subcategory:str=Form(''), brand:str=Form(''), description:str=Form(''), price:int=Form(...), sale_price:int=Form(0), stock:int=Form(0), image_url:str=Form(''), image_file:UploadFile|None=File(None), featured:str=Form(''), s:Session=Depends(db)):
    require_admin(request); require_csrf(request,csrf_token)
    name=name.strip(); category=category.strip()
    if not name or not category or len(name)>140 or len(category)>80 or price<=0 or stock<0 or sale_price<0 or (sale_price and sale_price>=price): raise HTTPException(400,'Vérifiez les informations, prix et stock.')
    if image_url and not (image_url.startswith('https://') or image_url.startswith('/static/')): raise HTTPException(400,'Image : utilisez une URL HTTPS ou un chemin /static/.')
    uploaded_image=save_product_image(image_file)
    s.add(Product(name=name,category=category,subcategory=subcategory.strip()[:100],brand=brand.strip()[:80],description=description.strip(),price=price,sale_price=sale_price,stock=stock,image_url=uploaded_image or image_url.strip(),featured=featured=='yes')); s.commit()
    return RedirectResponse('/admin',status_code=303)

@app.post('/admin/products/{pid}/edit')
def edit_product(pid:int, request:Request, csrf_token:str=Form(...), name:str=Form(...), category:str=Form(...), subcategory:str=Form(''), brand:str=Form(''), description:str=Form(''), price:int=Form(...), sale_price:int=Form(0), stock:int=Form(0), image_url:str=Form(''), image_file:UploadFile|None=File(None), featured:str=Form(''), active:str=Form('yes'), s:Session=Depends(db)):
    require_admin(request); require_csrf(request,csrf_token)
    p=s.get(Product,pid)
    if not p: raise HTTPException(404,'Produit introuvable.')
    name=name.strip(); category=category.strip()
    if not name or not category or len(name)>140 or len(category)>80 or price<=0 or stock<0 or sale_price<0 or (sale_price and sale_price>=price): raise HTTPException(400,'Vérifiez les informations, prix et stock.')
    if image_url and not (image_url.startswith('https://') or image_url.startswith('/static/')): raise HTTPException(400,'Image : utilisez une URL HTTPS ou un chemin /static/.')
    uploaded_image=save_product_image(image_file)
    p.name=name; p.category=category; p.subcategory=subcategory.strip()[:100]; p.brand=brand.strip()[:80]; p.description=description.strip(); p.price=price; p.sale_price=sale_price; p.stock=stock; p.image_url=uploaded_image or image_url.strip() or p.image_url; p.featured=featured=='yes'; p.active=active=='yes'
    s.commit()
    return RedirectResponse('/admin',status_code=303)

@app.post('/admin/products/{pid}/delete')
def delete_product(pid:int, request:Request, csrf_token:str=Form(...), s:Session=Depends(db)):
    require_admin(request); require_csrf(request,csrf_token); p=s.get(Product,pid)
    if p: p.active=False; s.commit()
    return RedirectResponse('/admin',status_code=303)

@app.post('/admin/orders/{oid}/status')
def order_status(oid:int, request:Request, csrf_token:str=Form(...), status:str=Form(...), payment_status:str=Form(...), s:Session=Depends(db)):
    require_admin(request); require_csrf(request,csrf_token); o=s.get(Order,oid)
    allowed=['Nouvelle','Confirmée','En préparation','En livraison','Prête au retrait','Livrée','Retirée','Annulée']
    payments=['À vérifier','En attente','Payé','Échoué','Remboursé','Paiement à la livraison']
    if not o: raise HTTPException(404,'Commande introuvable.')
    if status not in allowed or payment_status not in payments: raise HTTPException(400,'Statut invalide.')
    if o.status=='Annulée' and status!='Annulée': raise HTTPException(400,'Une commande annulée ne peut pas être réactivée.')
    if status=='Annulée' and o.status!='Annulée':
        for line in json.loads(o.items):
            p=s.get(Product,line['product_id'])
            if p: p.stock += int(line['quantity'])
    o.status=status; o.payment_status=payment_status; s.commit()
    return RedirectResponse('/admin',status_code=303)

@app.get('/api/products')
def api_products(s:Session=Depends(db)):
    return [{'id':p.id,'name':p.name,'category':p.category,'subcategory':p.subcategory,'brand':p.brand,'description':p.description,'price':p.price,'sale_price':p.sale_price,'current_price':current_price(p),'stock':p.stock,'image_url':p.image_url,'featured':p.featured} for p in s.query(Product).filter_by(active=True).all()]

@app.post('/api/orders')
def create_order(payload:dict, s:Session=Depends(db)):
    name=str(payload.get('name','')).strip()[:120]; phone=re.sub(r'[^0-9+]', '', str(payload.get('phone','')))[:40]
    items=payload.get('items',[])
    if len(name)<2 or len(phone)<8 or not isinstance(items,list) or not items or len(items)>50: raise HTTPException(400,'Nom, téléphone et panier sont obligatoires.')
    delivery=payload.get('delivery_method'); payment=payload.get('payment_method')
    if delivery not in ['delivery','pickup'] or payment not in ['cash','mobile']: raise HTTPException(400,'Mode de livraison ou paiement invalide.')
    city=str(payload.get('city','Parakou')).strip()[:80]; district=str(payload.get('district','')).strip()[:120]; street=str(payload.get('street','')).strip()[:180]
    if delivery=='delivery' and (not city or not district or not street): raise HTTPException(400,'Ville, quartier et rue ou repère sont obligatoires.')
    if delivery=='pickup': district='Retrait en boutique'; street=''
    if payload.get('accept_terms') is not True: raise HTTPException(400,'Veuillez accepter les conditions de vente et la politique de confidentialité.')
    quantities={}
    for item in items:
        try: pid=int(item.get('id',0)); qty=int(item.get('quantity',0))
        except (TypeError,ValueError,AttributeError): raise HTTPException(400,'Article invalide.')
        if qty<1 or qty>20: raise HTTPException(400,'Quantité invalide.')
        quantities[pid]=quantities.get(pid,0)+qty
    lines=[]; total=0
    for pid,qty in quantities.items():
        p=s.get(Product,pid)
        if not p or not p.active or p.stock<qty: raise HTTPException(400,'Un produit est indisponible ou le stock est insuffisant.')
        unit=current_price(p); total+=unit*qty
        lines.append({'product_id':p.id,'name':p.name,'quantity':qty,'unit_price':unit,'line_total':unit*qty})
    # Le tarif est calculé côté serveur selon la zone configurée, jamais depuis le navigateur.
    fee=delivery_fee_for(city,district) if delivery=='delivery' else 0
    if delivery=='delivery' and fee is None:
        raise HTTPException(400,'Les frais de livraison de votre quartier doivent être confirmés par ALEX GSM avant la commande. Contactez la boutique ou choisissez le retrait.')
    if delivery=='delivery' and payload.get('accept_delivery_fee') is not True:
        raise HTTPException(400,'Veuillez confirmer que les frais de livraison sont à la charge du client.')
    try:
        for pid,qty in quantities.items():
            result=s.execute(update(Product).where(Product.id==pid,Product.active.is_(True),Product.stock>=qty).values(stock=Product.stock-qty))
            if result.rowcount != 1: raise HTTPException(409,'Le stock vient de changer. Actualisez votre panier et réessayez.')
        code='AG-'+secrets.token_hex(5).upper()
        order=Order(tracking_code=code,customer_name=name,phone=phone,second_phone=re.sub(r'[^0-9+]','',str(payload.get('second_phone','')))[:40],city=city,district=district,street=street,delivery_method=delivery,payment_method=payment,payment_status='En attente' if payment=='mobile' else 'Paiement à la livraison',payment_reference=str(payload.get('payment_reference',''))[:100],items=json.dumps(lines,ensure_ascii=False),total=total+fee,delivery_fee=fee,status='Nouvelle',created_at=datetime.now(timezone.utc).isoformat(),notes=str(payload.get('notes',''))[:500])
        s.add(order); s.flush()
        s.add(AdminNotification(
            order_id=order.id,
            title=f"Nouvelle commande {code}",
            message=f"{name} · {len(lines)} article(s) · {total+fee:,} FCFA".replace(',', ' '),
            is_read=False,
            created_at=order.created_at
        ))
        s.commit(); s.refresh(order)
    except Exception:
        s.rollback(); raise
    return {'order_id':order.id,'tracking_code':code,'subtotal':total,'delivery_fee':fee,'total':order.total,'status':order.status,'payment_status':order.payment_status,'message':'Commande enregistrée. Les frais de livraison sont à la charge du client ; la boutique assure la livraison. La boutique doit confirmer la disponibilité, le montant et le paiement.'}

@app.get('/api/orders/track')
def track_order(code:str, phone:str, s:Session=Depends(db)):
    order=s.query(Order).filter_by(tracking_code=code.strip().upper()).first()
    normalized=re.sub(r'[^0-9]','',phone)
    if not order or not hmac.compare_digest(re.sub(r'[^0-9]','',order.phone),normalized): raise HTTPException(404,'Commande introuvable. Vérifiez la référence et le téléphone.')
    return {'tracking_code':order.tracking_code,'status':order.status,'payment_status':order.payment_status,'created_at':order.created_at,'total':order.total,'delivery_method':order.delivery_method}

_google_reviews_cache = {"expires": 0, "data": None}

@app.get('/api/google-reviews')
def google_reviews():
    """Return positive public reviews from Google Places API, cached for 30 minutes."""
    api_key = os.getenv('GOOGLE_PLACES_API_KEY', '').strip()
    place_id = os.getenv('GOOGLE_PLACE_ID', GOOGLE_PLACE_ID).strip()
    if not api_key or not place_id:
        return {"configured": False, "rating": None, "total_reviews": 0, "reviews": [], "message": "Les avis Google seront affichés après la configuration de la fiche Google."}
    now = time.time()
    cached = _google_reviews_cache.get("data")
    if cached and now < _google_reviews_cache["expires"]:
        return cached
    url = f"https://places.googleapis.com/v1/places/{place_id}?languageCode=fr"
    req = Request(url, headers={
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "id,displayName,rating,userRatingCount,reviews,googleMapsUri",
        "Accept": "application/json"
    })
    try:
        with urlopen(req, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, ValueError) as exc:
        if cached:
            return cached
        return {"configured": True, "available": False, "rating": None, "total_reviews": 0, "reviews": [], "message": "Les avis Google sont momentanément indisponibles."}
    positive = []
    for review in payload.get("reviews", []):
        rating = int(review.get("rating") or 0)
        if rating < 4:
            continue
        author = review.get("authorAttribution") or {}
        text_data = review.get("text") or {}
        positive.append({
            "rating": rating,
            "text": (text_data.get("text") or "").strip(),
            "author": author.get("displayName") or "Client Google",
            "author_url": author.get("uri") or "",
            "published": review.get("relativePublishTimeDescription") or "",
            "google_url": payload.get("googleMapsUri") or ""
        })
    data = {
        "configured": True,
        "available": True,
        "rating": payload.get("rating"),
        "total_reviews": payload.get("userRatingCount", 0),
        "reviews": positive,
        "google_url": payload.get("googleMapsUri") or BUSINESS_MAPS_URL,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    _google_reviews_cache.update({"expires": now + 1800, "data": data})
    return data

@app.get('/health')
def health():
    try:
        with engine.connect() as conn: conn.exec_driver_sql('SELECT 1')
        return {'status':'ok','service':'alex-gsm','database':'connected'}
    except Exception: raise HTTPException(503,'Database unavailable')
