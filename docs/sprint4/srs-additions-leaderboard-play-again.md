# Proposed SRS additions (SRS-G-037..047)

Format: SRS-ID [priority][build] statement. Add under the existing accounts/history category; no new category.

- SRS-G-037 [M][4] A published quiz shall link to its leaderboard, and the leaderboard shall link back to play.
- SRS-G-038 [M][4] The leaderboard shall list only completed, account-linked attempts with 0 <= score <= possible, one best score per player per quiz version, using the server-calculated score.
- SRS-G-039 [M][4] Rows shall be ordered by best score descending; equal scores share a rank (1, 1, 3) with a stable secondary order; pages shall be server-side with 20 rows by default.
- SRS-G-040 [M][4] Each quiz version (hash of its ordered question ids) shall have a separate leaderboard.
- SRS-G-041 [M][4] Rows shall show the profile's normalized display name (username fallback) as plain text and never email, credentials or answer history. Display names are now public.
- SRS-G-042 [M][4] The page shall highlight the current player and show loading, empty, unavailable and failed states.
- SRS-G-043 [M][4] The leaderboard shall respect quiz visibility; hidden quizzes shall behave as missing.
- SRS-G-044 [M][4] Each history entry shall offer Play again, which starts a new attempt with fresh state on the current published quiz and explains changes since the saved result.
- SRS-G-045 [M][4] Deleted, unpublished or inaccessible quizzes shall show an unavailable state and attempts to start them directly shall be rejected.
- SRS-G-046 [M][4] A completed retake shall be a separate history entry and count toward aggregates and leaderboards; a started one shall not.
- SRS-G-047 [M][4] Repeated clicks and failed starts shall not create duplicates or lose the history view; other users' history shall stay denied.
