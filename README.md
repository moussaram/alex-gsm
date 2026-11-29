# ALEX GSM — démonstration e-commerce

Prototype commercial indépendant destiné à être présenté au propriétaire d'ALEX GSM (Parakou, Bénin). Ce projet n'est pas le site officiel de la boutique et ne doit pas être publié comme tel sans autorisation écrite.

## Fonctionnalités
- Boutique responsive : recherche, catégories, fiches produit, panier local.
- Commande envoyée vers WhatsApp (aucun paiement en ligne n'est simulé).
- API FastAPI : catalogue, création de commandes, connexion administrateur, gestion des produits et commandes.
- SQLite par défaut pour démarrer ; `DATABASE_URL` configurable pour PostgreSQL.
- Photos de démonstration distantes ; remplacer par des photos et prix validés par le commerçant.

## Démarrage local
```bash
python -m venv .venv
source .venv/bin/activate  # Windows : .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
# Remplacer les valeurs d'exemple par un identifiant, un mot de passe unique (12 caractères minimum) et une clé secrète aléatoire d'au moins 32 caractères.
uvicorn app.main:app --reload
```
Ouvrir http://127.0.0.1:8000. Administration : http://127.0.0.1:8000/admin.

## Déploiement
- Déployer l'application FastAPI sur Render ou Railway.
- Configurer `DATABASE_URL`, `SECRET_KEY`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `WHATSAPP_NUMBER`.
- Utiliser PostgreSQL et un stockage objet persistant pour les photos en production.
- Configurer HTTPS, sauvegardes, politique de confidentialité et conditions de vente avant ouverture publique.
- Acheter et relier le domaine seulement après accord du propriétaire et validation de son identité commerciale.

## Données de démonstration
Les produits, prix, descriptions et stocks sont fictifs. Le numéro de contact fourni doit être confirmé par le propriétaire. Les commandes de démonstration ne constituent pas des ventes réelles.

## Sécurité — obligatoire avant déploiement
- L'application refuse de démarrer sans `SECRET_KEY` (32 caractères minimum), `ADMIN_USERNAME` et `ADMIN_PASSWORD` (12 caractères minimum).
- Ne jamais committer le fichier `.env` ni partager les secrets.
- Ce dépôt reste une démonstration : ajouter une protection CSRF, une limitation des tentatives de connexion, une validation renforcée des commandes et des tests avant une mise en production.
