import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "数知 Atlas · 小学数学知识图谱",
  description: "连接教材、数学知识、教学目标与核心素养。",
  icons: {
    icon: "/favicon.svg",
    shortcut: "/favicon.svg",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN">
      <body className="antialiased">{children}</body>
    </html>
  );
}
