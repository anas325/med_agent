# Med Agent — Agent de triage clinique

Workflow multi-agents de triage médical construit avec **LangGraph**. Le système mène un entretien diagnostique, synthétise les résultats, recommande des soins intermédiaires sûrs, soumet le cas à la validation d'un médecin, puis génère un rapport HTML structuré.

## Démonstration

▶️ **[Voir la vidéo de démonstration](screenshots/M%C3%A9ridian%20%E2%80%94%20Clinical%20Triage%20-%20demo.mp4)**

<video src="screenshots/M%C3%A9ridian%20%E2%80%94%20Clinical%20Triage%20-%20demo.mp4" controls width="100%"></video>

> Si la vidéo ne s'affiche pas directement, utilisez le lien ci-dessus pour la télécharger.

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

## Architecture des agents

Le système est implémenté comme un **graphe d'états LangGraph** (`med_agent/graph.py`). Tous les nœuds partagent un état typé unique (`AgentState`, un `TypedDict`) qui transporte l'historique de la conversation, les paires question/réponse, la synthèse, le plan de soins, les notes du médecin et le HTML final. Chaque nœud renvoie un dictionnaire partiel que LangGraph fusionne dans l'état ; le champ `messages` utilise le reducer `add_messages` pour accumuler l'historique.

### Le superviseur

Le nœud `supervisor` est le point de routage central : après chaque agent, le flux y revient. Il interroge le LLM avec un résumé de l'état courant (présence ou non de la synthèse, des soins, des notes médecin, du rapport) et attend une décision JSON `{"next_agent": ..., "reasoning": ...}`. Si la réponse du LLM ne peut être parsée, un **routage déterministe de secours** (`_deterministic_route`) prend le relais en suivant simplement l'ordre des étapes manquantes. Cela rend le workflow robuste même avec des modèles locaux peu fiables sur le format de sortie.

### L'agent diagnostique

L'entretien est découpé en **deux nœuds distincts** pour rester compatible avec les interruptions :

- `generate_question` : appelle le LLM avec tout l'historique des Q/R et produit la question suivante (stockée dans `current_question`).
- `collect_answer` : déclenche `interrupt(question)` pour suspendre le graphe, puis — à la reprise — enregistre la paire Q/R et incrémente `question_count`.

Cette séparation est volontaire : si l'appel LLM et l'`interrupt()` cohabitaient dans un même nœud, LangGraph ré-exécuterait le nœud depuis le début à la reprise, régénérant une question différente de celle affichée. En isolant l'`interrupt()` dans un nœud idempotent, la question reste stable.

Une **arête conditionnelle** (`_diagnostic_route`) reboucle vers `generate_question` tant que `question_count < 5`, puis bascule vers `synthesize` → `recommend_care`.

### Revue médecin (human-in-the-loop)

`physician_review` utilise également `interrupt()` pour présenter la synthèse et le plan de soins au médecin. Saisir `APPROVED` met `physician_approved = True` ; toute autre saisie est conservée comme note clinique. Les deux points d'interruption suivent le pattern `interrupt()` / `Command(resume=...)` de LangGraph (≥ 0.2).

### Agent de rapport & serveur MCP

`report_agent` lance `mcp_server/report_server.py` comme **sous-processus via le transport stdio MCP** (`stdio_client`), ouvre une `ClientSession`, et appelle l'outil `generate_html_report`. Le serveur est un **FastMCP** autonome exposant un seul outil qui assemble le document HTML (table des Q/R, synthèse, soins, section revue médecin, badge d'urgence). Il peut aussi être lancé seul pour les tests.

### Persistance & interruptions

Le graphe est compilé avec un **`MemorySaver`** (checkpointer en mémoire), indexé par `thread_id`. Chaque interruption sauvegarde l'état complet ; l'API ou la CLI inspecte `graph.get_state(config).tasks[*].interrupts` après chaque `invoke` pour détecter quel nœud attend une saisie (`collect_answer` ou `physician_review`) et reprend via `Command(resume=...)`.

### Fournisseur LLM

Le modèle est résolu paresseusement (`_get_llm`, mis en cache via `lru_cache`) selon `INFERENCE_PROVIDER` : `ChatOllama` (par défaut) ou `ChatAnthropic`. Tous les nœuds partagent la même instance.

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
