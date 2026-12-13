# Nroax

AI-платформа для Windows. Модель Congrie — отдельный компонент (пока не обучена; в чате работает заглушка Dev Stub).

## Запуск (два терминала)

**Терминал 1 — Nroax Core**
```
cd services/core
source .venv/bin/activate        # Windows: .venv\Scripts\activate
uvicorn nroax_core.main:app --reload --port 8765
```

**Терминал 2 — интерфейс**
```
cd apps/desktop
npm install
npm run dev
```
Открой адрес порта 1420 (в Codespaces: вкладка Ports → Open in Browser).

Тесты Core: `cd services/core && pytest`
