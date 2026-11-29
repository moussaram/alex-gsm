# Cahier des charges fonctionnel — ALEX GSM
Version 2.0 — 29 novembre 2026

## 1. Vision
Créer une boutique e-commerce mobile-first, moderne, claire et rassurante pour ALEX GSM à Parakou (Bénin). Le site est actuellement une démonstration indépendante. Aucun produit, tarif, stock, horaire ou service ne doit être présenté comme confirmé sans validation du commerçant. Publication officielle et domaine uniquement après son accord.

## 2. Parcours de navigation
- Accueil : identité visuelle blanc/bleu, bannière commerciale, nouveautés, produits vedettes, promotions, avantages, contact.
- Boutique : catalogue, recherche, filtres, catégories et sous-catégories.
- Fiche produit : nom, photos, marque, description, compatibilité, prix, prix promotionnel, disponibilité et quantité.
- Panier : plusieurs références, quantités, sous-total et frais de livraison.
- Validation : coordonnées, réception, paiement, récapitulatif et confirmation.
- Suivi : référence unique de commande + numéro de téléphone.
- Administration privée : produits, catégories, stocks, commandes, paiements, livraison et statistiques.

## 3. Taxonomie initiale du catalogue
Les catégories et sous-catégories doivent être administrables. Proposition initiale :
1. Téléphones : smartphones Android, iPhone, téléphones classiques, reconditionnés.
2. Coques et protections : coques simples, antichoc, vitres trempées, films.
3. Chargeurs et câbles : chargeurs rapides, USB-C, Lightning, Micro-USB, adaptateurs.
4. Écouteurs et audio : Bluetooth, filaires, casques, enceintes.
5. Batteries et alimentation : batteries, power banks, charge sans fil.
6. Gadgets et accessoires : montres connectées, supports, trépieds, accessoires divers.
7. Promotions : offres, réductions, packs.
Un produit peut être associé à une catégorie, une sous-catégorie et une marque. Les catégories vides peuvent être masquées côté boutique.

## 4. Gestion des produits par le commerçant
L'administration doit permettre :
- créer, modifier, désactiver et réactiver un produit ;
- renseigner nom, catégorie, sous-catégorie, marque, description, compatibilité, prix normal, prix promo, quantité, référence/SKU ;
- téléverser plusieurs photos, définir la photo principale et réordonner la galerie ;
- activer « nouveauté », « vedette » ou « promotion » ;
- consulter les stocks et les alertes de stock faible ;
- modifier les catégories et sous-catégories sans intervention technique.
Toute modification est répercutée immédiatement dans le catalogue public. Un produit déjà commandé ne doit pas être supprimé physiquement si cela compromet l'historique ; il doit être désactivé.

## 5. Informations client à la commande
Champs requis :
- nom et prénom ;
- numéro de téléphone principal ;
- ville ;
- choix de réception ;
- consentement aux conditions de vente et à la politique de confidentialité.
Champs complémentaires :
- deuxième numéro ;
- quartier ;
- rue, maison, carrefour ou repère ;
- instructions au livreur.
Pour le retrait en boutique, l'adresse de livraison est masquée et remplacée par les instructions de retrait. Les données personnelles ne doivent être visibles que par les personnes autorisées.

## 6. Livraison — choix validé : les deux options
Le client choisit :
A. Livraison à domicile : ville, quartier, rue/maison/repère et téléphone obligatoires. Le système affiche les zones desservies et les frais configurés par le commerçant avant confirmation.
B. Retrait en boutique : pas de frais de livraison ; afficher l'adresse et les horaires seulement après validation par le propriétaire.
L'administration doit gérer les zones, frais, délais indicatifs et conditions de livraison. Aucun frais ni délai ne doit être inventé dans la démonstration.

