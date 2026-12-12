#!/usr/bin/env python3
"""Ask the trained Dwight model a question from the CLI.

Loads the merged 16-bit model from the output folder and streams an answer.
No system prompt is passed: the persona is baked into the tokenizer's chat
template, so a bare user message renders the Dwight persona automatically.

Usage:
    python3 test_dwight_gemma4.py "what kind of bear is best?"
    python3 test_dwight_gemma4.py "who are you" --temperature 0.7 --max-new-tokens 200
"""

import argparse
import warnings

warnings.filterwarnings("ignore", message=".*_C_mxfp8.*")
warnings.filterwarnings("ignore", message=".*_C_cutlass.*")

import torch
from transformers import TextStreamer

DEFAULT_MODEL = "dwight-lora-adapter-gemma4/merged_16bit"


def main():
    parser = argparse.ArgumentParser(description="Ask the trained Dwight model a question.")
    parser.add_argument("question", nargs="+", help="The question to ask Dwight.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Path to the model folder.")
    parser.add_argument("--max-new-tokens", type=int, default=150)
    parser.add_argument("--temperature", type=float, default=0.5)
    parser.add_argument("--top-p", type=float, default=0.9)
    parser.add_argument("--top-k", type=int, default=64)
    parser.add_argument(
        "--load-in-4bit",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Load the model in 4-bit (default: True). Use --no-load-in-4bit to disable.",
    )
    args = parser.parse_args()

    if not torch.cuda.is_available():
        print("ERROR: CUDA not available. This script requires a GPU.")
        return

    from unsloth import FastModel

    model, tokenizer = FastModel.from_pretrained(
        model_name=args.model,
        dtype=None,
        max_seq_length=1024,
        load_in_4bit=args.load_in_4bit,
        full_finetuning=False,
    )

    question = " ".join(args.question)
    messages = [{"role": "user", "content": [{"type": "text", "text": question}]}]

    inputs = tokenizer.apply_chat_template(
        messages,
        add_generation_prompt=True,
        return_tensors="pt",
        tokenize=True,
        return_dict=True,
    ).to("cuda")

    _ = model.generate(
        **inputs,
        max_new_tokens=args.max_new_tokens,
        temperature=args.temperature,
        top_p=args.top_p,
        top_k=args.top_k,
        repetition_penalty=1.15,
        streamer=TextStreamer(tokenizer, skip_prompt=True),
    )


if __name__ == "__main__":
    main()
