import argparse

import torch

from .config import ModelConfig
from .model import Congrie
from .tokenizer_tools import load_tokenizer


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default="checkpoints/nano/best.pt")
    ap.add_argument("--tokenizer", default="data/wiki_ru/tokenizer.json")
    ap.add_argument("--prompt", default="Москва — это")
    ap.add_argument("--max_new_tokens", type=int, default=120)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--top_k", type=int, default=40)
    ap.add_argument("--top_p", type=float, default=0.95)
    args = ap.parse_args()

    ck = torch.load(args.ckpt, map_location="cpu")
    model = Congrie(ModelConfig(**ck["config"]))
    model.load_state_dict(ck["model"])
    tok = load_tokenizer(args.tokenizer)
    bos, eos = tok.token_to_id("<|bos|>"), tok.token_to_id("<|eos|>")
    ids = torch.tensor([[bos] + tok.encode(args.prompt).ids])
    out = model.generate(ids, args.max_new_tokens, args.temperature, args.top_k, args.top_p, stop_ids=(eos,))
    print(tok.decode(out[0].tolist()[1:]))


if __name__ == "__main__":
    main()
