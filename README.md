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
Configurer `SECRET_KEY`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `WHATSAPP_NUMBER`, `DATABASE_URL` et `DELIVERY_FEES_JSON`. Pour les frais, utiliser un objet JSON dont les clés sont `ville|quartier` en minuscules (ex. `parakou|zongo`) ; `parakou|*` ou `*|zongo` peuvent servir de règle de repli. Aucun tarif n'est supposé : une zone non configurée ne peut pas être commandée en livraison. Ne jamais committer `.env`.

## Avant la production
La cible fonctionnelle est documentée mais ne doit pas être confondue avec un déploiement terminé. La branche de travail corrige le checkout, le suivi, la gestion des produits/commandes, les protections CSRF des actions administrateur, la validation des stocks et ajoute une vérification CI de syntaxe. Il reste à mettre en œuvre et tester les migrations SQL, le téléversement d'images, la gestion des catégories, les notifications, l'intégration Mobile Money officielle et les tests fonctionnels complets. Utiliser PostgreSQL, HTTPS, sauvegardes et secrets gérés par l'hébergeur.

Ne pas publier sous l'identité officielle d'ALEX GSM ni relier un domaine officiel sans l'accord du propriétaire.
