# Congrie

Собственная языковая модель Nroax: decoder-only Transformer (RMSNorm, RoPE, SwiGLU), свой BPE-токенизатор.
Версия **nano (~17 млн параметров)** — учебная: проверяет весь путь «данные → токенизатор → обучение → генерация».

## Запуск (из папки congrie/)

```
python -m venv .venv
source .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
pytest
python -m congrie.fetch_wiki --articles 20000
python -m congrie.prepare
python -m congrie.train --preset nano --max_steps 2000
python -m congrie.generate --prompt "Москва — это"
```
Обучение можно прервать (Ctrl+C) и продолжить: добавь `--resume`.
