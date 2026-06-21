# Med Agent — Agent de triage clinique

Workflow multi-agents de triage médical construit avec **LangGraph**. Le système mène un entretien diagnostique, synthétise les résultats, recommande des soins intermédiaires sûrs, soumet le cas à la validation d'un médecin, puis génère un rapport HTML structuré.

## Fonctionnement

```
Superviseur
   │
   ▼  Entretien diagnostique (5 questions / réponses)
Synthèse clinique  →  Recommandation de soins intermédiaires
   │
   ▼  Revue médecin (validation humaine)
Génération du rapport HTML (serveur MCP)
   │
   ▼
Rapport final
```

- **Entretien** : 5 questions générées dynamiquement selon les réponses du patient.
- **Synthèse** : analyse clinique structurée des réponses recueillies.
- **Soins intermédiaires** : mesures sûres et non prescriptives (repos, hydratation, consulter un médecin…).
- **Revue médecin** : point d'arrêt humain ; le médecin approuve ou ajoute des notes.
- **Rapport** : document HTML complet généré par un serveur MCP dédié, avec badge d'urgence (Routine / Urgent / Urgence).

## Captures d'écran

### Page d'accueil
![Page d'accueil](screenshots/homepage.png)

### Entretien avec l'agent
![Entretien](screenshots/agent_chat.png)

### Revue par le médecin
![Revue médecin 1](screenshots/phy_review1.png)
![Revue médecin 2](screenshots/phy_review2.png)

### Rapport généré
![Rapport 1](screenshots/report1.png)
![Rapport 2](screenshots/report2.png)

## Prérequis

- Python 3.12
- [`uv`](https://github.com/astral-sh/uv) pour la gestion des dépendances Python
- Node.js (pour le frontend)
- Un backend LLM : [Ollama](https://ollama.com) (par défaut) ou une clé API Anthropic

## Installation

```powershell
# Dépendances Python
uv sync

# Dépendances frontend
cd frontend
npm install
```

Copiez `.env.example` vers `.env` et ajustez la configuration :

```powershell
copy .env.example .env
```

## Configuration

| Variable             | Défaut                     | Description                                  |
|----------------------|----------------------------|----------------------------------------------|
| `INFERENCE_PROVIDER` | `ollama`                   | Backend LLM : `ollama` ou `anthropic`        |
| `OLLAMA_MODEL`       | `llama3.2`                 | Modèle utilisé avec Ollama                   |
| `OLLAMA_BASE_URL`    | `http://localhost:11434`   | URL du serveur Ollama                        |
| `ANTHROPIC_MODEL`    | `claude-sonnet-4-6`        | Modèle utilisé avec Anthropic                |
| `ANTHROPIC_API_KEY`  | —                          | Requise si `INFERENCE_PROVIDER=anthropic`    |

## Lancement

### Application web (API + frontend)

```powershell
# API (FastAPI) — http://localhost:8001
uv run python api.py

# Frontend (Vite) — http://localhost:5173
cd frontend
npm run dev
```

### En ligne de commande

```powershell
uv run python main.py
```

## API

| Méthode | Endpoint                            | Description                                  |
|---------|-------------------------------------|----------------------------------------------|
| `POST`  | `/sessions/start`                   | Crée une session (`thread_id`)               |
| `POST`  | `/consultation/start`               | Démarre une consultation                     |
| `POST`  | `/consultation/resume`              | Envoie une réponse et reprend le workflow    |
| `GET`   | `/consultation/{thread_id}`         | État courant de la consultation              |
| `GET`   | `/consultation/{thread_id}/report`  | Récupère le rapport HTML final               |

## Tests

```powershell
uv run pytest
```

## Structure du projet

```
med_agent/        Logique des agents et du graphe LangGraph
mcp_server/       Serveur MCP de génération de rapports HTML
frontend/         Interface React + Vite
api.py            API FastAPI
main.py           Exécution en ligne de commande
reports/          Rapports HTML générés
```
