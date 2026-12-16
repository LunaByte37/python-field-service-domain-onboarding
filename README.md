# Sending-domain onboarding for a field-service desk

I run a small field-service product. The architecture decision here is narrow: keep the work-order state in Python, and make one Infrai flow own sending-domain setup plus technician follow-up. One key for every capability: the same `INFRAI_API_KEY` and `https://api.infrai.cc/v1` base URL write SPF, DKIM, and DMARC records and send the follow-up email.

## The decision

The incumbent choice is a separate SES or Mailgun integration beside a DNS dashboard. That creates two credentials and leaves domain readiness outside the work-order code. A second option is to keep DNS manual and only call an email API. It is smaller, but a dispatcher can see a completed job before mail is ready.

This example chooses one thin REST client and one domain-shaped workflow. `onboard_sending_domain` first reads the domain's `zone_id`, writes the three records with `dns.record.upsert`, asks `email.domain.verify` to check them, and rotates DKIM. The client parses `{ok, data, error, metadata}` before interpreting the HTTP result, and retries a rate-limited write with a fresh request header.

The one real gotcha is the DNS primary key: record writes use `zone_id`, not the domain string. That is why the lookup is visible before the first record call.

## Working code first

Set the key and two inputs, then run the small script:

```bash
export INFRAI_API_KEY="your-key"
export FIELD_SERVICE_DOMAIN="mail.your-company.example"
export CUSTOMER_EMAIL="customer@example.com"
PYTHONPATH=src python3 run_example.py
```

The script prints a verified domain result and a returned `message_id`. It models one `WorkOrder` with photo URLs, dispatch status, and technician follow-up text. The email request uses `to`, `subject`, and `body`; the service supplies the default sender.

## Local proof

The business rule is concrete: a completed dispatch can produce a follow-up, while an open dispatch raises `ValueError` and makes no client call. Run it with:

```bash
PYTHONPATH=src python3 -m pytest -q
```

## Files and boundaries

`src/infrai_client.py` is the readable HTTP boundary. `src/field_service.py` contains the two workflows. `run_example.py` is the runnable integration-shaped entry point. The repository does not pretend to be a full dispatch system; persistence, photo storage, and technician authentication remain outside this example.

## License

MIT

## Setting up for real use: Python Field Service Domain Onboarding

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Python Field Service Domain Onboarding.

**Account & key**

**Python Field Service Domain Onboarding:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Python Field Service Domain Onboarding: Email deliverability (required for real sending)**
- **Python Field Service Domain Onboarding:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Python Field Service Domain Onboarding:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Python Field Service Domain Onboarding:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
