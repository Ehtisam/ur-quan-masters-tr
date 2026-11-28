"""Translate UQM text files to Turkish with the Antigravity CLI (agy).

Usage:
    python cevir.py <source_root> <relative_path> [<relative_path> ...]

Example:
    python cevir.py orijinal base/comm/commander/commander.txt

Each file is split into chunks of whole tag blocks, every chunk is sent to
`agy -p` together with REHBER.md, and the answer is checked: tag lines must
be identical and every block must keep its line count. A chunk that fails
twice is kept in English and listed in hatalar.log.
"""

import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GUIDE = (ROOT / "REHBER.md").read_text(encoding="utf-8")
OUT_ROOT = ROOT / "tr"
LOG = ROOT / "ilerleme.log"
ERR_LOG = ROOT / "hatalar.log"
MAX_CHARS = 6000
TIMEOUT = 900


class QuotaError(Exception):
    pass


def log(path, text):
    with path.open("a", encoding="utf-8") as f:
        f.write(time.strftime("%H:%M:%S ") + text + "\n")
    print(text, flush=True)


def split_blocks(lines):
    """Return a list of blocks; a block is a list of lines starting at a tag."""
    blocks, current = [], []
    for line in lines:
        if line.startswith("#(") and current:
            blocks.append(current)
            current = []
        current.append(line)
    if current:
        blocks.append(current)
    return blocks


def make_chunks(blocks):
    chunks, current, size = [], [], 0
    for block in blocks:
        block_size = sum(len(l) + 1 for l in block)
        if current and size + block_size > MAX_CHARS:
            chunks.append(current)
            current, size = [], 0
        current.append(block)
        size += block_size
    if current:
        chunks.append(current)
    return chunks


def clean(answer):
    text = answer.replace("\r\n", "\n")
    text = re.sub(r"^\s*```[a-zA-Z]*\n", "", text)
    text = re.sub(r"\n```\s*$", "", text)
    # stray code-fence lines in the middle (Gemini adds them around indented text)
    return [l for l in text.strip("\n").split("\n") if not re.fullmatch(r"\s*```[a-zA-Z]*\s*", l)]


def check(orig_blocks, new_lines):
    new_blocks = split_blocks(new_lines)
    if len(new_blocks) != len(orig_blocks):
        return f"block count {len(new_blocks)} != {len(orig_blocks)}"
    for o, n in zip(orig_blocks, new_blocks):
        if o[0] != n[0] and o[0].startswith("#("):
            return f"tag changed: {o[0]!r} -> {n[0]!r}"
        o_text = [l for l in o[1:]]
        n_text = [l for l in n[1:]]
        # trailing empty lines of a block may get trimmed; compare non-empty count
        o_core = len("\n".join(o_text).rstrip("\n").split("\n"))
        n_core = len("\n".join(n_text).rstrip("\n").split("\n"))
        if o_core != n_core:
            return f"line count under {o[0]!r}: {n_core} != {o_core}"
    return None


def restore_spacing(orig_blocks, new_lines):
    """Give every translated block the original block's trailing empty lines."""
    out = []
    for o, n in zip(orig_blocks, split_blocks(new_lines)):
        o_body = "\n".join(o).rstrip("\n").split("\n")
        n_body = "\n".join(n).rstrip("\n").split("\n")
        trailing = len(o) - len(o_body)
        out.extend(n_body + [""] * trailing)
    return out


def ask_agy(chunk_text, note=""):
    prompt = (
        GUIDE
        + "\n\n---\nTranslate the following section of a game text file into Turkish, "
        "following every rule above. Output only the translated section.\n"
        + note
        + "\n<<<FILE SECTION START>>>\n"
        + chunk_text
        + "\n<<<FILE SECTION END>>>\n"
    )
    result = subprocess.run(
        ["agy", "-p", prompt],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=TIMEOUT,
        encoding="utf-8",
        errors="replace",
    )
    combined = (result.stderr + result.stdout).lower()
    if any(w in combined for w in ("quota", "rate limit", "resource_exhausted", "exhausted", "429")) \
            and (result.returncode != 0 or len(result.stdout) < 200):
        raise QuotaError(result.stderr[-500:] or result.stdout[-500:])
    if result.returncode != 0:
        raise RuntimeError(f"agy exit {result.returncode}: {result.stderr[-500:]}")
    text = result.stdout
    text = text.replace("<<<FILE SECTION START>>>", "").replace("<<<FILE SECTION END>>>", "")
    return text


def translate_file(src_root, rel):
    src = ROOT / src_root / rel
    raw = src.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.replace("\r\n", "\n").split("\n")
    blocks = split_blocks(lines)
    chunks = make_chunks(blocks)
    out_lines = []
    for i, chunk in enumerate(chunks, 1):
        chunk_lines = [l for b in chunk for l in b]
        chunk_text = "\n".join(chunk_lines).strip("\n")
        orig_blocks = split_blocks(chunk_text.split("\n"))
        done = None
        note = ""
        for attempt in (1, 2):
            try:
                new_lines = clean(ask_agy(chunk_text, note))
            except QuotaError as e:
                log(ERR_LOG, f"KOTA BITTI, duruyorum ({rel} part {i}): {e}")
                sys.exit(3)
            except Exception as e:  # noqa: BLE001
                log(ERR_LOG, f"{rel} part {i}: {e}")
                time.sleep(20)
                continue
            problem = check(orig_blocks, new_lines)
            if problem is None:
                done = restore_spacing(orig_blocks, new_lines)
                break
            log(ERR_LOG, f"{rel} part {i} attempt {attempt}: {problem}")
            note = (f"\nYour previous answer broke the format ({problem}). "
                    "Keep every tag line identical and the exact line count under each tag.\n")
        if done is None:
            log(ERR_LOG, f"{rel} part {i}: kept in English")
            done = restore_spacing(orig_blocks, chunk_text.split("\n"))
        # keep the empty lines that separated this chunk from the next one
        trailing = len(chunk_lines) - len("\n".join(chunk_lines).rstrip("\n").split("\n"))
        out_lines.extend(done[: len(done) - (len(done) - len("\n".join(done).rstrip("\n").split("\n")))])
        out_lines.extend([""] * trailing)
        log(LOG, f"{rel}: part {i}/{len(chunks)} done")
    dst = OUT_ROOT / src_root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(newline.join(out_lines).encode("utf-8"))
    log(LOG, f"{rel}: written to {dst.relative_to(ROOT)}")


if __name__ == "__main__":
    source_root, *paths = sys.argv[1:]
    for p in paths:
        if (OUT_ROOT / source_root / p).exists():
            log(LOG, f"{p}: already translated, skipping")
            continue
        translate_file(source_root, p)
