#!/usr/bin/env python3
"""Shape EI's metric results (metrics.json) into the dashboard contract (dashboard.json).

    python3 -I analytics/dashboard/shape.py analytics/dashboard/metrics.json analytics/dashboard/dashboard.json

Presentation only: every number comes from analytics/sql. Nothing is invented.
Anything that depends on contract events not yet in the export is shown as a
placeholder or a pending value. Placeholders switch to "collected" by event name,
so they need replacing with real sections once data arrives.
"""
import datetime
import json
import os
import sys
from collections import defaultdict

src, out = sys.argv[1:3]
here = os.path.dirname(os.path.abspath(__file__))
contract = json.load(open(os.path.join(here, "..", "event-contract.json")))
m = json.load(open(src))
r, prov = m["results"], m["provenance"]
I = lambda v: int(v or 0)
t, f = r["totals"][0], r["funnel"][0]
day = lambda s: datetime.date(int(s[:4]), int(s[4:6]), int(s[6:]))
start, end = day(prov["start_date"]), day(prov["end_date"])

seen = {e["event_name"] for e in r["data_quality"]}
site_events = {e["ga4_event"] for e in contract["events"] if e["source"] == "datalayer"} - {"generate_lead"}
collected = lambda *names: all(n in seen for n in names)
pending = not (site_events & seen)

sessions, leads, page_views = I(t["sessions"]), I(t["leads"]), I(t["page_views"])
pct = lambda a, b: "%.1f%%" % (100 * a / b) if b else "–"

by_channel = defaultdict(int)
for c in r["channels"]:
    by_channel[c["channel"]] += I(c["sessions"])

hosts = r["hosts"]
live = next((h for h in hosts if h["hostname"] == "enlightenedinsights.org"), None)
test_sessions = sum(I(h["sessions"]) for h in hosts) - (I(live["sessions"]) if live else 0)

blog = r["blog"]
blog_views = sum(I(b["page_views"]) for b in blog)
blog_secs = sum(I(b["engaged_seconds"]) for b in blog)

by_date = {d["date"]: I(d["sessions"]) for d in r["daily"]}
dates = [start + datetime.timedelta(days=i) for i in range((end - start).days + 1)]

events = {}
for e in r["data_quality"]:
    a = events.setdefault(e["event_name"], {"event_name": e["event_name"], "events": 0, "first_seen": e["first_seen"], "last_seen": e["last_seen"]})
    a["events"] += I(e["events"])
    a["first_seen"], a["last_seen"] = min(a["first_seen"], e["first_seen"]), max(a["last_seen"], e["last_seen"])

ints = lambda items, keys: [{k: (I(v) if k in keys else v) for k, v in i.items()} for i in items]


def placeholder(title, shows, names, span="half", source=None):
    return {"type": "placeholder", "title": title, "span": span, "shows": shows, "events": names,
            "source": source or "Fills in once the new GTM container is published and these events reach the export."}


