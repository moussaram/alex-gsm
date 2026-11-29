# ALEX GSM — prototype e-commerce

Prototype indépendant de boutique en ligne pour ALEX GSM à Parakou (Bénin). Ce dépôt sert à préparer une démonstration commerciale ; ce n'est pas le site officiel de la boutique. Les produits, prix, stocks, photos, coordonnées, horaires et conditions doivent être validés par le commerçant avant toute publication officielle.

## Cahier des charges
Le cahier des charges fonctionnel v2 est disponible dans [docs/CAHIER_DES_CHARGES.md](docs/CAHIER_DES_CHARGES.md). Il intègre les choix validés :
- Livraison à domicile **ou** retrait à la boutique.
- Paiement à la livraison/au retrait **ou** Mobile Money, avec vérification effective avant le statut « Payé ».
- Suivi de commande par le client et gestion complète par le commerçant.

Il définit également le catalogue par catégories/sous-catégories, l'administration des produits, les informations client, le cycle de commande, la sécurité, l'architecture cible et les critères d'acceptation.

## Démarrage local
```bash
python -m venv .venv
source .venv/bin/activate  # Windows : .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
# Configurer des valeurs réelles et sécurisées dans .env avant le démarrage
uvicorn app.main:app --reload
```

- Accueil : http://127.0.0.1:8000
- Catalogue indépendant : http://127.0.0.1:8000/boutique
- Fiche produit : http://127.0.0.1:8000/produit/ID
- Administration : http://127.0.0.1:8000/admin
- Santé : http://127.0.0.1:8000/health

## Variables d'environnement
Configurer `SECRET_KEY`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `WHATSAPP_NUMBER`, `BUSINESS_PHONE`, `BUSINESS_ADDRESS`, `DATABASE_URL` et `DELIVERY_FEES_JSON`. La configuration SQLAlchemy centralisée se trouve dans `app/database.py` : SQLite reste disponible en local, tandis que PostgreSQL utilise le pilote psycopg 3 et un pool de connexions prudent. Un exemple de chaîne PostgreSQL locale/Render est fourni dans `.env.postgres.example`. Pour les frais, utiliser un objet JSON dont les clés sont `ville|quartier` en minuscules (ex. `parakou|zongo`) ; `parakou|*` ou `*|zongo` peuvent servir de règle de repli. Aucun tarif n'est supposé : une zone non configurée ne peut pas être commandée en livraison. Ne jamais committer `.env`.

La page « À propos » et la page « Contact » affichent les coordonnées ALEX GSM (8JWH+G2C, RNIE2, Parakou) et des liens directs `tel:` / WhatsApp. Un bouton WhatsApp flottant est disponible sur l'accueil, le catalogue, les fiches produits et les pages d'information. Le numéro WhatsApp par défaut est `+229 97 71 05 90` ; il peut être remplacé via `WHATSAPP_NUMBER`.

## PostgreSQL

Pour un PostgreSQL local, copiez `.env.postgres.example` vers `.env`, créez une base et un utilisateur PostgreSQL, puis remplacez `DATABASE_URL` par votre URL réelle. Installez les dépendances avec `pip install -r requirements.txt`, puis vérifiez la connexion avec `python scripts/check_database.py`. L'application crée actuellement les tables ORM au démarrage via `Base.metadata.create_all(engine)` ; ce mécanisme crée les tables manquantes, mais ne modifie pas automatiquement les tables existantes. Une stratégie de migrations devra être ajoutée avant les évolutions de schéma en production.

Sur Render, créez d'abord une ressource PostgreSQL dans le même workspace et la même région que le service web. Copiez son **Internal Database URL** dans la variable d'environnement `DATABASE_URL` du service Render. N'utilisez pas l'URL externe depuis le service hébergé. Ne placez jamais de vraie chaîne de connexion dans GitHub.

## Avant la production
La cible fonctionnelle est documentée mais ne doit pas être confondue avec un déploiement terminé. La branche de travail corrige le checkout, le suivi, la gestion des produits/commandes, les protections CSRF des actions administrateur, la validation des stocks, des pages séparées (accueil, catalogue, fiches produit et informations), une identité graphique ALEX GSM et l'ajout de produits avec téléversement d'images depuis l'administration (JPG, PNG, WEBP, GIF, 5 Mo maximum). La vérification CI couvre la compilation Python, les templates Jinja et la syntaxe JavaScript. Il reste à tester les migrations SQL et les parcours fonctionnels, à configurer un stockage persistant pour les images sur l'hébergeur, à mettre en place la gestion dynamique des catégories, les notifications et l'intégration Mobile Money officielle. Utiliser PostgreSQL, HTTPS, sauvegardes et secrets gérés par l'hébergeur.

Ne pas publier sous l'identité officielle d'ALEX GSM ni relier un domaine officiel sans l'accord du propriétaire.


## Avis Google Maps

La page « À propos » affiche la note globale, le nombre total d'avis et les avis positifs (4 ou 5 étoiles) renvoyés par Google Places API (New). Le serveur conserve le résultat en mémoire pendant 30 minutes ; le navigateur actualise le widget toutes les 30 minutes et au retour sur l'onglet. La clé API reste côté serveur.

Configurer dans Render > Environment :
- `GOOGLE_PLACES_API_KEY` : clé Google Maps Platform avec Places API (New) activée et facturation configurée.
- `GOOGLE_PLACE_ID` : identifiant exact de la fiche Google Maps ALEX GSM.

L'API Place Details renvoie au maximum cinq avis, triés par pertinence par Google : le site ne peut donc pas garantir l'affichage de chaque avis publié ni une liste exhaustive de tous les nouveaux avis. Les avis affichés sont filtrés à 4 étoiles ou plus. La demande du champ `reviews` relève du niveau tarifaire Place Details Enterprise + Atmosphere ; consulter la tarification Google avant activation. La note et le nombre total d'avis sont également fournis par Google. L'absence de clé ou de Place ID est signalée dans le widget, sans inventer de note ni d'avis.

Documentation officielle : [Place Details (New)](https://developers.google.com/maps/documentation/places/web-service/place-details).
