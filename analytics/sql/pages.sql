-- Page views by page, with how many sessions landed there and how many of those sessions produced a lead.
{{base}}
, views AS (
  SELECT page_path, COUNT(*) AS page_views, COUNT(DISTINCT user_pseudo_id) AS visitors
  FROM events WHERE event_name = 'page_view' GROUP BY page_path
), landings AS (
  SELECT landing_path AS page_path, COUNT(*) AS landing_sessions, SUM(leads) AS leads_from_landing
  FROM sessions WHERE landing_path IS NOT NULL GROUP BY landing_path
)
SELECT v.page_path, v.page_views, v.visitors,
  COALESCE(l.landing_sessions, 0) AS landing_sessions,
  COALESCE(l.leads_from_landing, 0) AS leads_from_landing
FROM views v LEFT JOIN landings l USING (page_path)
ORDER BY v.page_views DESC, v.page_path
