#!/usr/bin/env python3
"""Make llama.cpp's converter quantize huge tables in slices (for q8_0 on small machines).

    python3 patch_low_memory.py ~/llama.cpp
"""
import sys
from pathlib import Path

ANCHOR = "            # convert any unsupported data types to float32\n"
MARK = "# low-memory slicing"
BLOCK = '''            # low-memory slicing
            if (self.ftype == gguf.LlamaFileType.MOSTLY_Q8_0 and len(data_torch.shape) == 2
                    and data_torch.shape[0] * data_torch.shape[1] > int(os.environ.get("SLICE_ABOVE", 300_000_000))):
                import tempfile
                [(big_name, _)] = list(self.modify_tensors(data_torch, name, None))
                source = LazyTorchTensor.to_eager(data_torch)  # still backed by the file on disk
                rows, cols = source.shape
                scratch = tempfile.NamedTemporaryFile(dir=".", suffix=".slices")
                packed = np.memmap(scratch.name, dtype=np.uint8, mode="w+", shape=(rows, cols // 32 * 34))
                for start in range(0, rows, 4096):
                    chunk = source[start:start + 4096].to(torch.float32).numpy()
                    packed[start:start + 4096] = gguf.quants.quantize(chunk, gguf.GGMLQuantizationType.Q8_0)
                packed.flush()
                self._scratch = getattr(self, "_scratch", []) + [scratch]
                logger.info(f"{big_name}: quantized in slices, {rows} rows")
                self.gguf_writer.add_tensor(big_name, packed, raw_dtype=gguf.GGMLQuantizationType.Q8_0)
                continue

'''


def main():
    path = Path(sys.argv[1]).expanduser() / "conversion" / "base.py"
    source = path.read_text()
    if MARK in source:
        print("already patched")
        return
    if source.count(ANCHOR) != 1:
        sys.exit("converter code differs from expected; not patched")
    if "\nimport os\n" not in source:
        sys.exit("converter does not import os; not patched")
    path.write_text(source.replace(ANCHOR, BLOCK + ANCHOR))
    print("patched", path)


if __name__ == "__main__":
    main()
