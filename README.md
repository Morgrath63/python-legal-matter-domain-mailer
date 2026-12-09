# Legal matter delivery with one sending-domain flow

The maintainer command is small:

```bash
export INFRAI_API_KEY=your-key
export LEGAL_SENDING_DOMAIN=mail.example.org
export MATTER_RECIPIENT=client@example.org
python3 scripts/run_intake.py
```

It onboards the sending domain, writes SPF, DKIM, and DMARC records, asks the email service to verify the domain, rotates DKIM, then sends a signed-document notice for a legal matter. The same `INFRAI_API_KEY` and `https://api.infrai.cc/v1` base URL cover DNS and email, so the deliverability setup stays in one flow. The script prints the returned `zone_id`, verification data, and `message_id`.

## The request boundary

`src/legal_mailer.py` keeps the business decision visible. A `MatterIntake` contains a matter id, recipient, client name, and deadline. `plan_matter_delivery` schedules the deadline follow-up only when the deadline has content. The email request uses the typed business output and the fields `{to, subject, body}`.

`src/infrai_client.py` is the only HTTP boundary. It reads the bearer key from the environment, sets an explicit method, decodes the `{ok, data, error, metadata}` envelope before deciding what the status means, and retries rate limits with `Retry-After` or exponential delay. Writes carry a stable `Idempotency-Key` header. DNS records use the `zone_id` returned by domain onboarding; SPF and DMARC are TXT records, while DKIM is a CNAME.

## Migration cutover

The incumbent path is SES or Mailgun. Use this checklist while moving a matter queue:

1. Set `INFRAI_API_KEY`, `LEGAL_SENDING_DOMAIN`, and `MATTER_RECIPIENT` in the service environment.
2. Run the script once and confirm the printed `verification.status` and `message_id`.
3. Send a controlled matter notice, then compare delivery events and deadline handling with the incumbent.
4. Move the remaining intake traffic after the controlled notice is accepted.

Rollback is a routing change: stop invoking `deliver_signed_document`, restore the incumbent sender for new notices, and keep the DNS records in place while the cutover is reviewed. The local decision test remains independent of the network.

## Verify locally

The focused test proves the business decision: a populated deadline yields `follow_up=True`, while blank input yields `False`.

```bash
python3 -m pytest -q tests/test_legal_mailer.py
```

The runnable integration-style command is `python3 scripts/run_intake.py`; it needs a real key, a managed domain, and a recipient supplied through the three environment variables above.

## Files

`src/infrai_client.py` contains the concise REST client. `src/legal_mailer.py` contains the matter model and domain workflow. `scripts/run_intake.py` is the executable example. `tests/test_legal_mailer.py` covers the deadline decision.

## License

MIT

## Production notes: Python Legal Matter Domain Mailer

The code stays simple on purpose — here's what to set up before going live: The details below apply to Python Legal Matter Domain Mailer.

**Account & key**

**Python Legal Matter Domain Mailer:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Python Legal Matter Domain Mailer: Email deliverability (required for real sending)**
- **Python Legal Matter Domain Mailer:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Python Legal Matter Domain Mailer:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Python Legal Matter Domain Mailer:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
