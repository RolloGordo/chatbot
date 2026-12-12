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
        fontFamily: "var(--font-geist), sans-serif",
        themeVariables: { primaryColor: "#ffffff", primaryBorderColor: "#1a211e", primaryTextColor: "#1a211e", lineColor: "#606562", secondaryColor: "#eef1f0", tertiaryColor: "#eef1f0", actorBkg: "#ffffff", actorBorder: "#1a211e", noteBkgColor: "#eef1f0", noteBorderColor: "#cccfcd", fontSize: "14px" },
      });
      const { svg } = await m.render(`m${id}`, code);
      if (vigente) setSvg(svg);
    });
    return () => {
      vigente = false;
    };
  }, [code, id]);
  return (
    <figure className="overflow-x-auto rounded-lg border border-bruma bg-white p-5 text-carbon">
      {svg ? <div role="img" aria-label={titulo} className="[&_svg]:mx-auto [&_svg]:max-h-[520px]" dangerouslySetInnerHTML={{ __html: svg }} /> : <div className="h-56 animate-pulse rounded-sm bg-niebla" aria-label="Cargando diagrama" />}
      <figcaption className="etiqueta mt-4 border-t border-bruma pt-3 text-[13px] text-grafito">{titulo}</figcaption>
    </figure>
  );
}
