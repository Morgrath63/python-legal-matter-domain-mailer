from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


class InfraiError(Exception):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, base_url: str = "https://api.infrai.cc/v1") -> None:
        key = os.environ.get("INFRAI_API_KEY")
        if not key:
            raise ValueError("INFRAI_API_KEY is required")
        self.base_url = base_url.rstrip("/")
        self.key = key

    def request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        query: dict[str, str] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"
        headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        body = json.dumps(payload).encode() if payload is not None else None
        for attempt in range(4):
            request = urllib.request.Request(url, data=body, headers=headers, method=method)
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    status = response.status
                    raw = response.read().decode()
            except urllib.error.HTTPError as error:
                status = error.code
                raw = error.read().decode()
                if status == 429 and attempt < 3:
                    delay = int(error.headers.get("Retry-After", "0")) or 2**attempt
                    time.sleep(delay)
                    continue
            except urllib.error.URLError:
                if attempt == 3:
                    raise
                time.sleep(2**attempt)
                continue
            envelope = json.loads(raw)
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            if status >= 500:
                raise InfraiError("UPSTREAM_ERROR", envelope.get("error"), status)
            return envelope.get("data") or {}
        raise RuntimeError("request retry limit reached")

    def email_send(self, payload: dict[str, Any], key: str) -> dict[str, Any]:
        return self.request("POST", "/email/send", payload, idempotency_key=key)

    def add_domain(self, domain: str) -> dict[str, Any]:
        return self.request("POST", "/dns/domain/add", {"domain": domain}, idempotency_key=f"domain:{domain}")

    def upsert_record(self, payload: dict[str, Any], key: str) -> dict[str, Any]:
        return self.request("PUT", "/dns/record/upsert", payload, idempotency_key=key)

    def verify_email_domain(self, domain: str) -> dict[str, Any]:
        return self.request("POST", "/email/domain/verify", {"domain": domain})

    def rotate_dkim(self, domain: str) -> dict[str, Any]:
        return self.request("POST", f"/email/domain/rotate_dkim/{domain}")
