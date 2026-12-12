import type { Categoria } from "@/lib/api";

const FONDO: Record<Categoria, string> = {
  cocina: "bg-fachada-suave text-adobe",
  limpieza: "bg-niebla text-balcon",
  dormitorio: "bg-[#f3e6dc] text-adobe",
  decoracion: "bg-balcon text-fachada",
};

function Icono({ c }: { c: Categoria }) {
  const p = { fill: "none", stroke: "currentColor", strokeWidth: 2.2, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
  switch (c) {
    case "cocina":
      return (
        <g {...p}>
          <path d="M14 30h36v4a12 12 0 0 1-12 12H26a12 12 0 0 1-12-12z" />
          <path d="M10 30h44M26 24a6 3 0 0 1 12 0M22 16c0-3 3-3 3-6M32 16c0-3 3-3 3-6M42 16c0-3 3-3 3-6" />
        </g>
      );
    case "limpieza":
      return (
        <g {...p}>
          <path d="M38 8 30 34M20 34h20l4 18H16z" />
          <path d="M22 42v10M28 42v10M34 42v10M40 42v10" />
        </g>
      );
    case "dormitorio":
      return (
        <g {...p}>
          <path d="M10 26c0-6 4-8 10-8h24c6 0 10 2 10 8v8c0 6-4 8-10 8H20c-6 0-10-2-10-8z" />
          <path d="M18 24c4 2 24 2 28 0" />
        </g>
      );
    case "decoracion":
      return (
        <g {...p}>
          <path d="M26 20h12l-2 6c6 4 8 10 6 16-2 6-18 6-20 0-2-6 0-12 6-16z" />
          <path d="M32 20c0-6 6-10 10-12M32 20c-2-4-8-8-12-8" />
        </g>
      );
  }
}

export function ProductArt({ category, className = "" }: { category: Categoria; className?: string }) {
  return (
    <div className={`grid place-items-center ${FONDO[category]} ${className}`}>
      <svg viewBox="0 0 64 56" className="h-1/2 w-1/2" aria-hidden>
        <Icono c={category} />
      </svg>
    </div>
  );
}
