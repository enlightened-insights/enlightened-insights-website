-- Daily totals. Leads = generate_lead events (the conversion in event-contract.json).
{{base}}
SELECT
  FORMAT_DATE('%Y-%m-%d', session_date) AS date,
  COUNT(*) AS sessions,
  COUNT(DISTINCT user_pseudo_id) AS visitors,
  SUM(page_views) AS page_views,
  SUM(blog_post_views) AS blog_post_views,
  SUM(leads) AS leads
FROM sessions
GROUP BY date
ORDER BY date
