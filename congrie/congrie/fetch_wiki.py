"""Скачивает часть русской Википедии (лицензия CC BY-SA) в jsonl. Нужен интернет."""
import argparse
import json
from pathlib import Path

from datasets import load_dataset


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--articles", type=int, default=20000)
    ap.add_argument("--out", default="data/raw/wiki_ru.jsonl")
    args = ap.parse_args()
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    ds = load_dataset("wikimedia/wikipedia", "20231101.ru", split="train", streaming=True)
    n = 0
    with open(args.out, "w", encoding="utf-8") as f:
        for row in ds:
            text = row["text"].strip()
            if len(text) < 500:
                continue
            f.write(json.dumps({"text": text}, ensure_ascii=False) + "\n")
            n += 1
            if n % 1000 == 0:
                print(n, "статей")
            if n >= args.articles:
                break
    print("Готово:", n, "статей ->", args.out)


if __name__ == "__main__":
    main()
