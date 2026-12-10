"""Shared fixtures for the generated API tests."""

from collections.abc import Iterator

import opentelemetry.metrics._internal as otel_metrics_internal
import pytest
from api.routers.api.internal.health import draining
from env.telemetry import env as telemetry_env
from fastapi import FastAPI
from fastapi.testclient import TestClient
from mistralai_capabilities.fastapi.hooks import FastAPIHooks
from opentelemetry.instrumentation.httpx import (
    HTTPX2ClientInstrumentor,
    HTTPXClientInstrumentor,
)
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader

telemetry_env.telemetry_enabled = False


def build_app(
    *,
    hooks: FastAPIHooks | None = None,
    routers: str = "api.routers",
    prefix: str = "",
) -> FastAPI:
    # Importing api.main constructs its module-level app, so do it only after telemetry is disabled.
    from api.main import create_app

    app = create_app(hooks=hooks if hooks is not None else FastAPIHooks.empty())
    if routers != "api.routers" or prefix:
        from mistralai_capabilities.fastapi.routing import create_api_router

        app.router.routes.clear()
        app.include_router(create_api_router(routers, prefix=prefix))
    app.dependency_overrides[draining] = lambda: False
    return app


@pytest.fixture
def client() -> TestClient:
    return TestClient(build_app())


class _TotalingMetricReader(InMemoryMetricReader):
    """Sums one metric's measurements, optionally narrowed to an attribute subset."""

    def total(self, name: str, attrs: dict[str, str] | None = None) -> int:
        data = self.get_metrics_data()
        if data is None:
            return 0
        total = 0
        for resource_metrics in data.resource_metrics:
            for scope_metrics in resource_metrics.scope_metrics:
                for metric in scope_metrics.metrics:
                    if metric.name != name:
                        continue
                    for point in getattr(metric.data, "data_points", []):
                        if attrs is not None and not all(
                            point.attributes.get(key) == value for key, value in attrs.items()
                        ):
                            continue
                        total += getattr(point, "count", None) or getattr(point, "value", 0)
        return total


@pytest.fixture
def metric_reader(monkeypatch: pytest.MonkeyPatch) -> Iterator[_TotalingMetricReader]:
    """Collect the process's metrics for one test.

    The app's own `configure_metrics` keeps a provider that is already installed, so the test
    installs this reader's as the global one. OpenTelemetry allows the global to be set once per
    process, so the fixture swaps the internal module global instead, and restores it after.

    The httpx instrumentors capture the provider at instrumentation time and never re-read the
    global, so each test leaves them uninstalled: the next app build instruments them against
    that test's own provider.
    """
    instrumentors = (HTTPXClientInstrumentor(), HTTPX2ClientInstrumentor())
    for instrumentor in instrumentors:
        instrumentor.uninstrument()
    reader = _TotalingMetricReader()
    provider = MeterProvider(metric_readers=[reader])
    monkeypatch.setattr(otel_metrics_internal, "_METER_PROVIDER", provider)
    try:
        yield reader
    finally:
        provider.shutdown()
        for instrumentor in instrumentors:
            instrumentor.uninstrument()
