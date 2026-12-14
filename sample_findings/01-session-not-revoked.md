# Refresh token survives logout
Severity: medium
Affected: web app 2.4.1
Root cause: logout does not revoke refresh token server-side
Impact: a stolen refresh cookie keeps working after the user logs out.

## Proof of concept
1. Log in, copy the refresh cookie.
2. Log out.
3. Replay the cookie against the refresh endpoint; a new access token is issued.
