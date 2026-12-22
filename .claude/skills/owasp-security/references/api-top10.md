# OWASP API Security Top 10 2023: audit checklist

Source: https://api-security.owasp.org/editions/2023/en/0x11-t10 (checked 13/12/2026).

## API1:2023 Broken Object Level Authorization
- Every endpoint receiving an object ID checks the caller owns/may access that object.

## API2:2023 Broken Authentication
- Standard auth (OAuth2/OIDC, well-tested libraries); tokens validated (signature, expiry, audience); rate-limited login.

## API3:2023 Broken Object Property Level Authorization
- Responses return only allowed fields (no over-exposure); requests cannot set protected fields (no mass assignment: explicit allow-list of writable fields).

## API4:2023 Unrestricted Resource Consumption
- Pagination with max page size; request size, rate and timeout limits; limits on expensive operations (uploads, reports, LLM calls).

## API5:2023 Broken Function Level Authorization
- Admin/privileged functions check role server-side; no "hidden" admin endpoints relying on obscurity.

## API6:2023 Unrestricted Access to Sensitive Business Flows
- Flows that can be abused in bulk (purchase, signup, voting, coupons) have anti-automation limits.

## API7:2023 Server Side Request Forgery
- Outbound URLs from user input are validated against an allow-list; internal addresses/metadata endpoints blocked; redirects not followed blindly.

## API8:2023 Security Misconfiguration
- CORS restricted; HTTPS only; verbose errors off; unnecessary HTTP methods disabled; security headers.

## API9:2023 Improper Inventory Management
- Documented list of endpoints and versions (OpenAPI); old/debug versions retired; no forgotten staging APIs exposed.

## API10:2023 Unsafe Consumption of APIs
- Responses from third-party APIs validated and treated as untrusted input; TLS verified; timeouts set.
