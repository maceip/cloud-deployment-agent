"""OpenTelemetry tracing for Cloud Deployment Agent."""

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource, SERVICE_NAME
from opentelemetry.instrumentation.langchain import LangchainInstrumentor
from functools import wraps
import os


def setup_tracing(service_name: str = "cloud-deployment-agent"):
    """Initialize OpenTelemetry tracing."""

    endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")

    resource = Resource.create({
        SERVICE_NAME: service_name,
        "service.version": "1.0.0",
        "deployment.environment": os.getenv("ENVIRONMENT", "development")
    })

    provider = TracerProvider(resource=resource)

    otlp_exporter = OTLPSpanExporter(endpoint=endpoint, insecure=True)
    provider.add_span_processor(BatchSpanProcessor(otlp_exporter))

    trace.set_tracer_provider(provider)

    # Instrument LangChain
    LangchainInstrumentor().instrument()

    return trace.get_tracer(service_name)


def trace_node(node_name: str):
    """Decorator to trace LangGraph nodes."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            tracer = trace.get_tracer("cloud-deployment-agent")
            with tracer.start_as_current_span(
                f"node.{node_name}",
                attributes={"node.name": node_name, "node.type": "langgraph"}
            ) as span:
                try:
                    result = await func(*args, **kwargs)
                    span.set_attribute("node.success", True)
                    return result
                except Exception as e:
                    span.set_attribute("node.success", False)
                    span.record_exception(e)
                    raise
        return wrapper
    return decorator
