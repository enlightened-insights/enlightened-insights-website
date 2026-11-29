-- Sessions and leads by GA4 default channel group and source (session-scoped last click).
{{base}}
SELECT channel, source, medium,
  COUNT(*) AS sessions,
  COUNTIF(engaged) AS engaged_sessions,
  SUM(blog_post_views) AS blog_post_views,
  SUM(leads) AS leads
FROM sessions
GROUP BY channel, source, medium
ORDER BY sessions DESC, source
