import type { Metadata } from "next";
import "./globals.css";
import { AuthProvider } from "@/components/auth/AuthProvider";

export const metadata: Metadata = {
  title: "CBHAM | Cognitive Bias & Hallucination Mapping System",
  description:
    "An intelligent platform for analysing cognitive bias, detecting hallucinations and evaluating the reliability of large language models.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-obsidian font-sans text-white antialiased selection:bg-signal-blue/30">
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
