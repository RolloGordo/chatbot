import { Catalogo } from "@/components/Catalogo";
import { Destacado } from "@/components/Destacado";
import { HeroPregunta } from "@/components/HeroPregunta";
import { Resuelve } from "@/components/Resuelve";

export default function Inicio() {
  return (
    <>
      <HeroPregunta />
      <Catalogo />
      <Resuelve />
      <Destacado />
    </>
  );
}
