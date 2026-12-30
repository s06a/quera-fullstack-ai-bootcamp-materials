"""Exercise 6.1: Fix Tenant/ACL Cache Leakage & Nondeterministic Key Order.

Why this matters:
- Missing `tenant_id` or `acl_group` in an application cache key serves Tenant A's private answer
  to Tenant B (or an admin answer to a viewer), while unsorted dict JSON causes needless cache misses.

The catch:
- Three separate invariants must hold at once:
  1. Same query across different tenants -> DIFFERENT keys.
  2. Same tenant across different ACL groups (`admin` vs. `viewer`) -> DIFFERENT keys.
  3. Same tenant/ACL/query with `{"b": 2, "a": 1}` vs. `{"a": 1, "b": 2}` -> IDENTICAL keys.

Wrong (current bug) vs. Right (expected fix):
- Wrong: hashing only `query.strip().lower()` and unsorted `json.dumps(meta)`.
- Right: hashing `tenant_id`, `acl_group`, `query.strip().lower()`, and
  `json.dumps(meta, sort_keys=True, separators=(",", ":"))`.

What you should understand & how to verify:
- Caching must optimize performance without ever crossing tenant or permission boundaries.
- Run this script: assertions verify tenant isolation, ACL isolation, and key-order determinism.
"""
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
    print(
        f"\n  ✓ PASS  Exercise 6.1: Tenant-Scoped Cache Keys\n"
        f"  {'─' * 52}\n"
        f"    acme_admin  : {k_acme[:16]}...\n"
        f"    beta_admin  : {k_beta[:16]}... (isolated)\n"
        f"    acme_viewer : {k_view[:16]}... (ACL scoped)\n"
        f"    reordered   : identical hash"
    )


if __name__ == "__main__":
    main()
