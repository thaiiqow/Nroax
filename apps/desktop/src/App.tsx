import { useCallback, useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { api, streamMessage, wipeLocalData } from "./api";
import type { Chat, Health, Msg } from "./api";
import { LiquidGlass } from "./ui/glass/LiquidGlass";

type Theme = "dark" | "light";
type Fx = "full" | "balanced" | "lite";

const defaultFx = (): Fx => (CSS.supports("backdrop-filter", "url(#x)") ? "full" : "balanced");

function applyLook(theme: Theme, fx: Fx) {
  document.documentElement.dataset.theme = theme;
  document.documentElement.dataset.fx = fx;
  window.dispatchEvent(new Event("nroax-fx"));
}

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [offline, setOffline] = useState(false);
  const [chats, setChats] = useState<Chat[]>([]);
  const [chatId, setChatId] = useState<number | null>(null);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [drawer, setDrawer] = useState(false);
  const [error, setError] = useState("");
  const [theme, setTheme] = useState<Theme>("dark");
  const [fx, setFx] = useState<Fx>(defaultFx);
  const endRef = useRef<HTMLDivElement>(null);
  const [confirmWipe, setConfirmWipe] = useState(false);

  useEffect(() => {
    applyLook(theme, fx);
  }, [theme, fx]);
  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "end" });
  }, [msgs]);

  const refreshChats = useCallback(async () => setChats(await api.chats()), []);

  useEffect(() => {
    (async () => {
      try {
        setHealth(await api.health());
        await refreshChats();
        const s = await api.settings();
        if (s.theme === "light" || s.theme === "dark") setTheme(s.theme);
        if (s.glass_quality === "full" || s.glass_quality === "balanced" || s.glass_quality === "lite") {
          setFx(s.glass_quality);
        }
      } catch {
        setOffline(true);
      }
    })();
  }, [refreshChats]);

  const changeTheme = (t: Theme) => {
    setTheme(t);
    api.saveSettings({ theme: t }).catch(() => {});
  };
  const changeFx = (f: Fx) => {
    setFx(f);
    api.saveSettings({ glass_quality: f }).catch(() => {});
  };

  const newChat = () => {
    setChatId(null);
    setMsgs([]);
    setError("");
    setDrawer(false);
  };

  const openChat = async (id: number) => {
    try {
      setMsgs(await api.messages(id));
      setChatId(id);
      setError("");
      setDrawer(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  };

  const send = async (e: FormEvent) => {
    e.preventDefault();
    const content = text.trim();
    if (!content || busy) return;
    setBusy(true);
    setError("");
    setText("");
    try {
      let id = chatId;
      if (id === null) {
        id = (await api.createChat()).id;
        setChatId(id);
      }
      setMsgs((m) => [...m, { role: "user", content }, { role: "assistant", content: "" }]);
      await streamMessage(id, content, (tok) =>
        setMsgs((m) => {
          const copy = [...m];
          const last = copy[copy.length - 1];
          copy[copy.length - 1] = { ...last, content: last.content + tok };
          return copy;
        })
      );
      await refreshChats();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setMsgs((m) => (m.length && m[m.length - 1].role === "assistant" && !m[m.length - 1].content ? m.slice(0, -1) : m));
    } finally {
      setBusy(false);
    }
  };

  const copy = (t: string) => navigator.clipboard?.writeText(t).catch(() => {});

  return (
    <div className="app">
      <header className="top">
        <LiquidGlass as="button" className="rb" aria-label="Меню" onClick={() => setDrawer(true)}>
          <svg className="i" viewBox="0 0 24 24"><path d="M5 8h14M5 15h8" /></svg>
        </LiquidGlass>
        <LiquidGlass
          className="pill"
          title={health?.model.note ?? ""}
        >
          {health ? health.model.name : "Нет связи"}
          {health && <small>{health.model.is_stub ? "заглушка" : "эксперимент"}</small>}
        </LiquidGlass>
        <span className="sp" />
        <LiquidGlass as="button" className="rb" aria-label="Новый чат" onClick={newChat}>
          <svg className="i" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14" /></svg>
        </LiquidGlass>
      </header>

      {offline && (
        <div className="banner">
          Nroax Core не запущен. В другом терминале выполни:{" "}
          <code>cd services/core &amp;&amp; uvicorn nroax_core.main:app --port 8765</code>
        </div>
      )}
      {error && <div className="banner err">{error}</div>}

      <div className="body">
        {msgs.length === 0 ? (
          <div className="greet">
            <b>Привет 👋</b>
            <span>С чего начнём?</span>
          </div>
        ) : (
          msgs.map((m, i) => (
            <div key={i} className={`m ${m.role === "user" ? "u" : "a"}`}>
              <span>{m.content}</span>
              {m.role === "assistant" && m.content && (
                <button className="cp" onClick={() => copy(m.content)}>Копировать</button>
              )}
            </div>
          ))
        )}
        <div ref={endRef} />
      </div>

      <LiquidGlass as="form" className="bar" onSubmit={send}>
        <textarea
          rows={1}
          value={text}
          placeholder={health && !health.model.is_stub ? "Начните фразу, Congrie её продолжит" : "Спросите что угодно"}
          aria-label="Сообщение"
          disabled={offline}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              e.currentTarget.form?.requestSubmit();
            }
          }}
        />
        {text.trim() && (
          <LiquidGlass as="button" type="submit" className="rb send" aria-label="Отправить" disabled={busy}>
            <svg className="i" viewBox="0 0 24 24"><path d="M12 19V5M6 11l6-6 6 6" /></svg>
          </LiquidGlass>
        )}
      </LiquidGlass>

      <aside className={`drawer ${drawer ? "on" : ""}`} aria-hidden={!drawer}>
        <LiquidGlass as="button" className="rb dclose" aria-label="Закрыть" onClick={() => setDrawer(false)}>
          <svg className="i" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18" /></svg>
        </LiquidGlass>
        <h3>Чаты</h3>
        {chats.length === 0 && <div className="di mu">Чатов пока нет</div>}
        {chats.map((c) => (
          <button key={c.id} className={`di ${c.id === chatId ? "cur" : ""}`} onClick={() => openChat(c.id)}>
            {c.title || "Без названия"}
          </button>
        ))}
        <h3>Внешний вид</h3>
        <div className="row">
          <span>Тема</span>
          <div className="s2">
            {(["dark", "light"] as Theme[]).map((t) => (
              <button key={t} aria-pressed={theme === t} onClick={() => changeTheme(t)}>
                {t === "dark" ? "Тёмная" : "Светлая"}
              </button>
            ))}
          </div>
        </div>
        <div className="row">
          <span>Стекло</span>
          <div className="s2">
            {(["full", "balanced", "lite"] as Fx[]).map((f) => (
              <button key={f} aria-pressed={fx === f} onClick={() => changeFx(f)}>
                {f}
              </button>
            ))}
          </div>
        </div>
        {wipeLocalData && (
          <div className="row">
            <span>Мои данные (только на этом устройстве)</span>
            <div className="s2">
              <button
                onClick={() => {
                  if (!confirmWipe) {
                    setConfirmWipe(true);
                    setTimeout(() => setConfirmWipe(false), 3000);
                    return;
                  }
                  wipeLocalData();
                  location.reload();
                }}
              >
                {confirmWipe ? "Точно стереть?" : "Стереть"}
              </button>
            </div>
          </div>
        )}
        <div className="dbot">
          <LiquidGlass as="button" className="newc" onClick={newChat}>Новый чат</LiquidGlass>
        </div>
      </aside>
    </div>
  );
}
