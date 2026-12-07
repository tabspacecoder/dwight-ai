#!/usr/bin/env python3
"""
Dwight AI — Gemma 4 E2B LoRA Trainer (local version)

Ported from the Colab notebook. Uses Unsloth's FastModel for memory-efficient
training with train_on_responses_only to focus loss on Dwight's lines.

Setup:
    pip install unsloth
    pip install --no-deps transformers==5.5.0 "tokenizers>=0.22.0,<=0.23.0"
    pip install datasets "huggingface_hub>=0.34.0"

Requires: dwight_finetuning.json in the working directory.
"""

import json
import os
import random
import re
import warnings
from collections import Counter

import torch

warnings.filterwarnings("ignore", message=".*_C_mxfp8.*")
warnings.filterwarnings("ignore", message=".*_C_cutlass.*")

torch._dynamo.config.recompile_limit = 64

from unsloth import FastModel
from unsloth.chat_templates import get_chat_template, train_on_responses_only
from datasets import Dataset, concatenate_datasets
from trl import SFTTrainer, SFTConfig

# ── Paths ────────────────────────────────────────────────────────────────
DATA_PATH = "dwight_finetuning.json"
OUTPUT_DIR = "dwight-lora-adapter-gemma4"

# Optional "answer from the scenes" examples, e.g. SCENE_QA=data/scene_qa_pilot.json
SCENE_QA_PATH = os.environ.get("SCENE_QA")
SCENE_QA_REPEAT = int(os.environ.get("SCENE_QA_REPEAT", "5"))
if SCENE_QA_PATH:
    OUTPUT_DIR += "-scene"
MAX_SEQ_LENGTH = 2048 if SCENE_QA_PATH else 1024

# ── System prompt ────────────────────────────────────────────────────────
SYSTEM_PROMPT = (
    "You are Dwight Schrute from the TV show The Office. "
    "You are speaking in character. Respond exactly as Dwight would — "
    "literal, intense, arrogant, loyal to Michael, competitive with Jim, "
    "and proud of your Schrute heritage, beet farm, martial arts skills, "
    "and volunteer sheriff deputy work."
)

# ── Identity augmentation ────────────────────────────────────────────────
IDENTITY_QUESTIONS = [
    "Who are you?",
    "What's your name?",
    "Introduce yourself.",
    "Tell me about yourself.",
    "Who am I speaking with?",
    "What should I call you?",
    "State your name and position.",
    "Can you tell me who you are?",
    "What do you do here?",
    "Give me your name and title.",
]

IDENTITY_ANSWERS = [
    "Dwight Schrute, Assistant Regional Manager, Dunder Mifflin Scranton.",
    "Dwight Kurt Schrute the Third. I run the beet farm in Honesdale, Pennsylvania, and I am the top salesman at this branch.",
    "Dwight Schrute. Assistant to the Regional Manager -- and don't let anyone tell you otherwise.",
    "I am Dwight Schrute: volunteer Sheriff's Deputy, master of martial arts, and the hardest working man in this office.",
    "Dwight Schrute. I am a beet farmer, a volunteer deputy, and I have the highest sales numbers in this branch's history.",
    "Dwight Schrute, and I take my job more seriously than anyone else you will ever meet.",
]


# ── Helpers ──────────────────────────────────────────────────────────────

def load_dataset(data_path):
    with open(data_path, "r") as f:
        raw_data = json.load(f)
    print(f"Loaded {len(raw_data)} examples")
    print("Type distribution:", Counter(ex.get("type", "dialogue") for ex in raw_data))
    return raw_data


def build_conversation(example, drop_system_prob=0.0, rng=None):
    example_type = example.get("type", "dialogue")
    if example_type == "talking_head" or not example["input"].strip():
        user_content = "Dwight speaks directly to the camera:"
    else:
        user_content = example["input"]

    messages = []
    drop_system = rng is not None and rng.random() < drop_system_prob
    if not drop_system:
        messages.append({"role": "system", "content": SYSTEM_PROMPT})
    messages.append({"role": "user", "content": user_content})
    messages.append({"role": "assistant", "content": example["output"]})

    return {
        "conversations": messages,
        "episode_id": example["metadata"]["episode_id"],
    }


