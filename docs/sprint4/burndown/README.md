# Sprint 3 burndown evidence

This is a retrospective reconstruction of **recorded Jira workflow**, exported November 30, 2026. It does not infer when code was actually finished or independently accepted.

## Findings

- Sprint ID 4, board 1, TRIVIA Sprint 3. All report times use America/Denver.
- Start: November 1, 2026 at 14:10:04.729 MST. Planned end: November 15 at 00:00 MST. Actual closure: November 15 at 00:01:44.268 MST.
- Initial scope: 12 issues, all unfinished. Twelve issues were added November 2, bringing scope to 24. No removal from this sprint was observed in the retrieved records.
- At closure: 17 Done and 7 unfinished (70.8% of the final issue count Done). The seven remaining issues were recorded Done later on November 15; they are excluded from the in-sprint completion count.
- Most status updates occurred near the end. This may reflect either concentrated delivery or delayed tracker updates; Jira alone cannot distinguish these explanations.

## Source and reconstruction

Site: https://uvu-team-6-trivia.atlassian.net. Sprint metadata came from the board's closed-sprint listing. The issue query was `project = TRIVIA AND created <= "2026-11-16" ORDER BY key ASC`. All 60 accessible returned issues were examined, including issues currently outside Sprint 3, to detect scope removals. Every issue changelog page was retrieved until its reported total was reached. The export retains summary, creation time, current status/sprint/estimate and all sprint, status and estimate changes; authors and unrelated changes are omitted.

The script reverses recorded changes from the current snapshot to recover creation state, then replays timestamped sprint membership and status events. An issue contributes one unit while it belongs to sprint ID 4 and is not in Done. Reopened issues would add remaining work again. Membership additions and removals change scope at their recorded timestamps. Events after actual closure are excluded from the chart and listed separately. The final 104 seconds after the planned end contain no relevant change; the plotted endpoint uses the planned end with the actual closure count.

The primary unit is **issue count**, not story points: it gives each ticket equal weight and is not an effort/velocity measure. Estimates were entered after the sprint began, so a fixed sum of today's estimates would misrepresent the initial plan. The ideal is a straight line from the initial 12 unfinished issues to zero at the planned end, using elapsed calendar time (not working days). It is deliberately not rebased after additions. The actual line is a step function at exact recorded event times; flat sections mean no recorded change, not an assertion that no work occurred.

Limitations: this export cannot reveal deleted/inaccessible issues, unrecorded changes or the team's actual coding/acceptance dates. No such missing work is invented. Current Done status is never substituted for the status at closure.

## Files and reproduction

- `sprint-3-jira-history.json`: filtered source snapshot, sprint metadata and extraction scope.
- `sprint-3-burndown-events.csv`: chart checkpoints and counts, including individual scope changes.
- `sprint-3-history-audit.csv`: chronological membership/status audit for issues ever observed in Sprint 3, including events outside its window.
- `sprint-3-post-close-completions.csv`: seven recorded completions after closure.
- `summary.json`: calculated totals and timestamps.
- `sprint-3-burndown.png`: chart included in section 2.4 of the cumulative Sprint 4 submission.

From the repository root, using Python 3.9+ with Pillow and IANA timezone data available:

```text
python tools/sprint3_burndown.py
```

This rebuilds the CSVs, summary and chart from the saved snapshot without network access or Jira credentials. It does not edit the Word document. To refresh the evidence, retrieve sprint metadata and all current project issues created before the sprint ended, paginate every changelog, preserve the same snapshot schema and record a new extraction date before rebuilding. Keep previous exports if they support submitted history.

## Capture the next sprint prospectively

1. Agree on start/end dates and the definition of Done. Start the actual Jira sprint and preserve the initial issue list and estimates; flag differences from the course submission deadline.
2. Update statuses when work reaches the agreed state. Record scope additions/removals and estimate changes when they occur; do not backdate or rewrite closed-sprint history.
3. Review/export the native burndown regularly if available. Otherwise preserve timestamped snapshots plus complete issue histories and generate the same issue-count view. Select points only if their historical estimates are available and reconstructed correctly.
4. At closure, export sprint metadata, membership, full histories and the final chart. Report later completions separately and keep source data with the submission. Explain scope changes, uncompleted work and tracker limitations alongside the chart.
