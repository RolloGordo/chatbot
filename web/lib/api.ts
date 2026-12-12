export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

export type Categoria = "cocina" | "limpieza" | "dormitorio" | "decoracion";

export type Producto = {
  slug: string;
  name: string;
  description: string;
  category: Categoria;
  price: string;
  stock: number;
  image_url: string;
};

export type Pedido = {
  code: string;
  cliente: string;
  status: string;
  total: string;
  paid: boolean;
  created_at: string;
  eta: string | null;
  shipped_at: string | null;
  delivered_at: string | null;
  cancel_fee: string | null;
  items: { name: string; qty: number }[];
};

export const CATEGORIAS: { id: Categoria; nombre: string }[] = [
  { id: "cocina", nombre: "Cocina" },
  { id: "limpieza", nombre: "Limpieza" },
  { id: "dormitorio", nombre: "Dormitorio" },
  { id: "decoracion", nombre: "Decoración" },
];

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function pedir<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  if (!r.ok) {
    let detalle = "No pudimos completar la operación.";
    try {
      const body = await r.json();
      if (typeof body.detail === "string") detalle = body.detail;
    } catch {}
    throw new ApiError(r.status, detalle);
  }
  return r.json() as Promise<T>;
}

export function getProducts(q?: string, category?: Categoria) {
  const p = new URLSearchParams();
  if (q) p.set("q", q);
  if (category) p.set("category", category);
  const qs = p.toString();
  return pedir<Producto[]>(`/products${qs ? `?${qs}` : ""}`);
}

export function getProduct(slug: string) {
  return pedir<Producto>(`/products/${encodeURIComponent(slug)}`);
}

export function createOrder(body: { customer_name: string; email: string; items: { slug: string; qty: number }[] }) {
  return pedir<{ code: string }>("/orders", { method: "POST", body: JSON.stringify(body) });
}

export function getOrder(code: string, email: string) {
  return pedir<Pedido>(`/orders/${encodeURIComponent(code)}?email=${encodeURIComponent(email)}`);
}

export async function getHealth(): Promise<{ api: string; llm: string; db: string } | null> {
  try {
    const r = await fetch(`${API_URL}/health`, { cache: "no-store" });
    return r.ok ? r.json() : null;
  } catch {
    return null;
  }
}

export const soles = (v: string | number) =>
  `S/ ${Number(v).toLocaleString("es-PE", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

export const ESTADOS: Record<string, string> = {
  pendiente: "Pendiente de pago",
  pagado: "Pagado",
  preparando: "En preparación",
  enviado: "En camino",
  entregado: "Entregado",
  cancelado: "Cancelado",
};
