// Клиент для Nroax Core. В Tauri позже задаём VITE_API_BASE=http://127.0.0.1:8765
const BASE: string = import.meta.env.VITE_API_BASE ?? "";

export type Health = { status: string; version: string; model: { name: string; is_stub: boolean; note?: string } };
export type Chat = { id: number; title: string };
export type Msg = { role: "user" | "assistant"; content: string };

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(BASE + path, init);
  if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`);
  return res.json() as Promise<T>;
}

const JSON_HEADERS = { "Content-Type": "application/json" };

export const api = {
  health: () => request<Health>("/api/v1/health"),
  chats: () => request<Chat[]>("/api/v1/chats"),
  createChat: () => request<Chat>("/api/v1/chats", { method: "POST", headers: JSON_HEADERS, body: "{}" }),
  messages: (id: number) => request<Msg[]>(`/api/v1/chats/${id}/messages`),
  settings: () => request<Record<string, string>>("/api/v1/settings"),
  saveSettings: (values: Record<string, string>) =>
    request<Record<string, string>>("/api/v1/settings", {
      method: "PUT",
      headers: JSON_HEADERS,
      body: JSON.stringify({ values }),
    }),
};

/** Отправляет сообщение и по кусочкам отдаёт ответ модели через onToken. */
export async function streamMessage(chatId: number, content: string, onToken: (t: string) => void): Promise<void> {
  const res = await fetch(`${BASE}/api/v1/chats/${chatId}/messages`, {
    method: "POST",
    headers: JSON_HEADERS,
    body: JSON.stringify({ content }),
  });
  if (!res.ok || !res.body) throw new Error(`${res.status}: ${await res.text()}`);
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let cut: number;
    while ((cut = buffer.indexOf("\n\n")) !== -1) {
      const line = buffer.slice(0, cut);
      buffer = buffer.slice(cut + 2);
      if (!line.startsWith("data: ")) continue;
      const ev = JSON.parse(line.slice(6));
      if (ev.error) throw new Error(ev.error);
      if (ev.token) onToken(ev.token);
    }
  }
}
