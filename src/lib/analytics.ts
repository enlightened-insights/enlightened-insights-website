// Single entry point for analytics events. Every event the site sends goes
// through track(), so the list below is the whole tracking contract; the
// definitions live in analytics/event-contract.md.
//
// Events are pushed to the GTM dataLayer. GTM forwards them to GA4 under the
// same name, except `contact_form_submit`, which GTM sends as `generate_lead`
// (and as the Google Ads conversion). Never put a name, email address or
// free-text answer in a parameter.

export const EVENTS = [
  "ai_referral",
  "nav_click",
  "cta_click",
  "cta_impression",
  "cta_dismiss",
  "internal_link_click",
  "partner_click",
  "section_view",
  "article_scroll",
  "article_read",
  "lead_form_start",
  "lead_form_service_select",
  "lead_form_submit",
  "lead_form_error",
  "contact_form_submit",
] as const;

export type EventName = (typeof EVENTS)[number];

// Every parameter any event can carry. GTM has one data layer variable per key.
export const PARAM_KEYS = [
  "page_type",
  "article_slug",
  "ai_source",
  "landing_page",
  "detection_method",
  "nav_item",
  "nav_location",
  "link_url",
  "link_text",
  "link_placement",
  "list_position",
  "cta_placement",
  "cta_text",
  "cta_service",
  "partner_name",
  "section_id",
  "percent_scrolled",
  "read_seconds",
  "first_field",
  "service",
  "has_company",
  "service_prefilled",
  "submit_attempts",
  "error_type",
  "error_fields",
] as const;

export type ParamKey = (typeof PARAM_KEYS)[number];
export type TrackParams = Partial<Record<ParamKey, string | number>>;

const MAX_VALUE_LENGTH = 100; // GA4 truncates longer parameter values.
const LAST_CTA_KEY = "last_cta_placement";

export function pageType(pathname: string): string {
  if (pathname === "/") return "home";
  if (pathname === "/blog") return "blog_index";
  if (pathname.startsWith("/blog/")) return "blog_post";
  if (pathname === "/partners") return "partners_index";
  if (pathname.startsWith("/partners/")) return "partner_page";
  if (pathname === "/privacy-policy" || pathname === "/terms-of-service") return "legal";
  return "other";
}

export function articleSlug(pathname: string): string | undefined {
  const match = pathname.match(/^\/blog\/([^/]+)\/?$/);
  return match ? match[1] : undefined;
}

export function track(event: EventName, params: TrackParams = {}) {
  if (typeof window === "undefined") return;
  const pathname = window.location.pathname;

  // The dataLayer remembers values between pushes. Setting every key on every
  // push (undefined when unused) stops one event's parameters leaking into the next.
  const payload: Record<string, unknown> = { event };
  for (const key of PARAM_KEYS) payload[key] = undefined;
  payload.page_type = pageType(pathname);
  payload.article_slug = articleSlug(pathname);
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === "") continue;
    payload[key] = typeof value === "string" ? value.slice(0, MAX_VALUE_LENGTH) : value;
  }

  // Created here if GTM hasn't loaded yet; GTM picks up earlier pushes when it starts.
  window.dataLayer = window.dataLayer || [];
  window.dataLayer.push(payload);
}

// The last consultation CTA clicked this session, so a lead can be credited to it.
export function rememberCta(placement: string) {
  try {
    sessionStorage.setItem(LAST_CTA_KEY, placement);
  } catch {
    // Storage blocked: the lead is recorded without a CTA.
  }
}

export function lastCta(): string | undefined {
  try {
    return sessionStorage.getItem(LAST_CTA_KEY) ?? undefined;
  } catch {
    return undefined;
  }
}
