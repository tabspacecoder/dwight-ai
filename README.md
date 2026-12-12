# dwight-ai

Non-commercial fan project fine-tuning Gemma 4 E2B to speak like Dwight Schrute from *The Office* and pairing it with scene retrieval in a Django + React web app.

## Repository Layout

- `app/` — Ask Dwight web application (Django API + React/Vite frontend + hybrid BM25/embedding scene RAG).
- `training/` — LoRA fine-tuning, GGUF export, dataset builders (`training/datasets/`), and JSON training datasets (`training/data/`).
- `experiments/` — Prompt, search, chat, and model-comparison evaluation spikes and question sets.

## Quick Start

### Web App (`app/`)

Build the frontend, build the scene search index, and run the server (expects an OpenAI-compatible server such as LM Studio at `LMSTUDIO_URL`, default `http://127.0.0.1:12345`):

```bash
npm --prefix app/frontend install
npm --prefix app/frontend run build
uv run --directory app python manage.py build_index
uv run --directory app python manage.py runserver
```

Run app tests and search evaluation:

```bash
uv run --directory app python manage.py test chat
npm --prefix app/frontend test
uv run --directory app python manage.py eval_search
```

### Training (`training/`)

GPU training requires CUDA (Unsloth). Run from `training/`:

```bash
cd training
python3 finetune_gemma4.py
python3 test_dwight_gemma4.py "what kind of bear is best?"
```

Dataset builders in `training/datasets/` expect `office.json` (and `dwight-extract.py` for `finalize_data.py`) in the parent directory above this repository, or `TRANSCRIPTS_PATH` set for the Django-backed builders:

```bash
uv run --directory app python ../training/datasets/build_scene_qa.py
uv run --directory app python ../training/datasets/build_followups.py
python3 training/datasets/build_chats.py
python3 training/datasets/finalize_data.py
```

### Experiments (`experiments/`)

Standalone spikes and model comparisons against a running LM Studio server:

```bash
uv run --directory app python ../experiments/compare_models.py --model "dwight q8_0@q8_0"
uv run --directory app python ../experiments/prompt_spike.py test careful
```
