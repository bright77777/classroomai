# ClassroomAI — Guide de démarrage

Ce document explique pas à pas comment installer et lancer ClassroomAI sur Ubuntu 22.04 / 24.04.

## Prérequis

- **Ubuntu 22.04 ou 24.04** (autres distributions Linux possibles, non testées)
- **Python 3.11 ou 3.12**
- **Node.js 20+** et **npm 10+**
- **Docker** + **Docker Compose v2**
- **8 Go RAM** minimum (16 Go recommandé pour un fonctionnement fluide)
- **20 Go** d'espace disque (modèles + base + traces vidéo intermédiaires)

Vérifier les versions :

```bash
python3 --version
node --version
docker --version
docker compose version
```

## Étape 1 — Lancer les services PostgreSQL et Redis

Depuis la racine du projet :

```bash
docker compose up -d
```

Cela démarre :
- `postgres` : PostgreSQL 15 + pgvector sur `localhost:5432`
- `redis` : Redis 7 sur `localhost:6379`

Vérifier que les conteneurs sont en bonne santé :

```bash
docker compose ps
```

## Étape 2 — Configurer le backend

```bash
cd backend
cp .env.example .env
```

Éditer `backend/.env` et **renseigner les valeurs suivantes** :

| Variable                          | Description                                                 |
| --------------------------------- | ----------------------------------------------------------- |
| `DATABASE_URL`                    | URL asyncpg. Par défaut OK avec docker compose.            |
| `DATABASE_SYNC_URL`               | URL synchrone (pour Alembic). Par défaut OK.                |
| `REDIS_URL`                       | URL Redis. Par défaut OK avec docker compose.              |
| `SECRET_KEY`                      | Clé JWT. **Générer avec** `openssl rand -hex 32`          |
| `CAMERA_PASSWORD_ENCRYPTION_KEY`  | Chiffrement des mots de passe caméras. **Générer pareil**.  |
| `ACCESS_TOKEN_EXPIRE_MINUTES`     | Durée des jetons d'accès (défaut 480 = 8 h).                |
| `FATIGUE_ALERT_THRESHOLD`         | Seuil de fatigue déclenchant une alerte (défaut 0.75).      |

Puis installer les dépendances Python :

```bash
pip install -r requirements.txt
```

> En CPU pur, `torch==2.2.2` et `torchvision==0.17.2` s'installent depuis PyPI (~700 Mo). Aucune
> installation CUDA n'est nécessaire ni souhaitée.

## Étape 3 — Migrations base de données

```bash
make migrate
```

Cela applique la migration initiale `0001_initial.py`, crée l'extension `vector`, et toutes les
tables (`users`, `cameras`, `students`, `class_sessions`, `metrics_30s`, `session_summaries`,
`subject_profiles`, `alerts`).

## Étape 4 — Créer les utilisateurs par défaut

```bash
make seed
```

Comptes créés :

| Email                              | Mot de passe       | Rôle                   |
| ---------------------------------- | ------------------ | ---------------------- |
| admin@classroomai.local            | ClassroomAI2024!   | admin                  |
| enseignant@classroomai.local       | Test1234!          | enseignant             |
| conseiller@classroomai.local       | Test1234!          | conseiller_orientation |
| psy@classroomai.local              | Test1234!          | psychologue            |

## Étape 5 — Lancer le backend

Trois processus sont nécessaires (chacun dans un terminal séparé) :

```bash
# Terminal 1 — API FastAPI
make dev

# Terminal 2 — Worker Celery (rapports + alertes en arrière-plan)
make worker

# Terminal 3 — Beat Celery (planificateur agrégation 30s + scan d'alertes)
make beat
```

L'API est accessible sur `http://localhost:8000` :
- Swagger UI : `http://localhost:8000/docs`
- ReDoc : `http://localhost:8000/redoc`
- Health check : `http://localhost:8000/health`

## Étape 6 — Configurer le frontend

