-- Sessions by the host they started on. Shows how much test traffic (localhost, preview deployments) is in the totals.
{{base}}
SELECT COALESCE(hostname, '(none)') AS hostname,
  COUNT(*) AS sessions,
  SUM(page_views) AS page_views,
  SUM(leads) AS leads,
  FORMAT_DATE('%Y-%m-%d', MIN(session_date)) AS first_seen,
  FORMAT_DATE('%Y-%m-%d', MAX(session_date)) AS last_seen
FROM sessions
GROUP BY hostname
ORDER BY sessions DESC, hostname
