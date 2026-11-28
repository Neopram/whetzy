"""The script-only administration routes must never regress to a plain shared key."""
from __future__ import annotations

from fastapi.routing import APIRoute

from app.main import app


EXPECTED_PROTECTED_ROUTE_COUNTS = {
    "app.api.v1.endpoints.content": 5,
    "app.api.v1.endpoints.analytics": 4,
    "app.api.v1.endpoints.push": 1,
}
HMAC_GUARD_NAMES = {"_require_admin_key", "_require_admin"}


def test_all_script_admin_routes_have_an_explicit_hmac_dependency() -> None:
    discovered: dict[str, list[APIRoute]] = {
        module: [] for module in EXPECTED_PROTECTED_ROUTE_COUNTS
    }
    for route in app.routes:
        if not isinstance(route, APIRoute):
            continue
        module = getattr(route.endpoint, "__module__", "")
        if module in discovered:
            discovered[module].append(route)

    for module, expected_count in EXPECTED_PROTECTED_ROUTE_COUNTS.items():
        routes = discovered[module]
        guarded = [
            route
            for route in routes
            if any(
                getattr(dependency.call, "__name__", "") in HMAC_GUARD_NAMES
                for dependency in route.dependant.dependencies
            )
        ]
        assert len(guarded) == expected_count, (
            f"{module}: expected {expected_count} script-admin routes with HMAC "
            f"dependencies, found {len(guarded)} of {len(routes)} routes"
        )