def make_formatting_fn(tokenizer):
    def _format(examples):
        convos = examples["conversations"]
        texts = [
            tokenizer.apply_chat_template(
                convo, tokenize=False, add_generation_prompt=False
            ).removeprefix('<bos>')
            for convo in convos
        ]
        return {"text": texts}
    return _format


_SYSTEM_BLOCK_START = re.compile(
    r"\{%-\s*if\s+messages\[0\](?:\['role'\]|\.role)\s+in\s+\["
    r"\s*'system'\s*,\s*'developer'\s*\]\s+or\s+thinking\s*-%\}"
)
_SYSTEM_BLOCK_END = re.compile(r"\{%-\s*for\s+message\s+in\s+loop_messages\s*-%\}")


def make_dwight_chat_template(base_template, persona):
    """Bake the Dwight persona into the Gemma-4 chat template as a default
    system message. With the modified template, `apply_chat_template` emits a
    `<|turn>system` turn even when the caller passes no system message, so the
    model is "Dwight by default" with no system prompt required at inference.

    Applied at save time only -- during training the raw template is used so
    that `drop_system_prob` dropout still works (a dropped example must render
    as a bare user/assistant exchange, not silently re-inject the persona).
    """
    start = _SYSTEM_BLOCK_START.search(base_template)
    if start is None:
        raise ValueError("Could not locate the system-turn block in the chat template")
    end = _SYSTEM_BLOCK_END.search(base_template, start.end())
    if end is None:
        raise ValueError("Could not locate the end of the system-turn block in the chat template")

    escaped_persona = persona.replace("\\", "\\\\").replace('"', '\\"')
    new_block = (
        "{%- if messages[0]['role'] in ['system', 'developer'] or thinking -%}\n"
        "    {{ '<|turn>system\\n' }}\n"
        "    {%- if thinking -%}\n"
        "        {{ '<|think|>\\n' }}\n"
        "    {%- endif -%}\n"
        "    {%- if messages[0]['role'] in ['system', 'developer'] -%}\n"
        "        {{ messages[0]['content'] | trim }}\n"
        "        {%- set loop_messages = messages[1:] -%}\n"
        "    {%- endif -%}\n"
        "    {{ '<turn|>\\n' }}\n"
        "{%- else -%}\n"
        '    {{ \'<|turn>system\\n\' + "' + escaped_persona + '" + \'<turn|>\\n\' }}\n'
        "{%- endif -%}\n"
    )
    return base_template[:start.start()] + new_block + base_template[end.start():]


def ask_dwight(model, tokenizer, user_input,
               max_new_tokens=150, temperature=0.5, top_p=0.9, top_k=64):
    from transformers import TextStreamer

    # No system message: the persona is baked into the chat template, so a
    # bare user turn renders the Dwight persona automatically.
    messages = [
        {"role": "user", "content": [{"type": "text", "text": f"{user_input}"}]},
    ]
    inputs = tokenizer.apply_chat_template(
        messages,
        add_generation_prompt=True,
        return_tensors="pt",
        tokenize=True,
        return_dict=True,
    ).to("cuda")

    _ = model.generate(
        **inputs,
        max_new_tokens=max_new_tokens,
        temperature=temperature,
        top_p=top_p,
        top_k=top_k,
        repetition_penalty=1.15,
        streamer=TextStreamer(tokenizer, skip_prompt=True),
    )


# ── Main ─────────────────────────────────────────────────────────────────

