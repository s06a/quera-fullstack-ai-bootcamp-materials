"""Module 6 Demo 1: Deterministic serialization, prefix_hash, and tenant-scoped cache keys."""
from __future__ import annotations

import hashlib, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import LLMResponse, call_llm, estimate_messages_tokens, print_banner


def serialize_stable(obj: dict) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def make_app_cache_key(tenant_id: str, acl_group: str, ver: str, query: str) -> str:
    return hashlib.sha256(f"{tenant_id}|{acl_group}|{ver}|{query.strip().lower()}".encode()).hexdigest()[:16]


def main() -> None:
    print_banner("Cache Breakpoints, Prefix Hash & Tenant Isolation")
    a, b = {"b": 2, "a": 1}, {"a": 1, "b": 2}
    print(f"Stable match={serialize_stable(a) == serialize_stable(b)} | prefix_hash={hashlib.sha256(serialize_stable(a).encode()).hexdigest()[:10]}")
    k1 = make_app_cache_key("acme", "finance", "v3", "Q4 revenue")
    k2 = make_app_cache_key("beta", "finance", "v3", "Q4 revenue")
    print(f"Keys isolated: acme={k1} != beta={k2} ({k1 != k2})")
    resp = call_llm(
        [{"role": "system", "content": "policy_v3"}, {"role": "user", "content": "Hi"}], max_tokens=20,
        mock_fn=lambda m, _t: LLMResponse("Ready.", estimate_messages_tokens(m), 4, 2, 11.0),
    )
    print(f"cached_tokens={resp.cached_tokens} | text={resp.text}")


if __name__ == "__main__":
    main()
