from dataclasses import dataclass


@dataclass
class ModelConfig:
    vocab_size: int = 16000
    n_layer: int = 6
    n_head: int = 6
    d_model: int = 384
    max_seq_len: int = 256
    rope_base: float = 10000.0


# nano — для проверки всего пути на обычном компьютере; small — первая «настоящая» цель (нужна видеокарта)
PRESETS = {
    "nano": ModelConfig(vocab_size=16000, n_layer=6, n_head=6, d_model=384, max_seq_len=256),
    "small": ModelConfig(vocab_size=32000, n_layer=12, n_head=12, d_model=768, max_seq_len=1024),
}
