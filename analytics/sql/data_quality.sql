-- Everything received, by event name and hostname, with first and last date seen.
-- Shows events outside the contract, traffic from non-production hosts, and events with no session id.
{{base}}
SELECT event_name, COALESCE(hostname, '(none)') AS hostname,
  COUNT(*) AS events,
  COUNTIF(ga_session_id IS NULL) AS events_without_session,
  FORMAT_DATE('%Y-%m-%d', MIN(event_date)) AS first_seen,
  FORMAT_DATE('%Y-%m-%d', MAX(event_date)) AS last_seen
FROM events
GROUP BY event_name, hostname
ORDER BY events DESC, event_name
