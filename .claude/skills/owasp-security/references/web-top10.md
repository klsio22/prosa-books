# OWASP Top 10 2025 (web applications): audit checklist

Source: https://top10.owasp.org/2025 (checked 13/12/2026). Mark each item OK / FALHA / N/A with evidence (file:line or command output).

## A01:2025 Broken Access Control
- Every route/endpoint checks authorization server-side; default is deny.
- Object-level checks: a user cannot read/change another user's record by changing an ID.
- No privilege escalation via parameters, cookies, JWT claims or hidden fields.
- CORS not `*` with credentials; directory listing off; CSRF protection on state-changing requests.

## A02:2025 Security Misconfiguration
- Debug off, no default accounts/passwords, no sample apps in production.
- Security headers present (CSP, HSTS, X-Content-Type-Options, frame-ancestors/X-Frame-Options).
- Error pages do not leak stack traces, versions or paths.
- Cloud/storage buckets and containers not public by accident; least-privilege service accounts.

## A03:2025 Software Supply Chain Failures
- Dependencies pinned, lockfile committed, no abandoned or typo-squatted packages.
- Known-vulnerability scan run (`npm audit`, `pip-audit`, `composer audit`, Dependabot or similar).
- CI/CD and build scripts do not download and execute unverified code (`curl | sh`).
- Third-party actions/images pinned by version or digest.

## A04:2025 Cryptographic Failures
- TLS everywhere; no sensitive data over HTTP.
- Passwords with Argon2id/bcrypt/scrypt; no MD5/SHA1 for security purposes.
- Secrets not in the repo or history (`git log -p | grep` for keys/tokens); `.env` ignored.
- Random tokens from a CSPRNG; keys not hard-coded.

## A05:2025 Injection
- SQL/NoSQL via parameterized queries/ORM only; no string-built queries.
- No shell commands built from input (`os.system`, `shell=True`, backticks).
- Output encoded per context (XSS); templates auto-escape; no `innerHTML`/`dangerouslySetInnerHTML` with user data.
- Server-side input validation with allow-lists.

## A06:2025 Insecure Design
- Abuse cases considered per feature (repetition, step skipping, other users' IDs).
- Rate limits and quotas on sensitive flows (signup, reset, checkout, OTP).
- Trust boundaries documented; sensitive operations require re-authentication.

## A07:2025 Authentication Failures
- Brute-force protection (rate limit/lockout); generic login error messages.
- Secure session cookies (HttpOnly, Secure, SameSite); session rotated on login; logout invalidates.
- Password reset tokens single-use, short-lived; MFA where the risk justifies (ASVS L2).

## A08:2025 Software or Data Integrity Failures
- No deserialization of untrusted data (pickle, PHP unserialize, Java native).
- Updates, plugins and downloads verified (checksum/signature).
- Critical data changes validated server-side (prices, roles, quantities).

## A09:2025 Security Logging and Alerting Failures
- Security events logged (auth failures, access denied, validation failures) with timestamp and user.
- Logs contain no passwords, tokens or unnecessary personal data (LGPD).
- Someone/something would notice an attack (alert, review routine).

## A10:2025 Mishandling of Exceptional Conditions
- Errors fail closed (deny on exception), never fail open.
- Exceptions handled at boundaries; generic message to the user, detail in server logs.
- Partial failures roll back (transactions); timeouts and resource exhaustion handled.
