# Resend Mail

Resend as a first-class **Email Account service** for Frappe. Pick *Resend* as the Service on an
Email Account and everything that sends through an Email Account (Notifications, workflow alerts,
Auto Email Reports, Email Queue) goes out through Resend, with delivery results written back.

## Setup

1. In Resend: verify your sending domain, create an API key.
2. Email Account → Service **Resend** → enter the address and the API key (the Password field is
   relabelled *API Key*). Host, port, TLS and the `resend` login are filled in for you.
3. Save. The form then shows this account's **Webhook URL**. In Resend → Webhooks, add it, select the
   `email.*` events, and paste the signing secret (`whsec_...`) into *Webhook Signing Secret*.

Add one Email Account per API key / sending domain; each has its own URL and secret.

## What the webhook does

Events are verified, then matched to the Email Queue row the mail came from (Message-ID first, else
recipient within the last 7 days). The result is written to:

- **Email Queue** → *Resend delivery* section (Resend Email ID, Status, Detail).
- **Communication → Delivery Status**: Sent, Delayed, Opened, Clicked, Soft-Bounced, Bounced,
  Marked As Spam, Error, Rejected. A worse status is never replaced by a better one, so a late
  `delivered` cannot hide a bounce.
- **Resend Event Log**: every event, including unmatched ones, kept 90 days (Log Settings).

## How this differs from [NagariaHussain/resend_integration](https://github.com/NagariaHussain/resend_integration)

| | resend_integration | Resend Mail |
|---|---|---|
| Integrates as | Separate app with its own send path (`send_resend_emails`) | An **Email Account service**; Frappe's normal sending is used |
| Who can use it | Code that calls its API, Resend Broadcast Email | Anything that uses an Email Account, with no code changes |
| Transport | Resend HTTP API via the `resend` SDK | Resend SMTP relay (`smtp.resend.com`); no SDK |
| Configuration | One global *Resend Settings* (single key) | Per Email Account, so several keys and domains coexist |
| Delivery tracking | Its own *Resend Email Record* doctype | Native **Email Queue** and **Communication Delivery Status** |
| Webhook secret | One global secret | One per account, on the account; URL carries the account |
| Signature check | `svix` package | Built in (HMAC, 5-minute tolerance, rotation-safe); no extra dependency |
| Duplicates / retries | Not handled | Idempotent on the delivery id; out-of-order events can't downgrade status |
| Audit | None | *Resend Event Log* with outcome and payload |
| Not included | | Broadcast emails and templates (use Frappe's Newsletter, or that app alongside) |
