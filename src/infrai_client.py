"""Small typed-enough HTTP client for the two calls used by this example."""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    pass


@dataclass
class InfraiClient:
    base_url: str = "https://api.infrai.cc/v1"

    def __post_init__(self) -> None:
        key = os.environ.get("INFRAI_API_KEY")
        if not key:
            raise ValueError("INFRAI_API_KEY is required")
        self._key = key

    def request(self, method: str, path: str, *, query: dict[str, str] | None = None,
                body: dict[str, object] | None = None) -> dict[str, object]:
        url = f"{self.base_url}{path}"
        if query:
            url = f"{url}?{urlencode(query)}"
        payload = None if body is None else json.dumps(body).encode()
        for attempt in range(4):
            headers = {"Authorization": f"Bearer {self._key}", "Content-Type": "application/json",
                       "Idempotency-Key": str(uuid.uuid4())}
            request = Request(url, data=payload, headers=headers, method=method)
            try:
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    raw = response.read()
                    retry_after = response.headers.get("Retry-After")
            except HTTPError as error:
                status = error.code
                raw = error.read()
                retry_after = error.headers.get("Retry-After")
            except URLError as error:
                raise InfraiError(f"transport error: {error.reason}") from error
            try:
                envelope = json.loads(raw.decode())
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise InfraiError("service returned a non-JSON response") from error
            if status == 429 and attempt < 3:
                time.sleep(float(retry_after) if retry_after else 2**attempt)
                continue
            if not envelope.get("ok"):
                detail = envelope.get("error") or {"message": "request rejected"}
                raise InfraiError(str(detail))
            if status >= 500:
                raise InfraiError(f"service response: {status}")
            return envelope.get("data") or {}
        raise InfraiError("request retry limit reached")

    def domain_zone(self, domain: str) -> str:
        data = self.request("GET", "/dns/domain/get", query={"domain": domain})
        zone_id = str(data.get("zone_id", ""))
        if not zone_id:
            raise InfraiError("domain has no zone_id")
        return zone_id

    def upsert_record(self, zone_id: str, record_type: str, name: str, content: str) -> dict[str, object]:
        return self.request("PUT", "/dns/record/upsert", body={
            "zone_id": zone_id, "record_type": record_type, "name": name, "content": content,
        })

    def verify_domain(self, domain: str) -> dict[str, object]:
        return self.request("POST", "/email/domain/verify", body={"domain": domain})

    def rotate_dkim(self, domain: str) -> dict[str, object]:
        return self.request("POST", f"/email/domain/rotate_dkim/{domain}")

    def send_follow_up(self, to: str, subject: str, body: str) -> dict[str, object]:
        return self.request("POST", "/email/send", body={
            "to": to, "subject": subject, "body": body,
        })
