#!/usr/bin/env python3
"""Merge the final adapter into a 16-bit safetensors model with the persona baked in. No GGUF.

    python3 merge_only.py dwight-lora-adapter-gemma4-final
"""
import os
import sys

from finetune_gemma4 import SYSTEM_PROMPT, make_dwight_chat_template

from unsloth import FastModel
from unsloth.chat_templates import get_chat_template

adapter = sys.argv[1].rstrip("/")
model, tokenizer = FastModel.from_pretrained(
    model_name=adapter, dtype=None, max_seq_length=2048,
    load_in_4bit=True, full_finetuning=False,
)
tokenizer = get_chat_template(tokenizer, chat_template="gemma-4")
tokenizer.chat_template = make_dwight_chat_template(tokenizer.chat_template, SYSTEM_PROMPT)
probe = tokenizer.apply_chat_template(
    [{"role": "user", "content": [{"type": "text", "text": "hi"}]}],
    add_generation_prompt=True, tokenize=False,
)
assert SYSTEM_PROMPT in probe, "persona is missing from the rendered prompt"
print("Persona baked into the chat template", flush=True)
model.save_pretrained_merged(os.path.join(adapter, "merged_16bit"), tokenizer)
print("Merged model saved", flush=True)
