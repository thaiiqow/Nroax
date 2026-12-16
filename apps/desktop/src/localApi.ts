// Веб-режим: всё хранится в браузере пользователя (localStorage), никуда не отправляется.
import type { Chat, Health, Msg } from "./types";

const KEY = "nroax-data-v1";
const ALLOWED = ["theme", "glass_quality", "language"];

type Store = {
  nextId: number;
  chats: Chat[];
  messages: Record<string, Msg[]>;
  settings: Record<string, string>;
};

function load(): Store {
  try {
    const raw = localStorage.getItem(KEY);
    if (raw) return JSON.parse(raw) as Store;
  } catch {
    /* повреждённые данные — начинаем с чистого листа */
  }
  return { nextId: 1, chats: [], messages: {}, settings: {} };
}

function save(s: Store) {
  try {
    localStorage.setItem(KEY, JSON.stringify(s));
  } catch {
    /* память браузера заполнена или недоступна */
  }
}

export const api = {
  health: async (): Promise<Health> => ({
    status: "ok",
    version: "web",
    model: {
      name: "Dev Stub",
      is_stub: true,
      note: "Заглушка в браузере. Congrie работает только в версии с сервером",
    },
  }),
  chats: async (): Promise<Chat[]> => [...load().chats].sort((a, b) => b.id - a.id),
  createChat: async (): Promise<Chat> => {
    const s = load();
    const chat = { id: s.nextId++, title: "" };
    s.chats.push(chat);
    s.messages[chat.id] = [];
    save(s);
    return chat;
  },
  messages: async (id: number): Promise<Msg[]> => load().messages[id] ?? [],
  settings: async (): Promise<Record<string, string>> => load().settings,
  saveSettings: async (values: Record<string, string>): Promise<Record<string, string>> => {
    const s = load();
    for (const [k, v] of Object.entries(values)) if (ALLOWED.includes(k)) s.settings[k] = v;
    save(s);
    return s.settings;
  },
};

export async function streamMessage(chatId: number, content: string, onToken: (t: string) => void): Promise<void> {
  const s = load();
  const chat = s.chats.find((c) => c.id === chatId);
  if (!chat) throw new Error("Чат не найден");
  if (!chat.title) chat.title = content.slice(0, 40);
  const list = (s.messages[chatId] ??= []);
  list.push({ role: "user", content });
  save(s);

  const short = content.length > 80 ? content.slice(0, 80) + "…" : content;
  const reply = `Заглушка получила: «${short}». Congrie в браузере не работает, ей нужен сервер.`;
  for (const ch of reply) {
    await new Promise((r) => setTimeout(r, 12));
    onToken(ch);
  }
  const s2 = load();
  (s2.messages[chatId] ??= []).push({ role: "assistant", content: reply });
  save(s2);
}

export function wipe() {
  try {
    localStorage.removeItem(KEY);
  } catch {
    /* ничего */
  }
}
