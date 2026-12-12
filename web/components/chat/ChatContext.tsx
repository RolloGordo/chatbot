"use client";

import { createContext, useCallback, useContext, useState } from "react";

type Ctx = { abierto: boolean; borrador: string; abrir: (pregunta?: string) => void; cerrar: () => void; consumirBorrador: () => string };
const ChatCtx = createContext<Ctx | null>(null);

export function ChatProvider({ children }: { children: React.ReactNode }) {
  const [abierto, setAbierto] = useState(false);
  const [borrador, setBorrador] = useState("");
  const abrir = useCallback((pregunta?: string) => {
    if (pregunta) setBorrador(pregunta);
    setAbierto(true);
  }, []);
  const cerrar = useCallback(() => setAbierto(false), []);
  const consumirBorrador = useCallback(() => {
    const b = borrador;
    setBorrador("");
    return b;
  }, [borrador]);
  return <ChatCtx.Provider value={{ abierto, borrador, abrir, cerrar, consumirBorrador }}>{children}</ChatCtx.Provider>;
}

export function useChat() {
  const c = useContext(ChatCtx);
  if (!c) throw new Error("useChat fuera de ChatProvider");
  return c;
}