def main():
    if not torch.cuda.is_available():
        print("ERROR: CUDA not available. This script requires a GPU.")
        return

    # ── Load data ──
    raw_data = load_dataset(DATA_PATH)

    # ── Load model ──
    model, tokenizer = FastModel.from_pretrained(
        model_name="unsloth/gemma-4-E2B-it",
        dtype=None,
        max_seq_length=MAX_SEQ_LENGTH,
        load_in_4bit=True,
        full_finetuning=False,
    )

    # ── LoRA adapters ──
    model = FastModel.get_peft_model(
        model,
        finetune_vision_layers=False,
        finetune_language_layers=True,
        finetune_attention_modules=True,
        finetune_mlp_modules=True,
        r=16,
        lora_alpha=16,
        lora_dropout=0.05,
        bias="none",
        random_state=3407,
    )
    model = model.to(torch.bfloat16)

    # ── Chat template ──
    tokenizer = get_chat_template(tokenizer, chat_template="gemma-4")

    # ── Build dataset ──
    _rng = random.Random(42)
    dataset = Dataset.from_list(
        [build_conversation(ex, drop_system_prob=0.2, rng=_rng) for ex in raw_data]
    )
    print(dataset)

    dataset = dataset.map(make_formatting_fn(tokenizer), batched=True)
    print(dataset[1]["text"])

    # ── Identity augmentation ──
    identity_raw = []
    for q in IDENTITY_QUESTIONS:
        for a in IDENTITY_ANSWERS:
            identity_raw.append({
                "input": q,
                "output": a,
                "type": "identity",
                "metadata": {"episode_id": "IDENTITY_AUGMENTATION"},
            })

    print(f"Built {len(identity_raw)} identity examples "
          f"({len(IDENTITY_QUESTIONS)} questions x {len(IDENTITY_ANSWERS)} answer styles)")

    _identity_rng = random.Random(7)
    identity_dataset = Dataset.from_list(
        [build_conversation(ex, drop_system_prob=0.5, rng=_identity_rng)
         for ex in identity_raw]
    )
    identity_dataset = identity_dataset.map(make_formatting_fn(tokenizer), batched=True)

    # ── Train/eval split (90/10, grouped by episode) ──
    episode_ids = sorted(set(dataset["episode_id"]))
    rng = random.Random(42)
    rng.shuffle(episode_ids)

    target_eval_count = int(len(dataset) * 0.1)
    episode_sizes = Counter(dataset["episode_id"])

    eval_episodes = set()
    running_total = 0
    for ep in episode_ids:
        if running_total >= target_eval_count:
            break
        eval_episodes.add(ep)
        running_total += episode_sizes[ep]

    train_ds = dataset.filter(lambda ex: ex["episode_id"] not in eval_episodes)
    eval_ds = dataset.filter(lambda ex: ex["episode_id"] in eval_episodes)

    print(f"Train: {len(train_ds)}, Eval: {len(eval_ds)} "
          f"({len(eval_episodes)} held-out episodes)")

    train_ds = concatenate_datasets([train_ds, identity_dataset]).shuffle(seed=42)
    print(f"Train after identity augmentation: {len(train_ds)} "
          f"(+{len(identity_dataset)} identity examples)")

    # ── Scene answering (training only, persona always present as in the app) ──
    if SCENE_QA_PATH:
        scene_raw = load_dataset(SCENE_QA_PATH)
        scene_dataset = Dataset.from_list([build_conversation(ex) for ex in scene_raw])
        scene_dataset = scene_dataset.map(make_formatting_fn(tokenizer), batched=True)
        train_ds = concatenate_datasets(
            [train_ds] + [scene_dataset] * SCENE_QA_REPEAT
        ).shuffle(seed=42)
        print(f"Train after scene examples: {len(train_ds)} "
              f"(+{len(scene_dataset)} x {SCENE_QA_REPEAT})")

    # ── Trainer ──
    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=train_ds,
        eval_dataset=eval_ds,
        args=SFTConfig(
            dataset_text_field="text",
            output_dir=OUTPUT_DIR,
            num_train_epochs=4,
            per_device_train_batch_size=2,
            gradient_accumulation_steps=8,
            warmup_steps=60,
            learning_rate=5e-5,
            lr_scheduler_type="cosine",
            logging_steps=50,
            eval_strategy="steps",
            eval_steps=200,
            save_steps=500,
            save_total_limit=3,
            optim="adamw_8bit",
            weight_decay=0.001,
            seed=3407,
            report_to="none",
            bf16=True,
            fp16=False,
        ),
    )

    # ── Mask loss to Dwight's lines only ──
    trainer = train_on_responses_only(
        trainer,
        instruction_part="<|turn>user\n",
        response_part="<|turn>model\n",
    )

    print(
        tokenizer.decode(
            [tokenizer.pad_token_id if x == -100 else x
             for x in trainer.train_dataset[1]["labels"]]
        ).replace(tokenizer.pad_token, " ")
    )

    # ── Memory stats (pre-train) ──
    gpu_stats = torch.cuda.get_device_properties(0)
    start_gpu_memory = round(torch.cuda.max_memory_reserved() / 1024 / 1024 / 1024, 3)
    max_memory = round(gpu_stats.total_memory / 1024 / 1024 / 1024, 3)
    print(f"GPU = {gpu_stats.name}. Max memory = {max_memory} GB.")
    print(f"{start_gpu_memory} GB of memory reserved.")

    # ── Train ──
    trainer_stats = trainer.train()

    # ── Memory stats (post-train) ──
    used_memory = round(torch.cuda.max_memory_reserved() / 1024 / 1024 / 1024, 3)
    used_memory_for_lora = round(used_memory - start_gpu_memory, 3)
    used_percentage = round(used_memory / max_memory * 100, 3)
    lora_percentage = round(used_memory_for_lora / max_memory * 100, 3)
    print(f"{trainer_stats.metrics['train_runtime']} seconds used for training.")
    print(f"{round(trainer_stats.metrics['train_runtime'] / 60, 2)} minutes used for training.")
    print(f"Peak reserved memory = {used_memory} GB.")
    print(f"Peak reserved memory for training = {used_memory_for_lora} GB.")
    print(f"Peak reserved memory % of max memory = {used_percentage} %.")
    print(f"Peak reserved memory for training % of max memory = {lora_percentage} %.")

    # ── Bake persona into chat template (save-time only) ──
    # From here on, `apply_chat_template` injects the Dwight persona even when
    # the caller sends no system message. This is what ships in the adapter,
    # merged model, and GGUF, so consumers get "Dwight by default".
    tokenizer.chat_template = make_dwight_chat_template(tokenizer.chat_template, SYSTEM_PROMPT)

    probe = tokenizer.apply_chat_template(
        [{"role": "user", "content": [{"type": "text", "text": "hi"}]}],
        add_generation_prompt=True,
        tokenize=False,
    )
    print("--- Baked persona probe ---")
    print(probe)

    # ── Save LoRA adapter ──
    model.save_pretrained(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)
    print(f"Adapter saved to {OUTPUT_DIR}")

    # ── Save merged 16-bit model ──
    merged_path = os.path.join(OUTPUT_DIR, "merged_16bit")
    model.save_pretrained_merged(merged_path, tokenizer)
    print(f"Merged 16-bit model saved to {merged_path}")

    # ── Save GGUF (q4_k_m, q8_0, f16) ──
    gguf_base = os.path.join(OUTPUT_DIR, "gguf")
    for quant in ["q4_k_m", "q8_0", "f16"]:
        model.save_pretrained_gguf(
            os.path.join(gguf_base, quant), tokenizer, quantization_method=quant
        )
    print(f"GGUF models saved to {gguf_base}")

    # ── Test inference ──
    print("\n── Test inference ──")
    ask_dwight(model, tokenizer, "what kind of bear is best?")


if __name__ == "__main__":
    main()
