# Décisions d'architecture — ClassroomAI

Document vivant. Chaque décision significative est consignée ici.

## D-001 — PostgreSQL + pgvector
Pour stocker les embeddings FaceNet (512D) directement dans la même base que les autres données métier, on utilise l'extension `pgvector`. Évite un service séparé (Pinecone/Qdrant) pour un déploiement on-premise simplifié.

## D-002 — SQLAlchemy 2.x async ORM
Compatible avec FastAPI async. Pool natif. Permet `async with session.begin()` propre.

## D-003 — Migrations Alembic en mode synchrone
`env.py` utilise `DATABASE_SYNC_URL` (psycopg2) car Alembic n'est pas async-friendly. L'app runtime utilise `DATABASE_URL` (asyncpg).

## D-004 — Chiffrement des mots de passe caméra avec Fernet
Dérivation SHA-256 + base64 d'une clé `CAMERA_PASSWORD_ENCRYPTION_KEY` du `.env`. Permet de déployer avec une clé personnalisée par environnement.

## D-005 — JWT avec deux types (access + refresh)
- `access_token` : 8h de validité (cours scolaire complet)
- `refresh_token` : 7 jours
Le champ `type` du payload distingue les deux et empêche un refresh d'être utilisé comme access.

## D-006 — RBAC via dépendances FastAPI
Plutôt que des décorateurs personnalisés, on utilise `Depends(require_roles(...))`. Permet aux dépendances RBAC d'être visibles dans la doc OpenAPI auto-générée.

## D-007 — Pipeline vision CPU-only
- `torch==2.2.2` (pas de cuda).
- DeepFace en mode `opencv` backend (le plus rapide CPU).
- MediaPipe FaceMesh + Hands (optimisé CPU/Mobile).
- Cible 3–5 FPS par caméra.

## D-008 — Métriques agrégées 30s par fenêtre
Compromis entre granularité (visualisable) et coût (DB write). Une séance d'1h = 120 lignes par étudiant. Aggregation par Celery beat toutes les 30s.

## D-009 — WebSocket avec debounce 1s
Le pipeline produit ~4 FPS mais le frontend ne peut pas afficher 4 mises à jour/seconde sans saturer. Broadcaster déduplique à 1 message/s par session.

## D-010 — Frontend en français, code en anglais
Les noms de variables, fonctions, et schemas API restent en anglais. Tous les textes utilisateur (labels, erreurs, PDF, alertes) sont en français.

## D-011 — Suivi anonyme avant identification
Si l'identifier ne trouve pas d'embedding correspondant (similarité < 0.75), on attribue un `anonymous_track_id = "anon_{tracker_id}"`. Permet d'analyser des étudiants non enrôlés sans bloquer le pipeline.

## D-012 — Pages avec rendu conditionnel par rôle (RoleGuard)
Plus simple qu'un système de routing dynamique : chaque composant sensible est wrappé dans `<RoleGuard allow={["admin"]}>`. Le router lui-même est aussi filtré pour éviter les liens cassés.

## D-013 — Caméra mobile via WebSocket binaire
Endpoint dédié `/ws/camera/mobile/{token}`. JWT court (8h) généré par admin. Le téléphone envoie des JPEG binaires; le serveur les traite comme un flux normal. Mode test uniquement (latence trop variable pour usage prod).
