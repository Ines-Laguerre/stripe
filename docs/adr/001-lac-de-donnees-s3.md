# ADR 001 — Déploiement du lac de données S3

- Statut : accepté
- Date : 2026-12-02

## Contexte

L'architecture de données proposée pour Stripe s'appuie sur un lac S3 : chaque nuit, les données
des bases de production (RDS PostgreSQL, DocumentDB) y sont extraites dans `raw/`, nettoyées dans
`clean/`, puis chargées dans Redshift. Le lac est donc le point de passage entre les systèmes
transactionnels, analytiques et le ML.

Ce dépôt déploie ce lac en code et le démontre en production. Contraintes :

- le bucket doit être privé, chiffré, versionné, avec `raw/` et `clean/` ;
- le déploiement doit être idempotent et se supprimer aussi simplement qu'il se crée ;
- aucun identifiant AWS dans le dépôt ;
- coût minimal, sur un compte AWS en plan gratuit ;
- périmètre volontairement limité à l'essentiel.

## Décisions

### 1. Outil de déploiement : script Python (boto3)

| Option | Avantages | Inconvénients |
|---|---|---|
| Terraform | Idempotence et suppression natives, aperçu des changements (`plan`), standard du marché | Nouveau langage (HCL), fichier d'état à gérer hors du dépôt |
| **Script Python (boto3)** | Même langage que le reste du projet, messages explicites, aucun outil supplémentaire | Idempotence et suppression à coder soi-même |

L'idempotence est assurée explicitement : le bucket n'est créé que s'il n'existe pas, et chaque
réglage est réappliqué puis relu à chaque lancement. Une modification manuelle dans la console est
ainsi corrigée au lancement suivant.

### 2. Région : eu-north-1 (Stockholm)

Le choix initial était eu-west-3 (Paris), pour héberger les données en France. La création y a été
refusée par une règle d'organisation (*service control policy*) qui limite le compte à eu-north-1.

Stockholm reste dans l'Union européenne : les données ne quittent pas l'UE (RGPD). La région est une
variable de configuration (`LAKE_REGION`) : en changer ne demande aucune modification du code.

### 3. Chiffrement : SSE-S3

| Option | Avantages | Inconvénients |
|---|---|---|
| **SSE-S3** | Gratuit, aucune clé à gérer | Pas de traçabilité de l'usage des clés |
| SSE-KMS (clé gérée dans KMS) | Contrôle d'accès à la clé, chaque usage journalisé dans CloudTrail | Environ 1 $/mois par clé, suppression différée d'au moins 7 jours |

SSE-S3 suffit pour une démonstration sur données fictives. Depuis 2023, il est appliqué par défaut
aux nouveaux buckets, comme le blocage de l'accès public : le script ne s'appuie pas sur ces défauts,
il les impose et les vérifie.

### 4. Périmètre : S3 seul

Les autres briques (MWAA, Redshift, RDS, DocumentDB) coûtent pour certaines plusieurs centaines de
dollars par mois et ne sont pas nécessaires pour démontrer le lac. Elles restent décrites dans le
schéma d'architecture, sans être déployées.

### 5. Données : transactions fictives, de `raw/` à `clean/`

| Option | Avantages | Inconvénients |
|---|---|---|
| Dossiers vides | Minimum de code | Lac abstrait, versioning invisible |
| **Transactions fictives, brutes puis nettoyées** | Parcours ELT complet, versioning démontrable | Code de génération et de nettoyage à tester |
| Transactions et clickstream | Illustre aussi l'intégration avec DocumentDB | Double le travail sans nouvel argument |

- 100 transactions générées avec une graine fixe : chaque lancement produit les mêmes données.
- Aucune donnée réelle : jetons à la place des numéros de carte, adresses IP issues des plages
  réservées à la documentation (RFC 5737).
- Trois défauts volontaires (doublon, montant négatif, devise vide) rendent le nettoyage observable.
- Nettoyage en trois règles : suppression des doublons (intégrité), rejet des lignes invalides
  (qualité), troncature de l'IP (minimisation RGPD). Le fichier brut n'est jamais modifié.
- Format CSV, lu et écrit avec la bibliothèque standard : aucune dépendance autre que boto3.
- Partitionnement par date (`date=AAAA-MM-JJ`), date fixe pour que la relance réécrive la même
  partition.

### 6. Orchestration : une commande qui enchaîne les tâches

| Option | Avantages | Inconvénients |
|---|---|---|
| **Commande unique (`stripe deploy`)** | Aucun coût, aucune infrastructure supplémentaire | Pas de planification ni de reprise automatique |
| Airflow en local | Vrai DAG visible | Installation lourde, ne tourne pas dans le cloud |
| MWAA | Architecture cible | Coût élevé, réseau privé à configurer |

`stripe deploy` enchaîne trois tâches indépendantes : bucket, dépôt dans `raw/`, nettoyage vers
`clean/`. Le nettoyage relit le fichier stocké dans `raw/` : chaque tâche peut être rejouée seule.
En production, ces trois fonctions deviendraient les tâches d'un DAG MWAA planifié chaque nuit.

## Conséquences

- Le lac se déploie et se supprime en une commande depuis un clone vierge.
- Une relance ne crée aucun doublon ; les fichiers réécrits sont conservés en plusieurs versions.

Limites assumées, et ce que je ferais en production :

| Limite de la démonstration | En production |
|---|---|
| Chiffrement SSE-S3 | SSE-KMS avec une clé dédiée, usage journalisé |
| Utilisateur IAM avec `AmazonS3FullAccess` et clés d'accès | Rôle IAM limité au bucket (moindre privilège), identifiants temporaires |
| Pas de politique imposant HTTPS | Politique de bucket refusant toute requête non chiffrée |
| Date de lot fixe | Date passée en paramètre par l'orchestrateur |
| Une seule région, sans réplication | Réplication vers une seconde région de l'UE (reprise après sinistre) |
| Nettoyage limité à l'IPv4 et aux montants numériques | Validation de schéma complète, motifs de rejet supplémentaires |
