-- Semantic layer v1.1.0 (matches event-contract.json 1.1.0).
-- Shared by every metric query: the runner pastes this in place of {{base}}.
-- Reads daily export tables only (events_YYYYMMDD); intraday tables are excluded
-- because their suffix does not sort inside the date range.
-- Dates are the GA4 property's timezone (America/Toronto), as exported.
WITH events AS (
  SELECT
    PARSE_DATE('%Y%m%d', event_date) AS event_date,
    event_timestamp,
    event_name,
    user_pseudo_id,
    (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'ga_session_id') AS ga_session_id,
    (SELECT value.string_value FROM UNNEST(event_params) WHERE key = 'session_engaged') AS session_engaged,
    -- Foreground time GA4 attaches to engagement events; summed per page it is GA4's engagement time.
    (SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'engagement_time_msec') AS engagement_time_msec,
    REGEXP_EXTRACT((SELECT value.string_value FROM UNNEST(event_params) WHERE key = 'page_location'), r'^https?://([^/?#]+)') AS hostname,
    -- Path without query string or fragment; trailing slash removed so /blog/ and /blog are one page.
    COALESCE(NULLIF(RTRIM(REGEXP_EXTRACT((SELECT value.string_value FROM UNNEST(event_params) WHERE key = 'page_location'), r'^https?://[^/?#]+([^?#]*)'), '/'), ''), '/') AS page_path,
    session_traffic_source_last_click.cross_channel_campaign.default_channel_group AS channel,
    session_traffic_source_last_click.cross_channel_campaign.source AS source,
    session_traffic_source_last_click.cross_channel_campaign.medium AS medium,
    -- Contract parameters. Numbers can arrive as int or string, so read both.
    ARRAY(
      SELECT AS STRUCT key, COALESCE(value.string_value, CAST(value.int_value AS STRING), CAST(value.double_value AS STRING)) AS value
      FROM UNNEST(event_params)
      WHERE key IN ('page_type', 'article_slug', 'ai_source', 'section_id', 'percent_scrolled', 'cta_placement',
                    'service', 'error_type', 'error_fields', 'link_placement', 'link_url', 'nav_item', 'partner_name')
    ) AS p
  FROM `{{project}}.{{dataset}}.events_*`
  WHERE _TABLE_SUFFIX BETWEEN @start_date AND @end_date
),
sessions AS (
  -- One row per session. A session is a visitor id plus GA4's session id.
  -- Events with no session id (for example where consent is denied) are left out
  -- here and counted in data_quality.sql.
  SELECT
    user_pseudo_id,
    ga_session_id,
    MIN(event_date) AS session_date,
    -- Host the session started on. Anything other than the live domain is test traffic.
    ARRAY_AGG(hostname IGNORE NULLS ORDER BY event_timestamp LIMIT 1)[SAFE_OFFSET(0)] AS hostname,
    ARRAY_AGG(IF(event_name = 'page_view', page_path, NULL) IGNORE NULLS ORDER BY event_timestamp LIMIT 1)[SAFE_OFFSET(0)] AS landing_path,
    -- Attribution is session-scoped last click, as GA4 exports it.
    COALESCE(MAX(channel), '(not set)') AS channel,
    COALESCE(MAX(source), '(not set)') AS source,
    COALESCE(MAX(medium), '(not set)') AS medium,
    MAX(session_engaged) = '1' AS engaged,
    COUNTIF(event_name = 'page_view') AS page_views,
    COUNTIF(event_name = 'page_view' AND REGEXP_CONTAINS(page_path, r'^/blog/.+')) AS blog_post_views,
    -- AI-referred: the site's own ai_referral event, or an AI assistant as the session source.
    LOGICAL_OR(event_name = 'ai_referral'
               OR REGEXP_CONTAINS(LOWER(COALESCE(source, '')), r'chatgpt|openai|perplexity|gemini|copilot|claude')) AS ai_referred,
    -- Lead funnel steps (contract 1.0.0).
    LOGICAL_OR(event_name = 'cta_click') AS clicked_cta,
    LOGICAL_OR(event_name = 'section_view' AND (SELECT value FROM UNNEST(p) WHERE key = 'section_id') = 'contact') AS saw_form,
    LOGICAL_OR(event_name = 'lead_form_start') AS started_form,
    LOGICAL_OR(event_name = 'lead_form_submit') AS attempted_submit,
    LOGICAL_OR(event_name = 'generate_lead') AS became_lead,
    COUNTIF(event_name = 'generate_lead') AS leads,
    COUNTIF(event_name = 'article_read') AS article_reads
  FROM events
  WHERE ga_session_id IS NOT NULL
  GROUP BY user_pseudo_id, ga_session_id
)
