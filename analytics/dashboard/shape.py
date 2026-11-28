#!/usr/bin/env python3
"""Shape EI's metric results (metrics.json) into the dashboard contract (dashboard.json).

    python3 -I analytics/dashboard/shape.py analytics/dashboard/metrics.json analytics/dashboard/dashboard.json

Presentation only: every number comes from analytics/sql. No value is invented;
steps the site did not collect yet are marked pending, not filled in.
"""
import datetime
import json
import sys

src, out = sys.argv[1:3]
m = json.load(open(src))
r, prov = m["results"], m["provenance"]
I = lambda v: int(v or 0)
t, f = r["totals"][0], r["funnel"][0]
day = lambda s: datetime.date(int(s[:4]), int(s[4:6]), int(s[6:]))
start, end = day(prov["start_date"]), day(prov["end_date"])

# Days with no visits have no row in the export; show them as zero rather than skipping them.
by_date = {d["date"]: I(d["sessions"]) for d in r["daily"]}
dates = [start + datetime.timedelta(days=i) for i in range((end - start).days + 1)]

hosts = r["hosts"]
live = next((h for h in hosts if h["hostname"] == "enlightenedinsights.org"), None)
test_sessions = sum(I(h["sessions"]) for h in hosts) - (I(live["sessions"]) if live else 0)
contract_events = {"ai_referral", "section_view", "article_scroll", "article_read", "nav_click", "internal_link_click",
                   "partner_click", "cta_impression", "cta_dismiss", "cta_click", "lead_form_start",
                   "lead_form_service_select", "lead_form_submit", "lead_form_error"}
seen = {e["event_name"] for e in r["data_quality"]}
pending = not (contract_events & seen)

rows = lambda items, keys: [{k: (I(i[k]) if k in keys else i[k]) for k in i} for i in items]
events = {}
for e in r["data_quality"]:
    a = events.setdefault(e["event_name"], {"event_name": e["event_name"], "events": 0, "first_seen": e["first_seen"], "last_seen": e["last_seen"]})
    a["events"] += I(e["events"])
    a["first_seen"], a["last_seen"] = min(a["first_seen"], e["first_seen"]), max(a["last_seen"], e["last_seen"])

dashboard = {
    "title": "EI Website Analytics",
    "subtitle": "Baseline before the new tracking is published · %s to %s · all hosts" % (start.strftime("%b %-d"), end.strftime("%b %-d, %Y")),
    "kpis": [
        {"label": "Leads", "value": I(t["leads"]), "note": "generate_lead events"},
        {"label": "Sessions", "value": I(t["sessions"]), "note": "%d of them on test hosts" % test_sessions},
        {"label": "Visitors", "value": I(t["visitors"]), "note": "distinct browsers"},
        {"label": "Blog post views", "value": I(t["blog_post_views"]), "note": "in %d sessions" % I(t["sessions_with_blog_view"])},
        {"label": "AI-referred sessions", "value": I(t["ai_referred_sessions"]), "note": "source is an AI assistant"},
    ],
    "sections": [
        {"type": "bars", "title": "Sessions per day", "unit": "sessions",
         "definition": "A session is one visit: a browser id plus GA4's session id. Days with no visits are shown as zero.",
         "x": [d.strftime("%b %-d") for d in dates], "values": [by_date.get(d.isoformat(), 0) for d in dates]},
        {"type": "funnel", "title": "Lead funnel",
         "definition": "Counted in sessions. Each step counts every session that did it, whether or not it did the earlier steps. A lead is a form submission the server accepted and emailed.",
         "steps": [
             {"label": "All sessions", "value": I(f["sessions"])},
             {"label": "Clicked a CTA or saw the form", "value": I(f["reached_cta_or_form"]), "pending": pending},
             {"label": "Started the form", "value": I(f["started_form"]), "pending": pending},
             {"label": "Pressed Send", "value": I(f["attempted_submit"]), "pending": pending},
             {"label": "Became a lead", "value": I(f["became_lead"])},
         ]},
        {"type": "table", "title": "Where visits come from",
         "definition": "GA4's default channel for each session (last click). Leads are credited to the session they happened in.",
         "columns": [{"key": "channel", "label": "Channel"}, {"key": "source", "label": "Source"},
                     {"key": "sessions", "label": "Sessions", "numeric": True}, {"key": "engaged_sessions", "label": "Engaged", "numeric": True},
                     {"key": "blog_post_views", "label": "Blog post views", "numeric": True}, {"key": "leads", "label": "Leads", "numeric": True}],
         "rows": rows(r["channels"], {"sessions", "engaged_sessions", "blog_post_views", "leads"})},
        {"type": "table", "title": "Pages",
         "definition": "Views of each page, how many sessions started there, and leads from sessions that started there.",
         "columns": [{"key": "page_path", "label": "Page"}, {"key": "page_views", "label": "Views", "numeric": True},
                     {"key": "visitors", "label": "Visitors", "numeric": True}, {"key": "landing_sessions", "label": "Landed here", "numeric": True},
                     {"key": "leads_from_landing", "label": "Leads", "numeric": True}],
         "rows": rows(r["pages"], {"page_views", "visitors", "landing_sessions", "leads_from_landing"})},
        {"type": "table", "title": "Sessions by host",
         "definition": "Anything other than enlightenedinsights.org is test traffic from local development or preview deployments. It is included in every number above.",
         "columns": [{"key": "hostname", "label": "Host"}, {"key": "sessions", "label": "Sessions", "numeric": True},
                     {"key": "page_views", "label": "Page views", "numeric": True}, {"key": "leads", "label": "Leads", "numeric": True},
                     {"key": "first_seen", "label": "First seen"}, {"key": "last_seen", "label": "Last seen"}],
         "rows": rows(hosts, {"sessions", "page_views", "leads"})},
        {"type": "table", "title": "Events received",
         "definition": "Every event name in the export for this period, across all hosts.",
         "columns": [{"key": "event_name", "label": "Event"}, {"key": "events", "label": "Count", "numeric": True},
                     {"key": "first_seen", "label": "First seen"}, {"key": "last_seen", "label": "Last seen"}],
         "rows": sorted(events.values(), key=lambda e: -e["events"])},
    ],
    "notes": [
        "The three middle funnel steps, blog read depth and CTA clicks are not collected yet. They start once the site change is live and the GTM import is published.",
        "Test traffic is included: %d of %d sessions started on localhost or a preview deployment." % (test_sessions, I(t["sessions"])),
        "The export also holds a second page-view event named 'pageview', a duplicate of 'page_view'. Only 'page_view' is counted here.",
        "The BigQuery export starts on %s. GA4 itself holds older data that is not in this page." % start.strftime("%B %-d, %Y"),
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
