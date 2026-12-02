# Lac de données S3 — architecture de données Stripe

Ce dépôt déploie, en Python, le lac de données S3 de l'architecture de données que je propose pour Stripe.

## Contexte

L'architecture répond à cinq besoins :

| Besoin | Brique AWS |
|---|---|
| Paiements fiables (transactions ACID) | RDS PostgreSQL |
| Analytique rapide | Redshift (schéma en étoile) |
| Données semi-structurées (logs, clickstream, avis) | DocumentDB |
| Intégration entre les systèmes | Airflow (MWAA) et S3 |
| Sécurité et conformité (RGPD, PCI-DSS, CCPA) | KMS, IAM, CloudTrail, tokenisation des cartes |

Chaque nuit, les données des bases de production sont extraites vers le lac S3 :
d'abord brutes dans `raw/`, puis nettoyées dans `clean/`, avant d'être chargées dans Redshift.
Ce dépôt déploie ce lac.
Les choix techniques, les options écartées et les limites de cette démonstration sont justifiés dans [l'ADR 001](docs/adr/001-lac-de-donnees-s3.md).

## Ce que fait le déploiement

- crée le bucket s'il n'existe pas, sans rien dupliquer s'il existe déjà ;
- impose et vérifie ses réglages : accès public bloqué, chiffrement SSE-S3, versioning ;
- dépose des transactions fictives dans `raw/`, puis leur version nettoyée dans `clean/`.

## Prérequis

- Python 3.12 ou plus récent et [uv](https://docs.astral.sh/uv/)
- Un compte AWS et un profil AWS CLI dont l'utilisateur a les droits S3

## Installation

```bash
uv sync
```

## Configuration

Créer le profil AWS CLI local, avec les clés d'accès d'un utilisateur IAM disposant des droits S3 :

```bash
aws configure --profile stripe-demo
```

Puis créer le fichier d'environnement :

```bash
cp .env.example .env
```

Dans `.env`, remplacer `changeme` par un suffixe aléatoire, tiré une seule fois :

```bash
uv run python -c "import secrets; print(secrets.token_hex(3))"
```

| Variable | Rôle |
|---|---|
| `AWS_PROFILE` | Profil AWS CLI local à utiliser |
| `LAKE_BUCKET` | Nom du bucket, unique au monde et fixe |
| `LAKE_REGION` | Région AWS (`eu-north-1`, Stockholm) |

`.env` n'est jamais versionné. Aucun identifiant AWS ne figure dans le code.

## Utilisation

Déployer le lac : le bucket est créé s'il n'existe pas, ses réglages sont imposés et vérifiés, les transactions du jour sont déposées dans `raw/`, puis nettoyées et écrites dans `clean/`.

```bash
uv run --env-file .env stripe deploy
```

```
Bucket stripe-lake-xxxxxx créé (eu-north-1)
Accès public bloqué : vérifié
Chiffrement SSE-S3 : vérifié
Versioning activé : vérifié
raw/transactions/date=2026-12-01/transactions.csv : 100 lignes envoyées
clean/transactions/date=2026-12-01/transactions.csv : 97 lignes envoyées
3 lignes rejetées : 1 montant invalide, 1 devise manquante, 1 doublon
```

La commande peut être relancée sans risque : un bucket existant n'est pas recréé (« existe déjà ») et les fichiers de transactions sont réécrits sous la même clé, les anciennes versions restant conservées par le versioning.

Supprimer le lac, toutes versions comprises :

```bash
uv run --env-file .env stripe destroy
```

## Données de démonstration

Les transactions sont fictives et générées avec une graine fixe : chaque lancement produit les mêmes 100 lignes.

- les cartes sont représentées par des jetons (`tok_…`), jamais par un numéro ;
- les adresses IP appartiennent aux plages réservées à la documentation (RFC 5737) ;
- trois défauts sont introduits volontairement (un doublon, un montant négatif, une devise vide) pour l'étape de nettoyage.

`raw/` et `clean/` ont la même structure, partitionnée par date : `<couche>/transactions/date=AAAA-MM-JJ/transactions.csv`.

## Nettoyage (`raw/` → `clean/`)

Le nettoyage relit le fichier brut stocké dans `raw/` et applique trois règles :

| Règle | Objectif |
|---|---|
| Suppression des doublons d'identifiant | Intégrité : une transaction n'est comptée qu'une fois |
| Rejet des montants nuls ou négatifs et des devises vides | Qualité des données chargées dans l'entrepôt |
| Troncature de l'IP au réseau (`192.0.2.45` → `192.0.2.0`) | Minimisation des données personnelles (RGPD) |

Les rejets sont comptés par motif. Le fichier brut n'est jamais modifié.

## Tests

```bash
uv run pytest -q
```
