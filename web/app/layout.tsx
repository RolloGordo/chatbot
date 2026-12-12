import type { Metadata } from "next";
import { Bricolage_Grotesque } from "next/font/google";

import { ChatProvider } from "@/components/chat/ChatContext";
import { ChatWidget } from "@/components/chat/ChatWidget";
import { Footer } from "@/components/Footer";
import { Header } from "@/components/Header";

import "./globals.css";

const bricolage = Bricolage_Grotesque({ variable: "--font-bricolage", subsets: ["latin"], display: "swap" });

export const metadata: Metadata = {
  title: { default: "CompraFácil Trujillo", template: "%s | CompraFácil Trujillo" },
  description: "Tienda de productos para el hogar en Trujillo, con atención al cliente por IA generativa.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="es" className={`${bricolage.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col">
        <ChatProvider>
          <Header />
          <main className="flex-1">{children}</main>
          <Footer />
          <ChatWidget />
        </ChatProvider>
      </body>
    </html>
  );
}
