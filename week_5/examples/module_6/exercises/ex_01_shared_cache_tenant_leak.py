"""Exercise 6.1: Include tenant_id and acl_group in cache key and sort meta dict keys."""
from __future__ import annotations

import hashlib, json


def make_app_cache_key(tenant_id: str, acl_group: str, query: str, meta: dict) -> str:
    # BUG: omits tenant_id/acl_group and uses unsorted json.dumps(meta)!
    return hashlib.sha256(f"{query.strip().lower()}|{json.dumps(meta)}".encode()).hexdigest()


def main() -> None:
    k_acme = make_app_cache_key("acme", "admin", "Q4 rev", {"b": 2, "a": 1})
    k_beta = make_app_cache_key("beta", "admin", "Q4 rev", {"b": 2, "a": 1})
    k_reord = make_app_cache_key("acme", "admin", "Q4 rev", {"a": 1, "b": 2})
    k_view = make_app_cache_key("acme", "viewer", "Q4 rev", {"a": 1, "b": 2})
    assert k_acme != k_beta and k_acme != k_view and k_acme == k_reord, "FAIL: cache key leak or nondeterminism!"
    print("PASS: tenant-isolated, ACL-scoped, deterministic cache keys.")


if __name__ == "__main__":
    main()
