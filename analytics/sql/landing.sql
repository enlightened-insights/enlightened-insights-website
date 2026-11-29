-- Sessions by channel and the page they started on (session-scoped last click).
-- Shows which pages search engines and AI assistants send people to.
{{base}}
SELECT channel, COALESCE(landing_path, '(no page view)') AS landing_path,
  COUNT(*) AS sessions,
  COUNTIF(engaged) AS engaged_sessions,
  SUM(leads) AS leads
FROM sessions
GROUP BY channel, landing_path
ORDER BY channel, sessions DESC, landing_path
