# EI website analytics

Tracking contract, GTM import, BigQuery queries and dashboard for enlightenedinsights.org.
Built with the `conversion-analytics` skill (draft in `skill-draft/`).

## Status (2026-11-28)

| Piece | State |
|---|---|
| Event contract 1.0.0 (`event-contract.json`) | written; 15 site events, 25 parameters |
| Site tracking code (branch `analytics/funnel-tracking`) | built; type-check and production build pass; every event seen firing in a local browser. Not committed, not deployed |
| Lead event | tested against a mocked server response only, not a real email send |
| `lead_form_error` with `error_type=server` | not tested |
| GTM import file (`gtm/GTM-PPNFLGWD_import_v1.0.0.json`) | generated, self-check passed. Not imported; GTM has not accepted it yet |
| GA4 key event and custom dimensions | not done (admin steps below) |
| BigQuery queries (`sql/`) | run read-only against the export, 2026-10-18 to 2026-11-27 |
| Dashboard | built from those results; baseline only. Not reconciled against lead emails |

## What the import changes

Adds: 25 data layer variables (`DLV - …`), trigger `CE - Site Events`, tag `GA4 - Site Events`.

Changes:
- `GA4 - Contact Form Submission`: gains six parameters; measurement ID now comes from the `GA4 Measurement ID` variable (same ID).
- `Learn More About Improv`: paused.

Already so: `All Pages` is paused in the exported workspace. GA4 was still receiving its
`pageview` event on 2026-11-25, so that pause has not been published.

Untouched: `GA4 - Configuration`, `Google Ads - Contact Form Conversion`, `Google Tag AW-18133805164`, all triggers.

## To go live

Order does not matter between 1 and 2; the lead and the Ads conversion keep working either way.

1. **Site:** review, commit and merge `analytics/funnel-tracking`, deploy.
2. **GTM import** (steps from Google's "Container export and import" help page):
   Admin → Import Container → Choose container file → `GTM-PPNFLGWD_import_v1.0.0.json` →
   Choose workspace: New → Merge → Overwrite conflicting tags, triggers, and variables →
   Continue. Check the preview: 27 added, 2 modified (3 if this workspace does not already
   have `All Pages` paused), 0 deleted. If it shows anything else, stop. Then Confirm.
3. **GTM Preview** on the live site. For a few events check the GA4 tag fires once, with
   the right name, and that parameters the event does not use are not sent. That last
   point is inferred GTM behaviour, not confirmed.
4. **Publish** the workspace.
5. **GA4 key event** (Google's "Mark events as key events" page): Admin → Data display →
   Events → find `generate_lead` → click the star.
6. **GA4 custom dimensions** (Admin → Data display → Custom definitions → Custom
   dimensions → Create custom dimensions, scope Event), one per parameter you want in
   GA4's own reports. All 25 fit within the limit of 50:
   `page_type`, `article_slug`, `ai_source`, `landing_page`, `detection_method`, `nav_item`,
   `nav_location`, `link_url`, `link_text`, `link_placement`, `list_position`,
   `cta_placement`, `cta_text`, `cta_service`, `partner_name`, `section_id`,
   `percent_scrolled`, `read_seconds`, `first_field`, `service`, `has_company`,
   `service_prefilled`, `submit_attempts`, `error_type`, `error_fields`.
   Whether BigQuery needs these registered is not stated in Google's schema page; check
   `event_params` after the first day of collection.

## Refresh the dashboard

```bash
python3 -I skill-draft/conversion-analytics/scripts/run-metrics.py analytics/client-config.json analytics/sql analytics/dashboard/metrics.json 20261018 <end YYYYMMDD>
python3 -I analytics/dashboard/shape.py analytics/dashboard/metrics.json analytics/dashboard/dashboard.json
node skill-draft/conversion-analytics/scripts/build-dashboard.cjs analytics/dashboard/dashboard.json analytics/dashboard/ei-website-analytics.html
```

Uses the `bq` CLI's signed-in account with project and location passed explicitly.
Read-only, capped at 100 MB per query (each scans about 75 KB today). Nothing runs on a schedule.

## Stop, revoke, roll back

Nothing here runs on its own. If something needs undoing:

- **Site:** revert the merge of `analytics/funnel-tracking`, or `vercel rollback <previous deployment>` (see `RUNNING.md`).
- **GTM:** `gtm/GTM-PPNFLGWD_before_v1.0.0.json` is the workspace as exported before this
  change. Importing it with Overwrite replaces the workspace contents with that file
  (per Google's import page). Not exercised. It reflects the workspace, including the
  unpublished `All Pages` pause, not necessarily the live version.
- **BigQuery access:** `gcloud auth revoke <account>`; the `ei-website` gcloud configuration
  only stores the account name and project.
- Rolling back never involves deleting GA4 or BigQuery data.

## Open questions

- Test traffic (localhost, Vercel previews: 8 of 46 sessions) is included in every number. Filter it, or keep showing it?
- Consent: every tag has consent "not set". Not reviewed.
- Lead count (2 in the export period) has not been compared with lead emails.
