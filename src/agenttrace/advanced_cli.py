"""Command-line interface for advanced AgentTrace features."""

import argparse

from .root_cause import explain_demo
from .trace import load_trace


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="AgentTrace advanced debugging tools"
    )

    commands = parser.add_subparsers(
        dest="command", required=True
    )

    commands.add_parser(
        "explain",
        help="Find a failure-inducing memory subset"
    )

    telemetry = commands.add_parser(
        "telemetry",
        help="Export recorded events as OpenTelemetry spans"
    )

    telemetry.add_argument(
        "filename",
        help="Path to the recorded JSON trace"
    )

    graph = commands.add_parser(
        "graph",
        help="Demonstrate LangGraph recording and replay"
    )

    graph.add_argument(
        "--output",
        default="graph_trace.json",
        help="Output trace filename"
    )

    args = parser.parse_args(argv)

    if args.command == "explain":
        print(explain_demo())

    elif args.command == "telemetry":
        from .otel_export import export_console

        trace = load_trace(args.filename)
        export_console(trace)

    elif args.command == "graph":
        from .graph_demo import run_graph_demo

        run_graph_demo(args.output)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())