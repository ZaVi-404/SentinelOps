import base64
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
    OTLPSpanExporter as OTLPGrpcSpanExporter,
)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor

from sentinelops.core.config import Settings

_provider: TracerProvider | None = None
_tracer = trace.get_tracer("sentinelops")


def configure(settings: Settings) -> None:
    global _provider, _tracer
    if _provider is not None or not (settings.otel_enabled or settings.langfuse_tracing_enabled):
        return
    _provider = TracerProvider(
        resource=Resource.create(
            {
                "service.name": settings.app_name.lower().replace(" ", "-"),
                "service.version": "0.1.0",
                "deployment.environment": settings.environment,
            }
        )
    )
    if settings.otel_enabled:
        endpoint = (
            settings.otel_exporter_otlp_endpoint.removeprefix("http://")
            .removeprefix("https://")
            .rstrip("/")
        )
        processor = (
            SimpleSpanProcessor if settings.environment != "production" else BatchSpanProcessor
        )
        _provider.add_span_processor(
            processor(OTLPGrpcSpanExporter(endpoint=endpoint, insecure=True))
        )
    if (
        settings.langfuse_tracing_enabled
        and settings.langfuse_host
        and settings.langfuse_public_key
        and settings.langfuse_secret_key
    ):
        credentials = base64.b64encode(
            f"{settings.langfuse_public_key.get_secret_value()}:{settings.langfuse_secret_key.get_secret_value()}".encode()
        ).decode()
        endpoint = settings.langfuse_host.rstrip("/") + "/api/public/otel/v1/traces"
        _provider.add_span_processor(
            BatchSpanProcessor(
                OTLPSpanExporter(
                    endpoint=endpoint, headers={"Authorization": f"Basic {credentials}"}
                )
            )
        )
    trace.set_tracer_provider(_provider)
    _tracer = trace.get_tracer("sentinelops")


@contextmanager
def span(name: str, attributes: dict[str, Any] | None = None) -> Iterator[Any]:
    with _tracer.start_as_current_span(name) as current:
        if attributes:
            for key, value in attributes.items():
                if value is not None:
                    current.set_attribute(key, str(value))
        yield current


def shutdown() -> None:
    if _provider is not None:
        _provider.shutdown()