## 7. Paiement — choix validé : les deux options
A. Paiement à la livraison ou au retrait : statut « À payer », puis « Payé » uniquement après encaissement confirmé.
B. Mobile Money : afficher les instructions et le numéro marchand vérifiés par le commerçant. Le statut reste « En attente de vérification » tant qu'une confirmation fiable du prestataire ou une vérification manuelle n'a pas eu lieu.
Une capture, une référence saisie par le client ou une page de retour ne constitue pas à elle seule une preuve de paiement. À terme, intégrer une API Mobile Money officielle avec vérification serveur/webhook, idempotence et rapprochement.
Ne jamais stocker de code PIN, mot de passe Mobile Money ou OTP.

## 8. Commandes et suivi — choix validé : les deux côtés
À la validation, le serveur :
- revérifie prix, statut actif et stock depuis la base ;
- calcule le total côté serveur ;
- réserve/décrémente le stock de façon transactionnelle ;
- crée une référence aléatoire non séquentielle ;
- enregistre un instantané des lignes de commande, prix, coordonnées et mode choisi.
Le client reçoit une confirmation et suit sa commande avec référence + téléphone.
Le commerçant voit toutes les commandes et peut changer le statut :
Nouvelle → Confirmée → En préparation → En livraison / Prête au retrait → Livrée / Retirée ; Annulée.
Le paiement a son propre statut : À payer, En attente, À vérifier, Payé, Échoué, Remboursé.
Prévoir notifications WhatsApp/SMS/e-mail seulement après choix et configuration d'un fournisseur. Ne pas exposer les commandes d'autres clients.

## 9. Administration et indicateurs
- authentification forte, session sécurisée, déconnexion ;
- tableau des ventes, commandes par statut, produits en rupture et stock faible ;
- recherche et filtres sur commandes ;
- fiche commande avec articles, adresse, paiement, historique et contact client ;
- gestion des catégories, sous-catégories, frais de livraison et paramètres boutique ;
- journal des actions administrateur.

## 10. Règles de conception
- Mobile-first, rapide, accessible, textes en français et prix en FCFA.
- Visuels réels et cohérents, aucune image de produit fictif présentée comme stock réel.
- CTA visibles : Ajouter au panier, Commander, Suivre ma commande, Contacter.
- États explicites : disponible, faible stock, rupture, commande en attente, confirmée, expédiée/livrée.
- Aucune inscription client obligatoire pour commander.
- Prévoir les pages Contact, À propos, Livraison/Retours, Conditions de vente et Confidentialité.

## 11. Architecture technique cible
- Frontend : HTML/CSS/JavaScript responsive.
- Backend : FastAPI.
- Données : PostgreSQL en production, SQLite uniquement en développement.
- Images : stockage objet privé/public avec validation du type et de la taille.
- Hébergement : Railway ou Render avec variables secrètes, HTTPS, sauvegardes et logs.
- Paiement : intégration d'un prestataire agréé et webhooks signés si paiement automatisé.

## 12. Critères d'acceptation
1. Un administrateur peut créer et modifier un produit avec catégorie et sous-catégorie.
2. Un client trouve un produit par recherche et filtre.
3. Le panier gère plusieurs articles et quantités sans dépasser le stock.
4. Le client choisit livraison ou retrait.
5. Les frais de livraison affichés correspondent à la zone configurée.
6. Le client choisit paiement à la livraison/retrait ou Mobile Money.
7. Une commande est enregistrée avec référence unique et prix figés.
8. Le commerçant peut traiter la commande et mettre à jour son statut.
9. Le client consulte uniquement sa commande via référence et téléphone.
10. Le statut « Payé » n'est attribué qu'après vérification réelle.
11. Les tests couvrent stock insuffisant, champs manquants, mauvais téléphone, commande annulée et paiement non confirmé.
12. Le site ne passe en production officielle qu'après accord du propriétaire et validation des données.

## 13. État d'implémentation
Ce document fixe la cible fonctionnelle. Il ne signifie pas que toutes les fonctionnalités sont déjà développées. La version actuelle doit encore recevoir les évolutions techniques, migrations de base, protections de sécurité, stockage d'images, configuration des zones/frais, intégration Mobile Money et tests avant production.
