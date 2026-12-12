import Link from "next/link";

const COLUMNAS = [
  {
    titulo: "Atención humana",
    lineas: ["Lunes a sábado, 9:00 a 19:00", "(044) 555-0123", "soporte@comprafacil.pe"],
  },
  {
    titulo: "Políticas",
    lineas: ["Cancelación sin cargo hasta que el pedido entra en preparación", "Reembolsos hasta 7 días después de la entrega"],
  },
];

export function Footer() {
  return (
    <footer className="sobre-oscuro mt-24 bg-obsidiana text-white">
      <div className="mx-auto max-w-[1440px] px-5 pb-10 pt-20 md:px-10">
        <div className="grid gap-12 border-b border-white/15 pb-16 lg:grid-cols-[1.3fr_1fr_1fr]">
          <p className="display max-w-md text-[40px] md:text-[48px]">Una tienda pequeña con atención que no duerme.</p>
          {COLUMNAS.map((c) => (
            <div key={c.titulo}>
              <p className="etiqueta text-[14px] text-white/60">{c.titulo}</p>
              <ul className="mt-4 space-y-2 text-[15px] text-white/85">
                {c.lineas.map((l) => (
                  <li key={l}>{l}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
        <div className="flex flex-wrap items-center justify-between gap-4 pt-8 text-[14px] text-white/60">
          <p>CompraFácil Trujillo es una tienda ficticia. Proyecto del curso Modelos Generativos de IA, UPAO, Grupo 06.</p>
          <Link href="/proyecto" className="etiqueta text-white underline-offset-4 hover:underline">
            Cómo funciona Fácil
          </Link>
        </div>
      </div>
    </footer>
  );
}
