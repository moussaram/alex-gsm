import os, secrets
from pathlib import Path
from datetime import datetime, timezone
from fastapi import FastAPI, Depends, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from itsdangerous import URLSafeSerializer, BadSignature
from sqlalchemy import create_engine, String, Integer, Boolean, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session
from dotenv import load_dotenv

BASE = Path(__file__).resolve().parent.parent
load_dotenv(BASE / ".env")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./alexgsm.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

SECRET_KEY = os.getenv("SECRET_KEY", "")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
if len(SECRET_KEY) < 32:
    raise RuntimeError("SECRET_KEY doit contenir au moins 32 caractères aléatoires.")
if not ADMIN_USERNAME.strip() or len(ADMIN_PASSWORD) < 12:
    raise RuntimeError("Configurez ADMIN_USERNAME et un ADMIN_PASSWORD de 12 caractères minimum.")
signer = URLSafeSerializer(SECRET_KEY, salt="alexgsm-admin")

class Base(DeclarativeBase):
    pass

class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(140))
    category: Mapped[str] = mapped_column(String(80), default="Accessoires")
    description: Mapped[str] = mapped_column(Text, default="")
    price: Mapped[int] = mapped_column(Integer, default=0)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    image_url: Mapped[str] = mapped_column(String(600), default="")
    featured: Mapped[bool] = mapped_column(Boolean, default=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)

class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(40))
    location: Mapped[str] = mapped_column(String(180), default="Parakou")
    items: Mapped[str] = mapped_column(Text)
    total: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(40), default="Nouvelle")
    created_at: Mapped[str] = mapped_column(String(40), default="")

Base.metadata.create_all(engine)

def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()

def seed():
    with SessionLocal() as session:
        if session.query(Product).count():
            return
        samples = [
            ("Smartphone Android — exemple", "Téléphones", "Fiche de démonstration. Modèle et caractéristiques à confirmer.", 85000, 5, "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=900", True),
            ("Écouteurs sans fil — exemple", "Audio", "Produit fictif de présentation, disponibilité à confirmer.", 12000, 12, "https://images.unsplash.com/photo-1606220945770-b5b6c2c55bf1?w=900", True),
            ("Chargeur USB-C — exemple", "Accessoires", "Accessoire de démonstration. Vérifier compatibilité et puissance.", 5000, 20, "https://images.unsplash.com/photo-1583863788434-e58a36330cf0?w=900", False),
            ("Coque de protection — exemple", "Accessoires", "Exemple de catalogue. Choisir le modèle exact du téléphone.", 2500, 30, "https://images.unsplash.com/photo-1601593346740-925612772716?w=900", False),
        ]
        for name, category, description, price, stock, image_url, featured in samples:
            session.add(Product(name=name, category=category, description=description, price=price, stock=stock, image_url=image_url, featured=featured))
        session.commit()

seed()
app = FastAPI(title="ALEX GSM Demo API", description="Prototype de boutique — données à valider")
app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE / "templates"))

def admin_ok(request: Request):
    token = request.cookies.get("alexgsm_session")
    if not token:
        return False
    try:
        return signer.loads(token).get("admin") is True
    except BadSignature:
        return False

def require_admin(request: Request):
    if not admin_ok(request):
        raise HTTPException(status_code=401, detail="Authentification administrateur requise")

@app.get("/", response_class=HTMLResponse)
def home(request: Request, session: Session = Depends(db)):
    products = session.query(Product).filter_by(active=True).order_by(Product.featured.desc(), Product.id.desc()).all()
    return templates.TemplateResponse("index.html", {"request": request, "products": products, "whatsapp": os.getenv("WHATSAPP_NUMBER", "22997710590")})

@app.get("/admin", response_class=HTMLResponse)
def admin(request: Request, session: Session = Depends(db)):
    if not admin_ok(request):
        return templates.TemplateResponse("login.html", {"request": request, "error": None})
    products = session.query(Product).order_by(Product.id.desc()).all()
    orders = session.query(Order).order_by(Order.id.desc()).limit(100).all()
    return templates.TemplateResponse("admin.html", {"request": request, "products": products, "orders": orders})

