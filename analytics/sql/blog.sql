-- Blog posts: views, visitors, and engagement time.
-- Engagement time is GA4's engagement_time_msec summed over every event on the post's path
-- (time the tab was in the foreground). Per view = that total divided by page views.
{{base}}
SELECT page_path,
  COUNTIF(event_name = 'page_view') AS page_views,
  COUNT(DISTINCT IF(event_name = 'page_view', user_pseudo_id, NULL)) AS visitors,
  CAST(ROUND(SUM(COALESCE(engagement_time_msec, 0)) / 1000) AS INT64) AS engaged_seconds
FROM events
WHERE REGEXP_CONTAINS(page_path, r'^/blog/.+')
GROUP BY page_path
HAVING page_views > 0
ORDER BY page_views DESC, page_path
