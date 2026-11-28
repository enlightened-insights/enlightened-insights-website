"use client";

import { useEffect } from "react";
import { usePathname } from "next/navigation";
import { EVENTS, rememberCta, track, type EventName, type TrackParams } from "@/lib/analytics";

// Page-wide tracking that needs no code in the components themselves:
//
//   data-track="cta_click" data-track-cta-placement="hero"   click event with parameters
//   data-track-links="article_body"                          names the area for untagged internal links
//   <section id="services">                                  section_view when it reaches mid-screen
//   data-track-article="<slug>"                              article_scroll and article_read
//
// Each click sends exactly one event: a tagged element wins, otherwise an
// internal link sends internal_link_click. Links to other sites are left to
// GA4's own outbound `click` event unless they are tagged (partner links).

const SCROLL_MILESTONES = [25, 50, 75, 100];
const READ_DEPTH = 75; // percent of the article
const READ_SECONDS = 30;
const SECTION_DWELL_MS = 1000; // long enough that scrolling past a section doesn't count

function cleanText(el: Element): string {
  return (el.textContent ?? "").replace(/\s+/g, " ").trim();
}

function linkTarget(anchor: HTMLAnchorElement): { url: string; internal: boolean } {
  const url = new URL(anchor.href, window.location.href);
  const internal = url.host === window.location.host;
  // Internal links are reported without the domain so they group cleanly.
  return { url: internal ? url.pathname + url.search + url.hash : url.href, internal };
}

function attributeParams(el: Element): TrackParams {
  const params: Record<string, string> = {};
  for (const attr of Array.from(el.attributes)) {
    if (attr.name.startsWith("data-track-")) {
      params[attr.name.slice("data-track-".length).replace(/-/g, "_")] = attr.value;
    }
  }
  return params as TrackParams;
}

function handleClick(e: MouseEvent) {
  const target = e.target instanceof Element ? e.target : null;
  if (!target) return;

  const tagged = target.closest("[data-track]");
  if (tagged) {
    const event = tagged.getAttribute("data-track") as EventName;
    if (!EVENTS.includes(event)) return;
    const params = attributeParams(tagged);
    const anchor = tagged instanceof HTMLAnchorElement ? tagged : null;
    if (anchor) params.link_url = linkTarget(anchor).url;

    if (event === "cta_click") {
      params.cta_text = cleanText(tagged);
      if (anchor) {
        const service = new URL(anchor.href, window.location.href).searchParams.get("service");
        if (service) params.cta_service = service;
      }
      if (params.cta_placement) rememberCta(String(params.cta_placement));
    } else if (event === "nav_click") {
      params.nav_item = params.nav_item ?? cleanText(tagged);
    } else if (anchor) {
      params.link_text = cleanText(tagged);
    }
    track(event, params);
    return;
  }

  const anchor = target.closest("a[href]");
  if (!(anchor instanceof HTMLAnchorElement)) return;
  const { url, internal } = linkTarget(anchor);
  if (!internal) return;
  const area = anchor.closest("[data-track-links]")?.getAttribute("data-track-links");
  track("internal_link_click", {
    link_url: url,
    link_text: cleanText(anchor),
    link_placement: area ?? anchor.closest("section[id]")?.id ?? "unplaced",
  });
}

export default function AnalyticsListener() {
  const pathname = usePathname();

  useEffect(() => {
    document.addEventListener("click", handleClick);
    return () => document.removeEventListener("click", handleClick);
  }, []);

  // Per-page tracking: set up again on every navigation so each page view
  // reports each section and each scroll milestone at most once.
  useEffect(() => {
    const seenSections = new Set<string>();
    const dwellTimers = new Map<string, number>();
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          const id = entry.target.id;
          if (seenSections.has(id)) continue;
          window.clearTimeout(dwellTimers.get(id));
          if (!entry.isIntersecting) continue;
          dwellTimers.set(
            id,
            window.setTimeout(() => {
              seenSections.add(id);
              track("section_view", { section_id: id });
            }, SECTION_DWELL_MS)
          );
        }
      },
      // A section counts as viewed once it has sat across the middle of the screen for a second.
      { rootMargin: "-50% 0px -50% 0px", threshold: 0 }
    );
    document.querySelectorAll("main section[id]").forEach((el) => observer.observe(el));

    const article = document.querySelector<HTMLElement>("[data-track-article]");
    const loadedAt = Date.now();
    const sent = new Set<number>();
    let maxDepth = 0;
    let readSent = false;

    const checkRead = () => {
      const seconds = Math.round((Date.now() - loadedAt) / 1000);
      if (readSent || maxDepth < READ_DEPTH || seconds < READ_SECONDS) return;
      readSent = true;
      track("article_read", { read_seconds: seconds, percent_scrolled: maxDepth });
    };

    const onScroll = () => {
      if (!article) return;
      const rect = article.getBoundingClientRect();
      if (rect.height <= 0) return;
      const depth = Math.min(100, Math.max(0, ((window.innerHeight - rect.top) / rect.height) * 100));
      maxDepth = Math.max(maxDepth, Math.floor(depth));
      for (const milestone of SCROLL_MILESTONES) {
        if (maxDepth >= milestone && !sent.has(milestone)) {
          sent.add(milestone);
          track("article_scroll", { percent_scrolled: milestone });
        }
      }
      checkRead();
    };

    let readTimer: number | undefined;
    if (article) {
      window.addEventListener("scroll", onScroll, { passive: true });
      readTimer = window.setTimeout(checkRead, READ_SECONDS * 1000);
      onScroll();
    }

    return () => {
      observer.disconnect();
      dwellTimers.forEach((timer) => window.clearTimeout(timer));
      window.removeEventListener("scroll", onScroll);
      window.clearTimeout(readTimer);
    };
  }, [pathname]);

  return null;
}
