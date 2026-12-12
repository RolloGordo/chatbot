import type { Metadata } from "next";
import { Barlow_Semi_Condensed, Geist, Geist_Mono, Instrument_Serif } from "next/font/google";

import { BarraAnuncios } from "@/components/BarraAnuncios";
import { ChatProvider } from "@/components/chat/ChatContext";
import { ChatWidget } from "@/components/chat/ChatWidget";
import { Footer } from "@/components/Footer";
import { Header } from "@/components/Header";

import "./globals.css";

const geist = Geist({ variable: "--font-geist", subsets: ["latin"], display: "swap" });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"], display: "swap" });
const serif = Instrument_Serif({ variable: "--font-serif", subsets: ["latin"], weight: "400", display: "swap" });
const condensada = Barlow_Semi_Condensed({ variable: "--font-condensada", subsets: ["latin"], weight: ["600", "700"], display: "swap" });

export const metadata: Metadata = {
  title: { default: "CompraFácil Trujillo", template: "%s | CompraFácil Trujillo" },
  description: "Tienda de productos para el hogar en Trujillo, con atención al cliente por IA generativa.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="es" className={`${geist.variable} ${geistMono.variable} ${serif.variable} ${condensada.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col">
        <ChatProvider>
          <BarraAnuncios />
          <Header />
          <main className="flex-1">{children}</main>
          <Footer />
          <ChatWidget />
        </ChatProvider>
      </body>
    </html>
  );
}
