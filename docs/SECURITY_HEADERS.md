# Web Security Headers (GL02)

This project sets baseline security headers via `apps/web/next.config.mjs`.

## Included
- Content-Security-Policy (CSP)
- X-Frame-Options: DENY
- X-Content-Type-Options: nosniff
- Referrer-Policy: strict-origin-when-cross-origin
- Permissions-Policy: (safe defaults)
- Strict-Transport-Security (prod only)

## CSP notes
The CSP in GL02 is a "compatibility-first" policy that keeps the app working with Next.js and map libraries.
If you want a strict CSP (no `unsafe-inline` / no `unsafe-eval`), implement **nonce-based CSP** using middleware
(as described in Next.js CSP guides), and update the CSP directives accordingly.

## Hardening checklist
1) Add per-request `nonce` in middleware and apply it to scripts.
2) Remove `unsafe-inline` and `unsafe-eval` once verified.
3) Restrict `connect-src` to only your API/Auth domains.
4) If you embed external tiles, allowlist their domains in `img-src` and `connect-src`.
