import argparse
import json
import math
import time
from contextlib import nullcontext
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import torch

from .config import PRESETS
from .model import Congrie


def get_batch(data, batch_size, seq_len, device):
    ix = np.random.randint(0, len(data) - seq_len - 1, size=batch_size)
    x = torch.from_numpy(np.stack([data[i:i + seq_len].astype(np.int64) for i in ix]))
    y = torch.from_numpy(np.stack([data[i + 1:i + 1 + seq_len].astype(np.int64) for i in ix]))
    return x.to(device), y.to(device)


def lr_at(step, args):
    if step < args.warmup:
        return args.lr * (step + 1) / args.warmup
    progress = (step - args.warmup) / max(1, args.max_steps - args.warmup)
    return args.lr * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * progress)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preset", default="nano", choices=list(PRESETS))
    ap.add_argument("--data", default="data/wiki_ru")
    ap.add_argument("--out", default="checkpoints/nano")
    ap.add_argument("--max_steps", type=int, default=2000)
    ap.add_argument("--batch_size", type=int, default=16)
    ap.add_argument("--grad_accum", type=int, default=1)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--warmup", type=int, default=100)
    ap.add_argument("--eval_every", type=int, default=250)
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(1337)
    np.random.seed(1337)
    data_dir, out = Path(args.data), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    meta = json.loads((data_dir / "meta.json").read_text(encoding="utf-8"))
    cfg = replace(PRESETS[args.preset], vocab_size=meta["vocab_size"])
    train = np.memmap(data_dir / "train.bin", dtype=np.uint16, mode="r")
    val = np.memmap(data_dir / "val.bin", dtype=np.uint16, mode="r")
    if len(val) < cfg.max_seq_len + 2:
        val = train

    model = Congrie(cfg).to(device)
    decay = [p for p in model.parameters() if p.dim() >= 2]
    no_decay = [p for p in model.parameters() if p.dim() < 2]
    opt = torch.optim.AdamW(
        [{"params": decay, "weight_decay": 0.1}, {"params": no_decay, "weight_decay": 0.0}],
        lr=args.lr, betas=(0.9, 0.95),
    )
    start, best = 0, float("inf")
    if args.resume and (out / "last.pt").exists():
        ck = torch.load(out / "last.pt", map_location=device)
        model.load_state_dict(ck["model"])
        opt.load_state_dict(ck["optim"])
        start, best = ck["step"] + 1, ck["best"]
        print("Продолжаем с шага", start)

    use_amp = device == "cuda" and torch.cuda.is_bf16_supported()
    ctx = torch.autocast("cuda", dtype=torch.bfloat16) if use_amp else nullcontext()
    print(f"Устройство: {device}, параметров: {model.num_params() / 1e6:.1f} млн, "
          f"токенов в train: {len(train):,}")

    def save(name, step, val_loss):
        torch.save({"model": model.state_dict(), "optim": opt.state_dict(), "config": asdict(cfg),
                    "step": step, "best": best, "val_loss": val_loss}, out / name)

    @torch.no_grad()
    def estimate_val():
        model.eval()
        losses = []
        for _ in range(20):
            x, y = get_batch(val, args.batch_size, cfg.max_seq_len, device)
            with ctx:
                losses.append(model(x, y)[1].item())
        model.train()
        return sum(losses) / len(losses)

    model.train()
    t0 = time.time()
    for step in range(start, args.max_steps):
        for g in opt.param_groups:
            g["lr"] = lr_at(step, args)
        for _ in range(args.grad_accum):
            x, y = get_batch(train, args.batch_size, cfg.max_seq_len, device)
            with ctx:
                loss = model(x, y)[1] / args.grad_accum
            loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        opt.zero_grad(set_to_none=True)

        if step % 20 == 0:
            dt = time.time() - t0
            tps = 20 * args.batch_size * args.grad_accum * cfg.max_seq_len / dt if step > start else 0
            print(f"шаг {step}  loss {loss.item() * args.grad_accum:.3f}  {tps:,.0f} ток/с")
            t0 = time.time()
        if (step + 1) % args.eval_every == 0 or step + 1 == args.max_steps:
            v = estimate_val()
            if v < best:
                best = v
                save("best.pt", step, v)
            save("last.pt", step, v)
            print(f"== шаг {step + 1}: val loss {v:.3f} (лучший {best:.3f})")


if __name__ == "__main__":
    main()
