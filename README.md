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

## Ce que fait le déploiement

- crée le bucket s'il n'existe pas, sans rien dupliquer s'il existe déjà ;
- impose et vérifie ses réglages : accès public bloqué, chiffrement SSE-S3, versioning ;
- dépose des transactions fictives dans `raw/`, puis leur version nettoyée dans `clean/`.

Développement en cours : le bucket et le dépôt des transactions dans `raw/` sont en place ; leur nettoyage vers `clean/` arrive ensuite.

## Prérequis

- Python 3.12 ou plus récent et [uv](https://docs.astral.sh/uv/)
- Un compte AWS et un profil AWS CLI dont l'utilisateur a les droits S3

## Installation

```bash
uv sync
```

## Configuration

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

Déployer le lac : le bucket est créé s'il n'existe pas, ses réglages sont imposés et vérifiés, puis les transactions du jour sont déposées dans `raw/`.

```bash
uv run --env-file .env stripe deploy
```

```
Bucket stripe-lake-xxxxxx créé (eu-north-1)
Accès public bloqué : vérifié
Chiffrement SSE-S3 : vérifié
Versioning activé : vérifié
raw/transactions/date=2026-12-01/transactions.csv : 100 lignes envoyées
```

La commande peut être relancée sans risque : un bucket existant n'est pas recréé (« existe déjà ») et le fichier de transactions est réécrit sous la même clé, l'ancienne version restant conservée par le versioning.

Supprimer le lac, toutes versions comprises :

```bash
uv run --env-file .env stripe destroy
```

## Données de démonstration

Les transactions sont fictives et générées avec une graine fixe : chaque lancement produit les mêmes 100 lignes.

- les cartes sont représentées par des jetons (`tok_…`), jamais par un numéro ;
- les adresses IP appartiennent aux plages réservées à la documentation (RFC 5737) ;
- trois défauts sont introduits volontairement (un doublon, un montant négatif, une devise vide) pour l'étape de nettoyage.

Les fichiers sont partitionnés par date : `raw/transactions/date=AAAA-MM-JJ/transactions.csv`.

## Tests

```bash
uv run pytest -q
```
