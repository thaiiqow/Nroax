export type Health = { status: string; version: string; model: { name: string; is_stub: boolean; note?: string } };
export type Chat = { id: number; title: string };
export type Msg = { role: "user" | "assistant"; content: string };
