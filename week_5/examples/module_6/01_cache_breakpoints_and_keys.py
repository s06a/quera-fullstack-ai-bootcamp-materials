"""Module 6 Demo 1: Deterministic Serialization, `prefix_hash` & Tenant-Scoped Keys.

Why this matters:
- Silent nondeterminism (unsorted dict keys) kills KV-cache hit rates, while missing tenant/ACL
  scoping in app-level response caches leaks one customer's data to another.

The catch:
- Two completely separate caching layers have different safety rules:
  * Provider KV prefix cache: safe to share globally immutable policies—log `prefix_hash` so
    alerts fire immediately if a deploy rotates the prefix. (Note: `cached_tokens` may print `0`
    on this tiny call due to provider minimum cache lengths.)
  * Application response cache: MUST include `tenant_id`, `acl_group`, and `ver` in the hash key!

Wrong vs. Right:
- Wrong: unsorted `json.dumps(obj)` prefixes and cache keys based only on `query`.
- Right: `sort_keys=True` compact JSON for stable prefixes, plus tenant/ACL/version-scoped SHA-256
  keys for app-level caching.

What this demo does & what to look for:
- Proves insertion-order dicts produce identical `prefix_hash`, confirms `acme` and `beta` get
  different cache keys for the same query, and logs `cached_tokens` from a minimal live call.
"""
from __future__ import annotations

import hashlib, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm_client import call_llm, format_status, print_banner, print_kv, print_section, print_table


def serialize_stable(obj: dict) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def make_app_cache_key(tenant_id: str, acl_group: str, ver: str, query: str) -> str:
    return hashlib.sha256(f"{tenant_id}|{acl_group}|{ver}|{query.strip().lower()}".encode()).hexdigest()[:16]


def main() -> None:
    print_banner("Cache Breakpoints, Prefix Hash & Tenant Isolation")
    a, b = {"b": 2, "a": 1}, {"a": 1, "b": 2}
    print_section("Deterministic Prefix Serialization")
    print_kv("Order-independent", format_status(serialize_stable(a) == serialize_stable(b), "MATCH", "MISMATCH"))
    print_kv("prefix_hash", hashlib.sha256(serialize_stable(a).encode()).hexdigest()[:10])
    k1 = make_app_cache_key("acme", "finance", "v3", "Q4 revenue")
    k2 = make_app_cache_key("beta", "finance", "v3", "Q4 revenue")
    print_section("Tenant-Scoped Cache Keys")
    print_table(
        ["Tenant", "ACL", "Version", "Query", "SHA-256 Key (16c)"],
        [
            ["acme", "finance", "v3", "Q4 revenue", k1],
            ["beta", "finance", "v3", "Q4 revenue", k2],
        ],
        ["<", "<", "<", "<", "<"],
    )
    print_kv("Isolated?", format_status(k1 != k2, "YES", "LEAK"))
    resp = call_llm(
        [{"role": "system", "content": "policy_v3"}, {"role": "user", "content": "Hi"}],
        max_tokens=20,
    )
    print_section("Minimal Live Call")
    print_kv("cached_tokens", resp.cached_tokens)
    print_kv("reply", resp.text.strip())


if __name__ == "__main__":
    main()
