import type { Metadata } from "next";
import { Manrope } from "next/font/google";
import { GoogleTagManager } from "@next/third-parties/google";
import "./globals.css";
import Navbar from "@/components/layout/Navbar";
import Footer from "@/components/layout/Footer";
import JsonLd from "@/components/seo/JsonLd";
import AiReferralTracker from "@/components/seo/AiReferralTracker";
import AnalyticsListener from "@/components/analytics/AnalyticsListener";
import { ORGANIZATION_ID, SITE_DESCRIPTION, SITE_NAME, SITE_URL, organizationJsonLd } from "@/lib/site";

const manrope = Manrope({
  variable: "--font-manrope",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700", "800"],
});

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: "Enlightened Insights | AI Marketing & Automation",
  description: SITE_DESCRIPTION,
  openGraph: {
    type: "website",
    siteName: SITE_NAME,
    locale: "en_CA",
    url: "/",
    title: "Enlightened Insights | AI Marketing & Automation",
    description: SITE_DESCRIPTION,
    images: ["/logo.png"],
  },
};

const siteJsonLd = {
  "@context": "https://schema.org",
  "@graph": [
    organizationJsonLd,
    {
      "@type": "WebSite",
      "@id": `${SITE_URL}/#website`,
      name: SITE_NAME,
      url: SITE_URL,
      inLanguage: "en-CA",
      publisher: { "@id": ORGANIZATION_ID },
    },
  ],
};

// Analytics loads only on the live site. Local dev (`next dev`) and Vercel
// preview deployments would otherwise send test visits to GA4.
const TRACKING_ENABLED = process.env.VERCEL_ENV
  ? process.env.VERCEL_ENV === "production"
  : process.env.NODE_ENV === "production";

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${manrope.variable} h-full`}>
      {TRACKING_ENABLED && <GoogleTagManager gtmId="GTM-PPNFLGWD" />}
      <head>
        <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@24,100..700,0..1,0" />
      </head>
      <body className="min-h-full flex flex-col antialiased bg-surface text-on-surface">
        <JsonLd data={siteJsonLd} />
        <AiReferralTracker />
        <AnalyticsListener />
        <Navbar />
        <main className="flex-1">{children}</main>
        <Footer />
      </body>
    </html>
  );
}
