export function Footer() {
  return (
    <footer className="mt-20 bg-balcon-hondo text-white/85">
      <div className="friso h-2" aria-hidden />
      <div className="mx-auto grid max-w-6xl gap-8 px-5 py-10 text-sm sm:grid-cols-3">
        <div>
          <p className="text-lg font-bold text-white">CompraFácil Trujillo</p>
          <p className="mt-2 max-w-xs">Tienda ficticia creada para el curso Modelos Generativos de IA, UPAO, Grupo 06.</p>
        </div>
        <div>
          <p className="font-semibold text-white">Atención humana</p>
          <p className="mt-2">Lunes a sábado de 9:00 a 19:00</p>
          <p>(044) 555-0123</p>
          <p>soporte@comprafacil.pe</p>
        </div>
        <div>
          <p className="font-semibold text-white">Políticas</p>
          <p className="mt-2">Cancelación gratis hasta que tu pedido entra en preparación.</p>
          <p>Reembolsos hasta 7 días después de la entrega.</p>
        </div>
      </div>
    </footer>
  );
}