```bash
cd ../frontend
cp .env.example .env
```

`frontend/.env` doit contenir :

| Variable               | Valeur recommandée                       |
| ---------------------- | ---------------------------------------- |
| `VITE_API_BASE_URL`    | `http://localhost:8000/api/v1`           |
| `VITE_WS_BASE_URL`     | `ws://localhost:8000/ws`                 |
| `VITE_APP_NAME`        | `ClassroomAI`                            |

Installer puis démarrer :

```bash
npm install
npm run dev
```

Le frontend est accessible sur `http://localhost:5173`.

## Étape 7 — Premier accès

1. Ouvrir `http://localhost:5173` dans un navigateur récent (Chromium, Firefox).
2. Se connecter avec :
   - Email : `admin@classroomai.local`
   - Mot de passe : `
   `
3. Vous arrivez sur le tableau de bord. La barre latérale s'adapte au rôle.

## Étape 8 — Ajouter une caméra IP

1. Connecter avec le compte **admin**.
2. Aller dans **Caméras** (menu latéral).
3. Cliquer sur **Ajouter caméra**.
4. Renseigner :
   - **Nom** : `Caméra avant salle 101` (par exemple)
   - **URL du flux** : `rtsp://192.168.1.42:554/Streaming/Channels/101` (selon votre fabricant)
   - **Identifiant / Mot de passe** : si la caméra requiert authentification
   - **FPS cible** : 4 (recommandé)
5. Cliquer **Ajouter**.
6. La caméra apparaît dans la table. Cliquer sur l'icône **Tester connexion** pour vérifier.
7. Cliquer **Snapshot** pour voir un cliché.

## Étape 9 — Mode test avec caméra mobile

1. Toujours sur la page **Caméras**, descendre à la section **Mode test — caméra mobile**.
2. Cliquer **Générer un jeton**. Un QR code apparaît.
3. Sur un téléphone, scanner le QR code (il pointe vers `ws://serveur/ws/camera/mobile/<token>`).
4. Utiliser une appli WebSocket simple ou un script qui ouvre la caméra du téléphone et envoie
   chaque trame JPEG en binaire sur ce WebSocket.
5. Le téléphone devient une caméra virtuelle utilisable lors de la création d'une séance.
6. **Limite** : le mode mobile est *uniquement à des fins de test*. La latence et la stabilité
   ne sont pas garanties pour un usage en production.

## Étape 10 — Démarrer une séance d'analyse

1. Connecter avec `enseignant@classroomai.local`.
2. Aller dans **Vue en direct**.
3. Saisir une **matière** (ex. `Mathématiques`).
4. Sélectionner une ou plusieurs **caméras** (Ctrl-clic pour multi-sélection).
5. Cliquer **Démarrer séance**.
6. Le flux apparaît avec des cadres colorés autour des visages détectés. La barre latérale droite
   affiche l'engagement classe en temps réel.

## Comptes de test

| Rôle                   | Email                          | Mot de passe       | Permissions clés                         |
| ---------------------- | ------------------------------ | ------------------ | ---------------------------------------- |
| admin                  | admin@classroomai.local        | ClassroomAI2024!   | Tout                                     |
| enseignant             | enseignant@classroomai.local   | Test1234!          | Démarrer/terminer séances, vues directes |
| conseiller_orientation | conseiller@classroomai.local   | Test1234!          | Rapports d'orientation                   |
| psychologue            | psy@classroomai.local          | Test1234!          | Alertes fatigue/détresse, agrégats émotionnels |

## Résolution de problèmes fréquents

### 1. `make migrate` échoue avec `database "classroomai_db" does not exist`
Le conteneur `postgres` n'a pas fini de démarrer. Attendre 10–15 secondes puis réessayer.
Vérifier avec `docker compose logs postgres`.

