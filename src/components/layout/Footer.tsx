import Link from "next/link";

export default function Footer() {
  return (
    <footer className="bg-surface-lowest py-10">
      <div className="max-w-7xl mx-auto px-8 flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/logo.png" alt="Enlightened Insights Logo" className="h-6 w-auto" />
          <span className="text-lg font-extrabold tracking-tighter uppercase text-on-surface">ENLIGHTENED INSIGHTS</span>
        </div>
        <p className="text-sm text-on-surface-muted text-center">
          © {new Date().getFullYear()} Enlightened Insights. All rights reserved.
        </p>
        <div className="flex gap-6 text-sm">
          <Link href="/#services" data-track="nav_click" data-track-nav-location="footer" className="text-on-surface-muted hover:text-primary transition-colors">Services</Link>
          <Link href="/#testimonials" data-track="nav_click" data-track-nav-location="footer" className="text-on-surface-muted hover:text-primary transition-colors">Testimonials</Link>
          <Link href="/blog" data-track="nav_click" data-track-nav-location="footer" className="text-on-surface-muted hover:text-primary transition-colors">Blog</Link>
          <Link href="/partners" data-track="nav_click" data-track-nav-location="footer" className="text-on-surface-muted hover:text-primary transition-colors">Partners</Link>
          <Link href="/#contact" data-track="cta_click" data-track-cta-placement="footer_link" className="text-on-surface-muted hover:text-primary transition-colors">Contact</Link>
        </div>
      </div>
    </footer>
  );
}
