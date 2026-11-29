-- Lead funnel, counted in sessions. An open funnel: each step counts every session
-- that did that step, whether or not it did the earlier ones.
{{base}}
SELECT
  COUNT(*) AS sessions,
  COUNTIF(clicked_cta OR saw_form) AS reached_cta_or_form,
  COUNTIF(started_form) AS started_form,
  COUNTIF(attempted_submit) AS attempted_submit,
  COUNTIF(became_lead) AS became_lead
FROM sessions
