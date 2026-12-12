#!/usr/bin/env python3
"""Export a finished checkpoint (adapter, merged model, GGUF) without retraining.

    python3 export_checkpoint.py dwight-lora-adapter-gemma4-scene/checkpoint-1368
"""
import os
import sys

from finetune_gemma4 import SYSTEM_PROMPT, make_dwight_chat_template

from unsloth import FastModel
from unsloth.chat_templates import get_chat_template


def main():
    checkpoint = sys.argv[1].rstrip("/")
    output = os.path.dirname(checkpoint)

    model, tokenizer = FastModel.from_pretrained(
        model_name=checkpoint, dtype=None, max_seq_length=2048,
        load_in_4bit=True, full_finetuning=False,
    )
    tokenizer = get_chat_template(tokenizer, chat_template="gemma-4")

    model.save_pretrained(output)
    tokenizer.save_pretrained(output)
    print(f"Adapter saved to {output}", flush=True)

    tokenizer.chat_template = make_dwight_chat_template(tokenizer.chat_template, SYSTEM_PROMPT)
    tokenizer.save_pretrained(output)
    probe = tokenizer.apply_chat_template(
        [{"role": "user", "content": [{"type": "text", "text": "hi"}]}],
        add_generation_prompt=True, tokenize=False,
    )
    print(probe)
    assert SYSTEM_PROMPT in probe, "persona is missing from the rendered prompt"
    print("Persona baked into the chat template", flush=True)

    model.save_pretrained_merged(os.path.join(output, "merged_16bit"), tokenizer)
    print("Merged model saved", flush=True)

    model.save_pretrained_gguf(
        os.path.join(output, "gguf", "q8_0"), tokenizer, quantization_method="q8_0"
    )
    print("GGUF q8_0 saved", flush=True)


if __name__ == "__main__":
    main()
