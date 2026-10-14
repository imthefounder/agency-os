---
name: api-security-best-practices
description: imported playbook
triggers: [imported, playbook]
imported_from: SKILL.md
---
# SKILL: API Security Best Practices (the platform Standard)

## Overview
A comprehensive security framework for the platform's backend, focusing on protecting creator earnings, sensitive marketplace transactions, and user data against the OWASP API Top 10.

## 🛡️ The 10-Point Hardening Guide

1. **Object Level Authorization (BOLA)**: Every request must verify that the `requester_id` matches the `owner_id` of the resource (e.g., earnings data, private content).
2. **Broken Authentication**: Use Auth0-grade JWT verification. Rotate signing keys and enforce short-lived access tokens with secure refresh flows.
3. **Broken Object Property Level Authorization**: Prevent "Mass Assignment" by using strict Zod schemas for all inbound POST/PATCH requests.
4. **Unrestricted Resource Consumption**: Implement rate limiting per IP and per `user_id`, especially on cost-heavy AI and brokerage endpoints.
5. **Broken Function Level Authorization**: Enforce RBAC (Creator, Brand, Admin) at the middleware layer before business logic executes.
6. **Unrestricted Access to Sensitive Business Logic**: Protect the "Market-Making" and "Valuation" algorithms behind internal-only routes or high-privilege scopes.
7. **Server-Side Request Forgery (SSRF)**: Sanitize all URLs provided for content fetching or webhooks.
8. **Security Misconfiguration**: Enforce HTTPS-only, set strict CORS policies, and ensure no stack traces are leaked in production responses.
9. **Improper Inventory Management**: Maintain up-to-date OpenAPI/Swagger documentation for all "Shadow APIs" or deprecated endpoints.
10. **Unsafe Consumption of APIs**: Validate all data received from third-party services (auth providers, payment gateways) before persisting.

## Implementation in the platform
- **Middleware**: Use `auth-middleware.ts` to enforce these rules globally.
- **Validation**: Use Zod for all API request bodies.
- **Auditing**: Log all failed authorization attempts to Sentry/Datadog with correlation IDs.

## Instructions for Agents
1. **Sanitize**: Always check for XSS/Injection possibilities in string inputs.
2. **Authenticate**: Never assume a route is safe just because it's not "public".
3. **Validate**: Use `Zod.parse()` on all external payloads immediately upon receipt.
