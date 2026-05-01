# ClassroomAI — Référence API

Base URL : `http://localhost:8000/api/v1`

Authentification : JWT Bearer sur toutes les routes sauf `/auth/login` et `/auth/refresh`.
Le jeton d'accès s'obtient avec `POST /auth/login` puis se transmet via l'en-tête
`Authorization: Bearer <token>`.

> Pour la spec OpenAPI complète et interactive, démarrer le backend et ouvrir
> `http://localhost:8000/docs` (Swagger UI) ou `http://localhost:8000/redoc` (ReDoc).

## Auth

| Méthode | URL                | Description                                       |
| ------- | ------------------ | ------------------------------------------------- |
| POST    | `/auth/login`      | Authentifie un utilisateur. Retourne access + refresh |
| POST    | `/auth/refresh`    | Renouvelle un jeton d'accès                       |
| GET     | `/auth/me`         | Retourne l'utilisateur courant                    |

`POST /auth/login`

```json
{ "email": "admin@classroomai.local", "password": "ClassroomAI2024!" }
```

Réponse :

```json
{
  "access_token": "...",
  "refresh_token": "...",
  "token_type": "bearer",
  "user": { "id": "...", "email": "...", "full_name": "...", "role": "admin" }
}
```

## Caméras (admin uniquement)

| Méthode | URL                          |
| ------- | ---------------------------- |
| GET     | `/cameras/`                  |
| POST    | `/cameras/`                  |
| GET     | `/cameras/{id}`              |
| PUT     | `/cameras/{id}`              |
| DELETE  | `/cameras/{id}`              |
| POST    | `/cameras/{id}/test`         |
| GET     | `/cameras/{id}/snapshot`     |
| POST    | `/cameras/mobile/token`      |

## Étudiants (admin, enseignant)

| Méthode | URL                                   |
| ------- | ------------------------------------- |
| GET     | `/students/?class_group=...`          |
| POST    | `/students/`                          |
| GET     | `/students/{id}`                      |
| PUT     | `/students/{id}`                      |
| POST    | `/students/{id}/enroll` (multipart)   |
| GET     | `/students/{id}/embedding-status`     |
| DELETE  | `/students/{id}/embedding`            |

## Séances

| Méthode | URL                            | Rôles requis            |
| ------- | ------------------------------ | ----------------------- |
| POST    | `/sessions/`                   | enseignant, admin       |
| GET     | `/sessions/`                   | tous                    |
| GET     | `/sessions/{id}`               | tous                    |
| PUT     | `/sessions/{id}/end`           | enseignant (sa séance), admin |
| PUT     | `/sessions/{id}/pause`         | id.                     |
| PUT     | `/sessions/{id}/resume`        | id.                     |
| GET     | `/sessions/{id}/live`          | tous (snapshot REST)    |

## Métriques & analytics

| Méthode | URL                                          |
| ------- | -------------------------------------------- |
| GET     | `/metrics/session/{sid}`                     |
| GET     | `/metrics/session/{sid}/timeline`            |
| GET     | `/metrics/student/{sid}/sessions`            |
| GET     | `/metrics/student/{sid}/profile`             |
| GET     | `/metrics/class/summary/{sid}`               |
| GET     | `/metrics/orientation/{sid}` (conseiller, admin) |

## Rapports

| Méthode | URL                                       |
| ------- | ----------------------------------------- |
| POST    | `/reports/session/{sid}/pdf`              |
| POST    | `/reports/session/{sid}/csv`              |
| POST    | `/reports/student/{sid}/orientation/pdf`  |
| GET     | `/reports/task/{task_id}`                 |
| GET     | `/reports/download/{filename}`            |

## Dashboard

| Méthode | URL                | Rôles                  |
| ------- | ------------------ | ---------------------- |
| GET     | `/dashboard/overview` | tous                |
| GET     | `/dashboard/alerts`   | psychologue, admin  |

## WebSockets

### `WS /ws/session/{session_id}?token=<jwt>`

Messages serveur → client :

```json
{ "type": "frame_update", "data": { "students": [...], "class_summary": {...}, "timestamp": "..." } }
{ "type": "alert", "data": { "alert_type": "...", "severity": "warning", "message": "...", "session_id": "...", "student_id": "..." } }
{ "type": "session_status", "data": { "status": "connected", "session_id": "..." } }
```

Cadence : maximum 1 `frame_update` par seconde (debounce serveur).

### `WS /ws/camera/mobile/{relay_token}`

Permet à un téléphone d'envoyer des trames JPEG (binaires) qui sont injectées dans le pipeline
comme une caméra normale. Le `relay_token` est un JWT court généré via
`POST /cameras/mobile/token`.

## Codes d'erreur

| Code | Signification                                                    |
| ---- | ---------------------------------------------------------------- |
| 401  | Jeton manquant, invalide ou expiré                              |
| 403  | Rôle insuffisant pour la route demandée                          |
| 404  | Ressource introuvable                                            |
| 422  | Payload invalide (validation Pydantic)                          |
| 503  | Dépendance externe indisponible (caméra hors-ligne, modèle non chargé) |
