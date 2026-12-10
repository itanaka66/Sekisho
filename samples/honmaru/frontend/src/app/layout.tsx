import type { Metadata } from "next";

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
      <body>{children}</body>
    </html>
  );
}