bands = [
    {
        "title": "Leads",
        "goal": "Primary goal. A lead is a contact form submission the server accepted and emailed.",
        "kpis": [
            {"label": "Leads", "value": leads, "note": "generate_lead events"},
            {"label": "Lead rate", "value": pct(leads, sessions), "note": "leads ÷ %d sessions" % sessions},
            {"label": "Form starts", "pending": not collected("lead_form_start")},
            {"label": "CTA clicks", "pending": not collected("cta_click")},
        ],
        "sections": [
            {"type": "funnel", "title": "Lead funnel", "span": "full",
             "definition": "Counted in sessions. Each step counts every session that did it, whether or not it did the earlier steps.",
             "steps": [
                 {"label": "All sessions", "value": sessions},
                 {"label": "Clicked a CTA or saw the form", "value": I(f["reached_cta_or_form"]), "pending": pending},
                 {"label": "Started the form", "value": I(f["started_form"]), "pending": pending},
                 {"label": "Pressed Send", "value": I(f["attempted_submit"]), "pending": pending},
                 {"label": "Became a lead", "value": I(f["became_lead"])},
             ]},
            placeholder("Leads by call-to-action",
                        "Which button or link started each lead path (hero, header, footer, blog sticky bar, partner page), and the click-to-lead rate for each.",
                        ["cta_click", "contact_form_submit → cta_placement"]),
            placeholder("Leads by service",
                        "Interest in each service (AI & Automation, Marketing Analytics, AI Search Visibility) from selections, and how many of those became leads.",
                        ["lead_form_service_select", "contact_form_submit → service"]),
            placeholder("Where the form loses people",
                        "Starts, Send presses, validation and server errors, and which fields fail most often.",
                        ["lead_form_start", "lead_form_submit", "lead_form_error"], span="full"),
        ],
    },
    {
        "title": "Blog engagement",
        "goal": "Grow blog views and real reading, and turn readers into leads.",
        "kpis": [
            {"label": "Blog post views", "value": blog_views, "note": "%s of all page views" % pct(blog_views, page_views)},
            {"label": "Engaged time per view", "value": "%ds" % round(blog_secs / blog_views) if blog_views else "–",
             "note": "GA4 foreground time, blog posts"},
            {"label": "Articles read", "pending": not collected("article_read")},
            {"label": "Sticky bar click rate", "pending": not collected("cta_impression", "cta_click")},
        ],
        "sections": [
            {"type": "hbars", "title": "Views by post", "span": "full", "unit": "views",
             "definition": "Page views per post. Engaged time is GA4's foreground time on the post divided by its views.",
             "rows": [{"label": b["page_path"].replace("/blog/", ""), "value": I(b["page_views"]),
                       "note": "%d visitors · %ds engaged per view" % (I(b["visitors"]), round(I(b["engaged_seconds"]) / I(b["page_views"])))}
                      for b in blog]},
            placeholder("Read depth by post",
                        "How far through each article readers get (25 / 50 / 75 / 100% of the article body) and how many views count as a read.",
                        ["article_scroll", "article_read"]),
            placeholder("What readers do next",
                        "From each post: clicks to other posts, sticky-bar views, dismissals and clicks to the contact form.",
                        ["internal_link_click", "cta_impression", "cta_dismiss", "cta_click"]),
        ],
    },
    {
        "title": "Search and AI visibility",
        "goal": "Get found in search results and cited by AI assistants.",
        "kpis": [
            {"label": "Organic search sessions", "value": by_channel.get("Organic Search", 0), "note": "GA4 channel"},
            {"label": "AI assistant sessions", "value": by_channel.get("AI Assistant", 0), "note": "GA4 channel"},
            {"label": "Referral sessions", "value": by_channel.get("Referral", 0), "note": "GA4 channel"},
            {"label": "AI visits detected by site", "pending": not collected("ai_referral")},
        ],
        "sections": [
            {"type": "bars", "title": "Sessions per day", "span": "full", "unit": "sessions",
             "definition": "All channels. Days with no visits are shown as zero.",
             "x": [d.strftime("%b %-d") for d in dates], "values": [by_date.get(d.isoformat(), 0) for d in dates]},
            {"type": "table", "title": "Where visits come from", "span": "half",
             "definition": "GA4's default channel for each session (last click).",
             "columns": [{"key": "channel", "label": "Channel"}, {"key": "source", "label": "Source"},
                         {"key": "sessions", "label": "Sessions", "numeric": True}, {"key": "leads", "label": "Leads", "numeric": True}],
             "rows": ints(r["channels"], {"sessions", "leads"})},
            {"type": "table", "title": "Landing pages by channel", "span": "half",
             "definition": "The first page of each session, by channel.",
             "columns": [{"key": "channel", "label": "Channel"}, {"key": "landing_path", "label": "Landing page"},
                         {"key": "sessions", "label": "Sessions", "numeric": True}, {"key": "leads", "label": "Leads", "numeric": True}],
             "rows": ints(r["landing"], {"sessions", "leads"})},
            placeholder("AI referrals by assistant",
                        "Visits the site recognised as coming from ChatGPT, Perplexity, Gemini, Copilot or Claude, by referrer or UTM tag, and where they landed.",
                        ["ai_referral → ai_source, detection_method"]),
            placeholder("Search impressions and rankings",
                        "Impressions, clicks and average position by query and page. GA4 only sees visits, not how often the site appears in results.",
                        [], source="Needs Google Search Console data. Not connected; not part of this container."),
        ],
    },
    {
        "title": "Data health",
        "goal": "What the numbers above include.",
        "sections": [
            {"type": "table", "title": "Sessions by host", "span": "half",
             "definition": "Anything other than enlightenedinsights.org is test traffic. It is included above.",
             "columns": [{"key": "hostname", "label": "Host"}, {"key": "sessions", "label": "Sessions", "numeric": True},
                         {"key": "leads", "label": "Leads", "numeric": True}, {"key": "last_seen", "label": "Last seen"}],
             "rows": ints(hosts, {"sessions", "leads"})},
            {"type": "table", "title": "Events received", "span": "half",
             "definition": "Every event name in the export for this period, all hosts.",
             "columns": [{"key": "event_name", "label": "Event"}, {"key": "events", "label": "Count", "numeric": True},
                         {"key": "last_seen", "label": "Last seen"}],
             "rows": sorted(events.values(), key=lambda e: (-e["events"], e["event_name"]))},
        ],
    },
]

dashboard = {
    "title": "EI Website Analytics",
    "subtitle": "Draft · %s to %s · before the new tracking is published" % (start.strftime("%b %-d"), end.strftime("%b %-d, %Y")),
    "bands": bands,
    "notes": [
        "Test traffic is included: %d of %d sessions started on localhost or a preview deployment." % (test_sessions, sessions),
        "The export also holds 'pageview', a duplicate of 'page_view' from a tag paused in GTM but never published. Only 'page_view' is counted.",
        "The BigQuery export starts on %s. Older GA4 data is not in this page." % start.strftime("%B %-d, %Y"),
        prov["completeness"],
        "Lead count has not been compared with the lead emails received.",
    ],
    "provenance": {
        "Source": "%s.%s (%s)" % (prov["project"], prov["dataset"], prov["location"]),
        "Period": "%s to %s, %s" % (start.isoformat(), end.isoformat(), prov["timezone"]),
        "Definitions": "analytics/sql, contract %s" % prov["contract_version"],
        "Generated": prov["generated_at"],
    },
}
json.dump(dashboard, open(out, "w"), indent=1)
print("wrote", out)