@app.post("/admin/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    if secrets.compare_digest(username, ADMIN_USERNAME) and secrets.compare_digest(password, ADMIN_PASSWORD):
        response = RedirectResponse("/admin", status_code=303)
        response.set_cookie("alexgsm_session", signer.dumps({"admin": True}), httponly=True, secure=request.url.scheme == "https", samesite="lax", max_age=28800)
        return response
    return templates.TemplateResponse("login.html", {"request": request, "error": "Identifiants incorrects"}, status_code=401)

@app.post("/admin/logout")
def logout():
    response = RedirectResponse("/admin", status_code=303)
    response.delete_cookie("alexgsm_session")
    return response

@app.post("/admin/products")
def add_product(request: Request, name: str = Form(...), category: str = Form("Accessoires"), description: str = Form(""), price: int = Form(...), stock: int = Form(0), image_url: str = Form(""), session: Session = Depends(db)):
    require_admin(request)
    if price < 0 or stock < 0:
        raise HTTPException(400, "Prix et stock invalides")
    session.add(Product(name=name.strip()[:140], category=category[:80], description=description, price=price, stock=stock, image_url=image_url[:600], active=True))
    session.commit()
    return RedirectResponse("/admin", status_code=303)

@app.post("/admin/products/{pid}/delete")
def delete_product(pid: int, request: Request, session: Session = Depends(db)):
    require_admin(request)
    product = session.get(Product, pid)
    if product:
        session.delete(product)
        session.commit()
    return RedirectResponse("/admin", status_code=303)

@app.post("/admin/orders/{oid}/status")
def order_status(oid: int, request: Request, status: str = Form(...), session: Session = Depends(db)):
    require_admin(request)
    order = session.get(Order, oid)
    allowed = ["Nouvelle", "Confirmée", "En préparation", "Livrée", "Annulée"]
    if order and status in allowed:
        order.status = status
        session.commit()
    return RedirectResponse("/admin", status_code=303)

@app.get("/api/products")
def api_products(session: Session = Depends(db)):
    return [{"id": p.id, "name": p.name, "category": p.category, "description": p.description, "price": p.price, "stock": p.stock, "image_url": p.image_url, "featured": p.featured} for p in session.query(Product).filter_by(active=True).all()]

@app.post("/api/orders")
def create_order(payload: dict, session: Session = Depends(db)):
    name = str(payload.get("name", "")).strip()[:120]
    phone = str(payload.get("phone", "")).strip()[:40]
    items = payload.get("items", [])
    if not name or not phone or not isinstance(items, list) or not items or len(items) > 30:
        raise HTTPException(400, "Informations de commande incomplètes")
    total, lines = 0, []
    for item in items:
        if not isinstance(item, dict):
            raise HTTPException(400, "Article invalide")
        try:
            product_id = int(item.get("id", 0))
            quantity = int(item.get("quantity", 1))
        except (TypeError, ValueError):
            raise HTTPException(400, "Quantité ou produit invalide")
        if quantity < 1 or quantity > 20:
            raise HTTPException(400, "Quantité invalide")
        product = session.get(Product, product_id)
        if not product or not product.active or product.stock < quantity:
            raise HTTPException(400, "Produit indisponible ou stock insuffisant")
        total += product.price * quantity
        lines.append(f"{product.name} x{quantity} ({product.price} FCFA)")
    order = Order(customer_name=name, phone=phone, location=str(payload.get("location", "Parakou"))[:180], items="\n".join(lines), total=total, created_at=datetime.now(timezone.utc).isoformat())
    session.add(order)
    session.commit()
    session.refresh(order)
    return {"order_id": order.id, "total": total, "message": "Demande enregistrée. La boutique doit confirmer la disponibilité et le prix."}

@app.get("/health")
def health():
    return {"status": "ok", "mode": "demo"}
