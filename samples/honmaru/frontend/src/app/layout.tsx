import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Honmaru",
  description: "AI-enhanced CMS — Sekisho sample application",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ja">
      <body className="min-h-screen bg-white text-gray-900 antialiased">
        <header className="border-b">
          <nav className="max-w-3xl mx-auto px-4 py-4 flex items-center gap-6">
            <Link href="/" className="text-xl font-bold tracking-tight">
              Honmaru
            </Link>
            <Link href="/search" className="text-sm text-gray-600 hover:underline">
              検索
            </Link>
          </nav>
        </header>
        <main>{children}</main>
        <footer className="border-t mt-16">
          <div className="max-w-3xl mx-auto px-4 py-6 text-sm text-gray-400">
            Honmaru — Sekisho sample application
          </div>
        </footer>
      </body>
    </html>
  );
}
