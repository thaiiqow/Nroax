"""Обучает токенизатор и превращает тексты в train.bin / val.bin."""
import argparse
import json
from pathlib import Path

import numpy as np

from .tokenizer_tools import train_tokenizer


def read_texts(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line)["text"] for line in f]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/raw/wiki_ru.jsonl")
    ap.add_argument("--out", default="data/wiki_ru")
    ap.add_argument("--vocab", type=int, default=16000)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    texts = read_texts(args.input)
    print("Статей:", len(texts))
    tok = train_tokenizer(texts, args.vocab, str(out / "tokenizer.json"))
    bos, eos = tok.token_to_id("<|bos|>"), tok.token_to_id("<|eos|>")
    vocab = tok.get_vocab_size()
    assert vocab < 65536

    train_ids, val_ids = [], []
    for i in range(0, len(texts), 500):
        for j, enc in enumerate(tok.encode_batch(texts[i:i + 500])):
            ids = [bos] + enc.ids + [eos]
            (val_ids if (i + j) % 100 == 0 else train_ids).extend(ids)
        print(min(i + 500, len(texts)), "/", len(texts))

    np.array(train_ids, dtype=np.uint16).tofile(out / "train.bin")
    np.array(val_ids, dtype=np.uint16).tofile(out / "val.bin")
    (out / "meta.json").write_text(
        json.dumps({"vocab_size": vocab, "bos": bos, "eos": eos}), encoding="utf-8"
    )
    print(f"Токенов: train={len(train_ids):,}, val={len(val_ids):,}, словарь={vocab}")


if __name__ == "__main__":
    main()
