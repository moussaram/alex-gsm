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

- Boutique : http://127.0.0.1:8000
- Administration : http://127.0.0.1:8000/admin
- Santé : http://127.0.0.1:8000/health

## Variables d'environnement
Configurer `SECRET_KEY`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `WHATSAPP_NUMBER` et `DATABASE_URL`. Ne jamais committer `.env`.

## Avant la production
La cible fonctionnelle est documentée mais ne doit pas être confondue avec un déploiement terminé. Il reste à mettre en œuvre et tester les fonctions du cahier des charges, ajouter les migrations SQL, CSRF et limitation des connexions, téléversement d'images, frais/zones de livraison, notifications et intégration Mobile Money officielle. Utiliser PostgreSQL, HTTPS, sauvegardes et secrets gérés par l'hébergeur.

Ne pas publier sous l'identité officielle d'ALEX GSM ni relier un domaine officiel sans l'accord du propriétaire.
