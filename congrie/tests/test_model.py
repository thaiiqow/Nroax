import pytest

torch = pytest.importorskip("torch")

from congrie.config import ModelConfig
from congrie.model import Congrie

CFG = ModelConfig(vocab_size=64, n_layer=2, n_head=2, d_model=32, max_seq_len=16)


def test_forward_shapes_and_loss():
    m = Congrie(CFG)
    x = torch.randint(0, 64, (3, 16))
    logits, loss = m(x, x)
    assert logits.shape == (3, 16, 64)
    assert loss.item() > 0


def test_can_overfit_tiny_batch():
    torch.manual_seed(0)
    m = Congrie(CFG)
    x = torch.randint(0, 64, (4, 16))
    opt = torch.optim.AdamW(m.parameters(), lr=3e-3)
    first = m(x, x)[1].item()
    for _ in range(60):
        opt.zero_grad()
        m(x, x)[1].backward()
        opt.step()
    assert m(x, x)[1].item() < first * 0.6


def test_generate_extends_sequence():
    m = Congrie(CFG)
    out = m.generate(torch.tensor([[1, 2, 3]]), max_new_tokens=5)
    assert out.shape[1] == 8
