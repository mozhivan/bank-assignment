"""OpenTelemetry for the backend (plan §5.9, NFR-006): FastAPI, SQLAlchemy and MAF spans,
exported over OTLP/gRPC to the Aspire Dashboard."""

from __future__ import annotations

from agent_framework.observability import configure_otel_providers
from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.trace import TracerProvider

from app.config import Settings
from app.db.engines import Databases


def setup_telemetry(app: FastAPI, settings: Settings, databases: Databases) -> None:
    """Call once per app. MAF's helper owns the providers, so its own spans share them. With no
    endpoint (tests), spans are still recorded in-process, so every request has a trace ID."""
    if not isinstance(trace.get_tracer_provider(), TracerProvider):
        if settings.otel_exporter_otlp_endpoint:
            configure_otel_providers(
                service_name=settings.otel_service_name, otlp_endpoint=settings.otel_exporter_otlp_endpoint
            )
        else:
            trace.set_tracer_provider(TracerProvider())
    FastAPIInstrumentor.instrument_app(app)
    sqlalchemy = SQLAlchemyInstrumentor()
    if not sqlalchemy.is_instrumented_by_opentelemetry:  # the instrumentor is process-wide
        sqlalchemy.instrument(engines=[e.sync_engine for e in databases.engines.values()])


def shutdown_telemetry() -> None:
    provider = trace.get_tracer_provider()
    if hasattr(provider, "shutdown"):
        provider.shutdown()


def current_trace_id() -> str | None:
    """The request's trace ID as 32 hex digits: the ID the trace drawer, the audit log and the
    dashboard share (NFR-006). None outside a recorded span."""
    context = trace.get_current_span().get_span_context()
    return format(context.trace_id, "032x") if context.is_valid else None