### 2. `pip install` échoue sur `mediapipe`
MediaPipe nécessite Python 3.10–3.12 (pas 3.13 au moment de cette doc). Vérifier
`python3 --version`. Si nécessaire installer Python 3.12 :
`sudo apt install python3.12 python3.12-venv`.

### 3. `make seed` échoue avec `relation "users" does not exist`
Migrations non appliquées. Lancer `make migrate` d'abord.

### 4. Le frontend affiche `Identifiants invalides` mais le seed a réussi
Vérifier que la variable `VITE_API_BASE_URL` pointe bien sur l'API (port 8000) et que le backend
est démarré. Tester avec `curl http://localhost:8000/health`.

### 5. Caméra IP : `ok=false, error="VideoCapture could not open stream"`
- Vérifier que l'URL RTSP est correcte (la copier depuis l'interface web du fabricant)
- Vérifier les identifiants
- Tester l'URL avec `ffplay rtsp://...` ou `vlc rtsp://...` depuis la même machine
- Certaines caméras utilisent un sous-flux : essayer `/Streaming/Channels/102` (`/103` ...)

### 6. Visages non identifiés (toujours `anon_*`)
- Vérifier qu'au moins 3 photos d'enrôlement ont été capturées (idéalement 5)
- Réinitialiser puis ré-enrôler en variant les angles
- Le seuil de similarité est `EMBEDDING_SIMILARITY_THRESHOLD=0.75`. L'abaisser dans `.env` peut
  aider mais augmente les faux positifs

### 7. Celery beat n'écrit aucune ligne dans `metrics_30s`
- Vérifier que `make worker` et `make beat` tournent simultanément
- Vérifier la connexion Redis : `redis-cli ping` doit répondre `PONG`
- Lire les logs Celery pour identifier l'erreur

### 8. Le navigateur refuse l'accès à la webcam (page Enrôlement étudiant)
La capture `getUserMedia` exige HTTPS *ou* `localhost`. En production utiliser un certificat TLS,
en local rester sur `http://localhost:5173`.

### 9. Performances dégradées (FPS < 2 sur une seule caméra)
- Vérifier que `WORKERS=1` (la duplication d'inférences n'apporte rien sur CPU)
- Réduire `MAX_FACES_PER_FRAME` (40 → 20) si la classe est petite
- Vérifier la charge CPU : un Core i5 8c suffit pour ~2 caméras simultanées en CPU pur

### 10. Les rapports PDF ne se téléchargent pas
- Vérifier que les workers Celery tournent
- Si Celery n'est pas démarré, le code bascule en mode synchrone inline (lent mais fonctionnel)
- Inspecter `/tmp/classroomai_reports/` pour voir si les fichiers sont bien générés

## Architecture en bref

```
Caméras IP / Mobile relay
        │
        ▼
StreamManager (threads OpenCV)  ── snapshots ──► Frontend
        │
        ▼
Pipeline vision (par caméra, en thread)
   ├─ FaceDetector (MediaPipe)
   ├─ ByteTracker (IoU)
   ├─ FaceIdentifier (FaceNet) ── pgvector ──► Postgres.students
   ├─ EmotionAnalyzer (DeepFace)
   ├─ GazeAnalyzer (solvePnP)
   ├─ GestureAnalyzer (MediaPipe Hands)
   └─ EngagementCalculator
        │
        ├──► aggregator.push_frame_metrics (mémoire)
        └──► broadcaster.push (WebSocket → dashboard)

Celery beat toutes les 30 s
   ├─ flush_30s_windows → INSERT metrics_30s
   └─ evaluate_alerts   → INSERT alerts + WS push
```

Le frontend (React + Vite) consomme `/ws/session/{id}` et les routes REST `/api/v1/*`.

## Documentation complémentaire

- `docs/API.md` — référence API complète
- `docs/DECISIONS.md` — décisions d'architecture
- `docs/LIMITES_METHODOLOGIQUES.md` — limites éthiques et scientifiques (à lire absolument
  avant toute interprétation des résultats)
