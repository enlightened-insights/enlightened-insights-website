-- Period totals. Visitors are distinct browser ids over the whole period, so they do not sum from daily rows.
{{base}}
SELECT
  COUNT(*) AS sessions,
  COUNT(DISTINCT user_pseudo_id) AS visitors,
  COUNTIF(engaged) AS engaged_sessions,
  SUM(page_views) AS page_views,
  SUM(blog_post_views) AS blog_post_views,
  COUNTIF(blog_post_views > 0) AS sessions_with_blog_view,
  SUM(article_reads) AS article_reads,
  COUNTIF(ai_referred) AS ai_referred_sessions,
  SUM(leads) AS leads,
  COUNTIF(became_lead) AS sessions_with_lead
FROM sessions
