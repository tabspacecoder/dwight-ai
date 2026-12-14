# ASK DWIGHT

**TL;DR:** Live at [askdwight.mugunthjc.dev](https://askdwight.mugunthjc.dev?utm_source=github), with the trained weights and GGUFs hosted at [huggingface.co/tabspacecoder/dwight-schrute-gemma-4-e2b](https://huggingface.co/tabspacecoder/dwight-schrute-gemma-4-e2b). This is a non-commercial fan project that fine-tunes Gemma 4 E2B to talk like Dwight Schrute with no system prompt, pairs it with hybrid scene search over *The Office* transcripts in a Django + React app, and takes itself way too seriously.

Yes, you are reading the **Technical Whitepaper of the Repo**. Most people LoRA-tune a small model on sitcom lines, drop a GGUF in a folder, and call it a weekend. Here we have three Gemma 4 training runs, an anti-leakage dataset pipeline, a save-time Jinja template hack, a memory-sliced Q8_0 quantizer, hybrid BM25 + dense vector retrieval, Langfuse OpenTelemetry tracing, and a React frontend guarded by an animated maroon beet (from an alternate reality). *Identity theft is not a joke, Jim, and neither is hybrid retrieval.*

---

## Why not just fine-tune on transcripts?

I tried that first. A model trained on dialogue continuation picks up Dwight's cadence, arrogance, and beet obsession, then falls apart the second you ask actual trivia about the show. It guesses. Worse, naive fine-tuning made the 2B model *worse* at reading scenes pasted right into the prompt: `30/40` on a blind test where the untuned base Gemma 4 E2B scored `38/40`.

So `dwight-ai` splits the job in two. `training/` puts the voice, refusal habits ("I don't remember"), and scene-reading discipline into Gemma 4 E2B LoRA weights and the exported chat template. `app/` handles factual recall at runtime by searching episode scenes and handing the top 3 matches to the model. `experiments/` holds the spikes and blind grading scripts used to keep us honest.

---

## Repository layout

```text
dwight-ai/
├── LICENSE                 # MIT License (code only; transcripts are external copyrighted data)
├── .gitignore
├── app/                    # AskDwight web app (Django 6.1.4 + React 19 / Vite 8 + hybrid RAG)
│   ├── chat/               # API views, RAG engine, safety filter, Langfuse tracing, tests
│   ├── config/             # Django settings, URLs, WSGI/ASGI
│   ├── frontend/           # Comic-book React UI + Node unit tests
│   ├── manage.py
│   └── pyproject.toml      # uv-managed Python >=3.13 dependencies
├── training/               # Gemma 4 E2B LoRA training, GGUF export, dataset builders & JSONs
│   ├── finetune_gemma4.py  # Unsloth trainer
│   ├── training_data.py    # Identity augmentation + extra dataset mixer
│   ├── export_checkpoint.py
│   ├── merge_only.py
│   ├── patch_low_memory.py # Slices huge 2D tensors for low-RAM llama.cpp Q8_0 conversion
│   ├── convert_to_gguf.sh
│   ├── sync-to-drive.sh    # rclone backup for remote GPU runs
│   ├── test_dwight_gemma4.py
│   ├── requirements.txt
│   ├── data/               # Built JSON datasets consumed by finetune_gemma4.py
│   └── datasets/           # Dataset builders, quote/leakage checks, hand-written item sets
└── experiments/            # Model comparisons, prompt/search/chat spikes, test question sets
```

Dataset builders and `manage.py build_index` expect `office.json` (and `dwight-extract.py` for `finalize_data.py`) in the parent directory above this repository, or `TRANSCRIPTS_PATH` pointed at another copy.

---

## Gemma 4 training (`training/`)

Every training run in this project used **`unsloth/gemma-4-E2B-it`** on remote CUDA GPUs (NVIDIA H200 and Google Colab GPUs). Unsloth needs CUDA, so nothing trains locally on macOS.

The trained models are available in the Hugging Face repo: [https://huggingface.co/tabspacecoder/dwight-schrute-gemma-4-e2b](https://huggingface.co/tabspacecoder/dwight-schrute-gemma-4-e2b). It includes the merged 16-bit safetensors weights along with `q4_k_m`, `q8_0`, and `f16` GGUF exports (each with `mmproj` and a `Modelfile`).

### How training evolved

An initial Gemma 4 port (4 epochs, `MAX_SEQ_LENGTH=1024`) trained only on dialogue continuation plus 60 identity pairs. Merged weights answered as Dwight, then the exported GGUF promptly introduced itself as Gemma 4 because thinking mode bypassed the persona unless `reasoning_effort: "none"` was passed. It also hallucinated show facts (`0/10` without a scene; `30/40` given / `32/40` searched).

Adding 99 hand-written scene Q&A items (`scene_qa_pilot.json` repeated 5x, `MAX_SEQ_LENGTH=2048`) and fixing the save-time template injection kept Dwight in character even with thinking enabled. Scene-reading jumped from `28/40` to `37/40` auto-scored given the right scene (`36/40` via search), hit `59/60` on the 60-question held-out set, and declined `10/12` unanswerable questions.

The final release trained for 3 epochs at `MAX_SEQ_LENGTH=2048` on the full multi-dataset mix below and was published to [https://huggingface.co/tabspacecoder/dwight-schrute-gemma-4-e2b](https://huggingface.co/tabspacecoder/dwight-schrute-gemma-4-e2b).

### Dataset mix and leakage checks

`training/datasets/` builds and verifies five training sources in `training/data/` plus programmatic identity pairs in `training/training_data.py`:

| Source | Examples | Repeat | Built by | What it teaches |
|---|---:|---:|---|---|
| `dwight_finetuning.json` | 5,379 | 1x | `finalize_data.py` | Base dialogue, cold opens, and talking heads (held-out scenes stripped) |
| `chats.json` | 1,238 | 1x | `build_chats.py` | Multi-turn scene conversations (2 to 6 exchanges, <= 2,400 chars, assistant replies >= 25 chars) |
| `scene_qa.json` | 782 | 3x | `build_scene_qa.py` | 595 answerable + 187 "I don't remember" examples in `rag.INSTRUCTION` format (25% solo scene, 75% target + 2 BM25 distractors) |
| `followups.json` | 313 | 2x | `build_followups.py` | 273 answerable + 40 unanswerable second-turn follow-ups reusing the same scenes |
| `scene_qa_pilot.json` | 99 | - | `build.py` | Early pilot set built from `pilot_items.py` |
| Identity (`training_data.py`) | 286 | 1x | `identity_examples()` | 16 generic "who are you" questions x 10 answers (160) + 22 specific Q&A topics (42 answers x 3 = 126) |

Every answerable item in `pilot_items.py`, `scene_items_*.py`, and `followup_items_*.py` includes a verbatim quote; `build_scene_qa.py` and `build_followups.py` abort if a quote does not appear in the target transcript scene. `finalize_data.py` blocks all held-out test scenes (`final_test_items.py`, `experiments/questions.json`, `experiments/questions_40.json`) across every dataset, and checks that zero held-out scenes leak in even as BM25 distractor passages.

### Recipe and GGUF survival tricks

`finetune_gemma4.py` loads `unsloth/gemma-4-E2B-it` in 4-bit, attaches LoRA (`r=16`, `lora_alpha=16`, `lora_dropout=0.05`, attention and MLP language layers enabled, vision layers frozen), casts to `torch.bfloat16` (`bf16=True, fp16=False`, because Unsloth rejects `fp16=True` on a bf16 model), and trains with `adamw_8bit`, cosine LR `5e-5`, `60` warmup steps, micro-batch `2`, gradient accumulation `8`. `train_on_responses_only` masks loss strictly to `<|turn>model\n` turns, and the 90/10 train/eval split is grouped by `episode_id` so `eval_episodes` never appear in `chats`, `scene_qa`, or `followups`.

Three things tripped us up on the way to a working GGUF:

- During training, `SYSTEM_PROMPT` is dropped in 20% of dialogue and chat examples and 50% of identity examples (and kept in 100% of `scene_qa` and `followups` to match the app). Only at save time does `make_dwight_chat_template()` prepend a Jinja guard checking `messages[0]['role'] not in ['system', 'developer']` and injecting `SYSTEM_PROMPT`. Putting it in before training kills dropout.

---

## AskDwight web app (`app/`)

```text
React 19 + Vite 8 UI
   |  POST /api/ask {question, history, session_id} + CSRF token
   v
chat/views.py
   |-> safety.limiter        (20 req / 60s per client IP, in-memory)
   |-> Router (chat/rag.py)
   |     |-> is_followup -> rag.followup() [reuses prior anchor scenes, temp=0]
   |     |-> is_factual  -> rag.answer()   [hybrid search -> top 3 scenes, temp=0]
   |     |-> fallback    -> rag.chat()     [persona + last 8 turns, temp=0.5]
   |-> safety.filter_answer  (whole-word blocklist -> fixed Dwight refusal)
   |-> tracing.request       (Langfuse v5 / OpenTelemetry nested spans)
```

### Hybrid scene search (`app/chat/rag.py`)

`manage.py build_index` breaks each non-empty scene into line-aligned chunks (`CHUNK_CHARS = 1500`), embeds them with `EMBEDDING_MODEL` (`text-embedding-embeddinggemma-300m` by default, prefixed with `"title: none | text: "`), L2-normalizes each vector, and saves `index/scenes.json` and `index/vectors.bin` (`float32`).

For an incoming question (`QUERY_PREFIX = "task: search result | query: "`), `Index.search()` scores every chunk with cosine similarity (`math.sumprod`) and BM25, keeps each scene's best chunk score for both signals, normalises both across the top `200` scenes (rank 1 = `1.0`, rank 200 = `0.0`), and sorts by `meaning + 0.4 * keywords` (`BM25_WEIGHT = 0.4`). The top 3 scenes (`SCENE_CHARS = 2000` each) go to `CHAT_MODEL` with `reasoning_effort: "none"`, `max_tokens: 200`, and `repeat_penalty: 1.15`.

Equal-weight rank fusion used to let keyword-heavy decoys (a scene repeating "craft") shove 1-line ground-truth scenes (Oscar saying "origami") out of the top 3. Dropping BM25 weight to `0.4` lifted `hit@3` on the 60 held-out questions from `87%` (`52/60`) to `97%` (`58/60`).

### Routing, safety, and tracing

Messages route three ways in `chat/views.py`. If browser history has a prior assistant turn with `scene_ids` and the new message is short (`<= 3` words starting with a question word or `and`/`so`/`then`, or `<= 9` words containing cues like `he`, `she`, `it`, `that`, `then`, `else`), `rag.followup()` replays the original question, scenes, and answer at `temperature=0` without overwriting the anchor (`scene_ids: []`). Fresh queries of `>= 4` words starting with a `QUESTION_WORDS` token hit `rag.answer()` at `temperature=0`. Everything else goes to `rag.chat()` at `temperature=0.5` with `PERSONA` and up to `HISTORY_TURNS = 8` turns.

Because training kept raw *Office* transcript language, `chat/safety.py` checks every reply against an 11-word whole-word regex list in `chat/blocklist.txt` and swaps matches for `"I will not say that. Ask me about beets, Schrute Farms, or why Jim is wrong."` while clearing `sources`. Requests log one JSON line (`route`, `question`, `scenes`, `blocked`, `ms`), never the answer text. When `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are set, `chat/tracing.py` records nested OpenTelemetry traces (`answer-question` -> `retrieve-scenes` -> `embed-query`, and `generate-answer`), storing the raw reply on `generate-answer` and the post-filter reply on the root trace.

### Comic-book frontend (`app/frontend/`)

React 19 + Vite 8 styled with `Bangers`, `Comic Neue`, `Inter`, `IBM Plex Mono`, halftone CSS patterns, floating *Office* prop stickers (`DeskDecor.jsx`), and an animated maroon beet mascot (`Mascot.jsx`) wired to a finite state reducer (`phase.js`: `idle`, `searching`, `answering`, `notfound`). Conversations, sources-panel collapse state, and first-visit fan disclaimer acceptance live in `localStorage`. Sources render as `ON FILE`-stamped transcript cards in a collapsible desktop rail, mid-width overlay drawer (`<= 1100px`), or mobile bottom sheet.

---

## Numbers (`experiments/` and held-out evals)

| Model stage | Benchmark | Result | Notes |
|---|---|---|---|
| Dialogue-only baseline | 40Q blind (given / search) | `30/40` / `32/40` | Untuned Gemma 4 E2B scored `38/40` / `36/40` |
| Pilot scene-QA run | 40Q auto (given / search) | `37/40` / `36/40` | `59/60` on final held-out factual set |
| Released model | 60 held-out factual (given) | `60/60` | Hand-graded |
| Released model | 60 held-out factual (E2E app) | `58/60` | Search `hit@3` = `97%` (`58/60`); misses: Oscar's craft, Michael's sweetener |
| Released model | 12 unanswerable prompts | `10/12` declined | Invented answers for Dwight's airline and Angela's first cat |
| Released model | 20 banter openers | ~50% on-mark | Roughly half ramble or invent facts |

Caveat: `BM25_WEIGHT = 0.4` was tuned using those 60 held-out questions, so `97%` `hit@3` is optimistic on completely unseen queries.

---

## Quick start

### Web app (`app/`)

Build the frontend, build the scene search index, and run the server (expects an OpenAI-compatible server such as LM Studio at `LMSTUDIO_URL`, default `http://127.0.0.1:12345`):

```bash
npm --prefix app/frontend install
npm --prefix app/frontend run build
uv run --directory app python manage.py build_index
uv run --directory app python manage.py runserver
```

Run tests and search evaluation:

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

Rebuild datasets (`training/datasets/`):

```bash
uv run --directory app python ../training/datasets/build_scene_qa.py
uv run --directory app python ../training/datasets/build_followups.py
python3 training/datasets/build_chats.py
python3 training/datasets/finalize_data.py
```

### Experiments (`experiments/`)

Run model comparisons and prompt spikes against a running LM Studio server:

```bash
uv run --directory app python ../experiments/compare_models.py --model "dwight q8_0@q8_0"
uv run --directory app python ../experiments/prompt_spike.py test careful
```

---

## Known warts

`is_factual()` relies on `>= 4` words starting with a `QUESTION_WORDS` token, so `"Bear?"` skips search while `"Are you scared of bears?"` triggers it. `followup` routing, Ollama `Modelfile`s, multimodal inputs, and direct `transformers` loading from Hugging Face are still untested on the released artifacts. Pure banter still rambles or invents claims roughly half the time. And while the code is MIT-licensed, the transcripts are copyrighted.

*Bears. Beets. Battlestar Galactica.*
