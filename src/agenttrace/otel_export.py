"""Export recorded agent events as OpenTelemetry spans."""


def emit_spans(trace, exporter):
    """Export one root span and one child span per event."""

    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.trace import Status, StatusCode

    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))

    tracer = provider.get_tracer("agenttrace")

    try:
        with tracer.start_as_current_span("agent.run") as root:

            root.set_attribute(
                "fixture_id", str(trace.get("fixture_id", ""))
            )

            root.set_attribute(
                "schema_version", int(trace.get("schema_version", 0))
            )

            events = trace.get("events", [])

            root.set_attribute("event_count", len(events))

            for event in events:
                name = str(event.get("step", "step"))

                with tracer.start_as_current_span(name) as span:

                    span.set_attribute("step", name)

                    span.set_attribute(
                        "type", str(event.get("type", ""))
                    )

                    span.set_attribute(
                        "occurrence", int(event.get("occurrence", 0))
                    )

                    duration = event.get("meta", {}).get("duration_ms")

                    if isinstance(duration, (int, float)):
                        span.set_attribute("duration_ms", duration)

                    if "error_code" in event:
                        span.set_status(Status(StatusCode.ERROR))
                    else:
                        span.set_status(Status(StatusCode.OK))

        provider.force_flush()

    finally:
        provider.shutdown()


def collect_spans(trace):
    """Collect exported spans in memory for testing."""

    from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
        InMemorySpanExporter,
    )

    exporter = InMemorySpanExporter()

    emit_spans(trace, exporter)

    return exporter.get_finished_spans()


def export_console(trace):
    """Print exported spans to the terminal."""

    from opentelemetry.sdk.trace.export import ConsoleSpanExporter

    emit_spans(trace, ConsoleSpanExporter())