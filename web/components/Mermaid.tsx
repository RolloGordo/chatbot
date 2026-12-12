"use client";

import { useEffect, useId, useState } from "react";

export function Mermaid({ code, titulo }: { code: string; titulo: string }) {
  const id = useId().replace(/:/g, "");
  const [svg, setSvg] = useState("");
  useEffect(() => {
    let vigente = true;
    import("mermaid").then(async ({ default: m }) => {
      m.initialize({
        startOnLoad: false,
        theme: "base",
        fontFamily: "var(--font-bricolage)",
        themeVariables: { primaryColor: "#eef2fa", primaryBorderColor: "#1d3f8f", primaryTextColor: "#1a1d29", lineColor: "#8a5a3b", secondaryColor: "#fbe9a6", tertiaryColor: "#ffffff" },
      });
      const { svg } = await m.render(`m${id}`, code);
      if (vigente) setSvg(svg);
    });
    return () => {
      vigente = false;
    };
  }, [code, id]);
  return (
    <figure className="overflow-x-auto rounded-2xl bg-white p-4 ring-1 ring-linea">
      {svg ? <div role="img" aria-label={titulo} dangerouslySetInnerHTML={{ __html: svg }} /> : <p className="text-sm">Cargando diagrama…</p>}
      <figcaption className="mt-2 text-sm text-tinta/70">{titulo}</figcaption>
    </figure>
  );
}
