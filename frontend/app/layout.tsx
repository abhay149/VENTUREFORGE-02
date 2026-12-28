
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "VentureForge | Startup Intelligence",
  description:
    "Evaluate startup ideas with market evidence, competitor intelligence, feasibility scoring, and actionable insights.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
