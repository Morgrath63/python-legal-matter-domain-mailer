from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .infrai_client import InfraiClient


@dataclass(frozen=True)
class MatterIntake:
    matter_id: str
    recipient: str
    client_name: str
    deadline: str


@dataclass(frozen=True)
class DeliveryPlan:
    subject: str
    body: str
    follow_up: bool


def plan_matter_delivery(matter: MatterIntake) -> DeliveryPlan:
    follow_up = bool(matter.deadline.strip())
    return DeliveryPlan(
        subject=f"Signed document for matter {matter.matter_id}",
        body=(
            f"Hello {matter.client_name},\n\n"
            f"Your signed document for matter {matter.matter_id} is ready. "
            f"The next deadline is {matter.deadline}."
        ),
        follow_up=follow_up,
    )


def onboard_sending_domain(client: InfraiClient, domain: str) -> dict[str, Any]:
    zone = client.add_domain(domain)
    zone_id = str(zone.get("zone_id", ""))
    if not zone_id:
        raise ValueError("domain onboarding did not return zone_id")
    records = (
        ("TXT", domain, "v=spf1 include:infrai.cc ~all"),
        ("CNAME", "_domainkey." + domain, "dkim.infrai.cc"),
        ("TXT", "_dmarc." + domain, "v=DMARC1; p=quarantine"),
    )
    for record_type, name, content in records:
        client.upsert_record(
            {"zone_id": zone_id, "record_type": record_type, "name": name, "content": content},
            f"{domain}:{record_type}:{name}",
        )
    verification = client.verify_email_domain(domain)
    client.rotate_dkim(domain)
    return {"zone_id": zone_id, "verification": verification}


def deliver_signed_document(client: InfraiClient, matter: MatterIntake) -> dict[str, Any]:
    plan = plan_matter_delivery(matter)
    result = client.email_send(
        {"to": matter.recipient, "subject": plan.subject, "body": plan.body},
        f"matter:{matter.matter_id}:signed-document",
    )
    return {"message_id": result.get("message_id"), "follow_up": plan.follow_up}
