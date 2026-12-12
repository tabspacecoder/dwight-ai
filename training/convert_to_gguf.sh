#!/bin/bash
# Convert the merged model to a q8_0 GGUF with llama.cpp's converter (no build needed).
set -euo pipefail

MODEL_DIR="${1:-dwight-lora-adapter-gemma4-scene/merged_16bit}"
OUT_DIR="$(dirname "$MODEL_DIR")/gguf"
OUT_FILE="$OUT_DIR/dwight-scene.Q8_0.gguf"

[ -f "$MODEL_DIR/config.json" ] || { echo "No model found in $MODEL_DIR"; exit 1; }
[ -d "$HOME/llama.cpp" ] || git clone --depth 1 https://github.com/ggml-org/llama.cpp "$HOME/llama.cpp"
python3 -c "import sentencepiece, google.protobuf" 2>/dev/null || pip install sentencepiece protobuf

mkdir -p "$OUT_DIR"
PYTHONPATH="$HOME/llama.cpp/gguf-py${PYTHONPATH:+:$PYTHONPATH}" python3 "$HOME/llama.cpp/convert_hf_to_gguf.py" \
    "$MODEL_DIR" --outtype q8_0 --outfile "$OUT_FILE"
ls -lh "$OUT_FILE"

if grep -rqs "You are Dwight Schrute" "$MODEL_DIR"/chat_template.jinja "$MODEL_DIR"/tokenizer_config.json; then
    echo "Persona is in the chat template."
else
    echo "WARNING: persona not found in the chat template."
fi
