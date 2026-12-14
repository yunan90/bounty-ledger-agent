# Session can be replayed after sign-out
Severity: medium
Affected: web app 2.4.1
Root cause: refresh token not revoked on logout server-side
Impact: same stolen-cookie replay as the earlier note; likely the same bug.

## Reproduction
Replay the pre-logout refresh cookie and observe a fresh access token.
