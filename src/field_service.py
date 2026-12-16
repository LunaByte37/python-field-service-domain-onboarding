from __future__ import annotations

from dataclasses import dataclass, field

from infrai_client import InfraiClient, InfraiError


@dataclass
class WorkOrder:
    order_id: str
    customer_email: str
    photo_urls: list[str] = field(default_factory=list)
    dispatch_status: str = "unassigned"
    technician_follow_up: str = ""


def onboard_sending_domain(client: InfraiClient, domain: str) -> dict[str, object]:
    """Publish the three records, then ask email delivery to verify them."""
    zone_id = client.domain_zone(domain)
    client.upsert_record(zone_id, "TXT", domain, "v=spf1 include:infrai.cc ~all")
    client.upsert_record(zone_id, "CNAME", "_dkim." + domain, "dkim.infrai.cc")
    client.upsert_record(zone_id, "TXT", "_dmarc." + domain, "v=DMARC1; p=quarantine")
    verification = client.verify_domain(domain)
    client.rotate_dkim(domain)
    status = verification.get("status")
    if status != "verified":
        raise InfraiError(f"domain verification status: {status}")
    return {"domain": domain, "zone_id": zone_id, "verification": status}


def send_technician_follow_up(client: InfraiClient, order: WorkOrder) -> dict[str, object]:
    if order.dispatch_status != "complete":
        raise ValueError("follow-up requires a complete work order")
    result = client.send_follow_up(order.customer_email, f"Work order {order.order_id} follow-up",
                                   order.technician_follow_up)
    return {"order_id": order.order_id, "message_id": result.get("message_id")}
