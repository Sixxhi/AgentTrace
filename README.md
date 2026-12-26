# AgentTrace

Record AI agent executions, reproduce failures offline, detect regressions, and isolate failure-inducing context.

[![AgentTrace CI](https://github.com/Sixxhi/AgentTrace/actions/workflows/ci.yml/badge.svg)](https://github.com/Sixxhi/AgentTrace/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Tests](https://img.shields.io/badge/Tests-61%20Passed-brightgreen)
![License](https://img.shields.io/badge/License-MIT-green)

## Overview

AgentTrace is a Python developer toolkit for debugging, testing, and observing AI agents.

AI agent failures can be difficult to reproduce because model responses, tool outputs, and execution paths may change between runs. AgentTrace addresses this problem by recording model and tool interactions at the execution boundary and allowing developers to reproduce recorded behavior without calling live providers.

It also supports regression evaluation, LangGraph integration, OpenTelemetry export, pytest integration, and root-cause isolation through controlled re-execution.

All included demonstrations run locally using synthetic providers without requiring API keys or paid model access.

## Key Features

| Feature | Description |
| --- | --- |
| Execution Recording | Capture model and tool interactions in versioned JSON traces |
| Offline Replay | Reproduce recorded executions without live provider calls |
| Regression Evaluation | Detect schema and behavioral regressions |
| LangGraph Integration | Record and replay instrumented graph-based agent workflows |
| OpenTelemetry Export | Convert recorded execution events into structured telemetry spans |
| Pytest Integration | Use reusable fixtures for automated agent testing |
| Root-Cause Analysis | Isolate failure-inducing context through controlled re-execution |
| Privacy Protection | Input allowlisting, credential-field detection, and exception-message exclusion |
| Command-Line Interface | Run recording, replay, evaluation, graph, explanation, and telemetry demonstrations |
| Continuous Integration | Automated testing across Python 3.10 through 3.14 |

## The Problem

Agent failures are difficult to reproduce. Models are not always deterministic, and a second live execution may follow a different path.

AgentTrace separates three debugging workflows:

- **Offline replay:** Can I reproduce what happened?
- **Regression evaluation:** Does the updated agent still meet its behavior contract?
- **Root-cause analysis:** Which subset of context is sufficient to reproduce a failure?

These workflows serve different purposes. Replaying an existing trace does not prove that a modified agent behaves correctly.

## Architecture

```mermaid
flowchart TD
    A[AI Agent / LangGraph] --> B[AgentTrace Execution Boundary]

    B --> C[LiveContext]
    B --> D[Recorder]
    B --> E[Offline Replay]

    C --> F[Model and Tool Providers]
    D --> C
    D --> G[Privacy and Serialization Checks]
    G --> H[Versioned JSON Trace]

    H --> E
    H --> I[OpenTelemetry Export]

    E --> J[Replay Result or Mismatch]

    K[Regression Evaluator] --> A
    L[Root-Cause Analyzer] --> A

    M[Pytest Fixtures] --> D
    M --> E
    N[GitHub Actions CI] --> M
    N --> K
```

The execution boundary separates agent logic from model and tool providers.

During recording, AgentTrace captures permitted inputs, outputs, error codes, and execution metadata.

During replay, recorded outputs replace live provider calls. Unexpected execution steps or input mismatches cause replay to fail rather than silently falling back to a live provider.

Regression evaluation and root-cause analysis use fresh, controlled executions instead of relying on recorded outputs.

## Installation

### Requirements

- Python 3.10 or newer
- Git
- No API key required for the included demonstrations

Clone the repository:

```bash
git clone https://github.com/Sixxhi/AgentTrace.git
cd AgentTrace
```

Create a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install AgentTrace with all demonstration and testing dependencies:

```bash
python -m pip install -e ".[test,graph,otel]"
```

For the core package only:

```bash
python -m pip install -e .
```

## Quick Start

Run the following commands to explore the main capabilities:

```bash
agenttrace-demo record
agenttrace-demo replay
agenttrace-demo evaluate
agenttrace graph --output graph_trace.json
agenttrace explain
agenttrace telemetry graph_trace.json
```

## 1. Record and Replay Agent Executions

Record a synthetic agent execution containing a seeded failure:

```bash
agenttrace-demo record
```

Expected output:

```text
{'status': 'found', 'reply': 'Order found.'}
Saved fixtures/unknown_order.json
```

Replay the recorded execution:

```bash
agenttrace-demo replay
```

Expected output:

```text
{'status': 'found', 'reply': 'Order found.'}
Reproduced the recorded run offline (0 live calls)
```

Replay reproduces the recorded behavior without contacting model or tool providers.

AgentTrace validates:

- Step name
- Step occurrence
- Interaction type
- Allowlisted input fingerprint
- Recorded event order
- Complete consumption of recorded events

Timestamps and run identifiers are not compared during replay.

## 2. Regression Evaluation

Run the baseline evaluation:

```bash
agenttrace-demo evaluate
```

Expected output:

```text
[baseline] known_order: PASS
[baseline] second_order: PASS
[baseline] unknown_order: PASS
```

Exit code: `0`

Test a seeded schema regression:

```bash
agenttrace-demo evaluate --candidate omit_status
```

Expected output:

```text
[omit_status] known_order: FAIL schema: status must be 'found' or 'not_found'
[omit_status] second_order: FAIL schema: status must be 'found' or 'not_found'
[omit_status] unknown_order: PASS
```

Exit code: `1`

Test a seeded behavioral regression:

```bash
agenttrace-demo evaluate --candidate wrong_status
```

Expected output:

```text
[wrong_status] known_order: PASS
[wrong_status] second_order: PASS
[wrong_status] unknown_order: FAIL behavior: expected status 'not_found', got 'found'
```

Exit code: `1`

Nonzero exit codes allow regression failures to be detected automatically in CI pipelines.

## 3. LangGraph Integration

AgentTrace supports recording and replaying instrumented LangGraph workflows.

Run the included support-agent graph:

```bash
agenttrace graph --output graph_trace.json
```

Expected output:

```text
Recorded result: Your order is shipped.
Replay result: Your order is shipped.
Trace saved: graph_trace.json
Offline replay: PASS
```

The demonstration records a graph containing a tool lookup and a model response step, then reproduces the result offline.

The graph uses synthetic providers and does not require a live LLM.

## 4. OpenTelemetry Integration

Export recorded execution events as OpenTelemetry spans:

```bash
agenttrace telemetry graph_trace.json
```

The graph demonstration produces three spans:

```text
agent.run
├── lookup_order
└── draft_reply
```

Exported metadata includes:

- Step name
- Interaction type
- Step occurrence
- Execution duration
- Error status
- Fixture identifier
- Trace schema version
- Event count

The telemetry exporter avoids including raw model and tool inputs or outputs in span attributes.

The included CLI demonstration exports spans to the console.

## 5. Pytest Integration

AgentTrace includes a pytest plugin that provides reusable fixtures:

| Fixture | Purpose |
| --- | --- |
| `agenttrace_recorder` | Create a recorder around an execution context |
| `agenttrace_replay` | Create an offline replay context |
| `agenttrace_load` | Load a recorded trace |

These fixtures allow developers to incorporate agent execution recording and replay into automated test suites.

Run all tests:

```bash
python -m pytest -q
```

Latest verified local result:

```text
61 passed in 0.39s
```

Execution time may vary depending on the environment.

## 6. Root-Cause Analysis

AgentTrace includes a delta-debugging-based root-cause demonstration that searches for a minimal subset of context that still reproduces a failure.

Run:

```bash
agenttrace explain
```

Expected output:

```text
Root-cause search used controlled re-execution, not replay.
Executions: 5
Memory that still causes the duplicate refund: customer tone is angry
```

The algorithm removes subsets of context and checks whether the failure still occurs.

This helps isolate failure-inducing context without manually inspecting every possible combination.

The result is a minimal failure-inducing subset under the algorithm's checks, not proof of a unique or definitive root cause.

## 7. Trace Format

AgentTrace uses a versioned JSON trace format.

An illustrative trace:

```json
{
  "schema_version": 1,
  "run_id": "example-run-id",
  "fixture_id": "graph_demo",
  "replayable": true,
  "events": [
    {
      "step": "lookup_order",
      "occurrence": 0,
      "type": "tool",
      "input_id": "example-fingerprint",
      "inputs": {
        "order_id": "A100"
      },
      "output": {
        "state": "shipped"
      },
      "meta": {
        "duration_ms": 0.006
      }
    }
  ]
}
```

Each trace contains:

- Schema version
- Run identifier
- Fixture identifier
- Replayability status
- Ordered execution events

Each event contains interaction metadata, allowlisted inputs, an input fingerprint, and either a recorded output, an error code, or an output-unavailable indicator.

The input fingerprint is generated using SHA-256 and truncated for compact identification. It is not an encryption mechanism.

## 8. Security and Privacy

AgentTrace includes several safeguards to reduce accidental exposure of sensitive data.

### Input Allowlisting

Only explicitly permitted input fields are stored in recorded traces.

### Sensitive Credential Fields

Nested dictionaries and lists are checked for common credential field names, including:

- Passwords
- API keys
- Authentication tokens
- Access tokens
- Refresh tokens
- Authorization fields
- Private keys
- Client secrets

Outputs containing detected credential fields are excluded from the trace, and the trace is marked non-replayable.

### Exception Protection

Recorded exceptions store the exception class name instead of the original exception message, which may contain sensitive information.

### Safe Serialization

Unsupported data types are rejected. Outputs that cannot be safely serialized are not recorded.

### Repository Protection

The `.gitignore` excludes common credential files, environment files, generated traces, virtual environments, and local build artifacts.

### Dependency Auditing

Run:

```bash
python -m pip install pip-audit
python -m pip_audit
```

Latest audit result:

```text
No known vulnerabilities found
```

This result reflects the installed dependencies at the time of auditing.

### Privacy Limitations

Credential-field detection is not comprehensive secret detection. Sensitive information embedded in free-form text or unexpected field names may still be recorded.

AgentTrace does not provide automatic encryption, comprehensive PII redaction, or cryptographic trace integrity verification.

Use sanitized inputs, trusted trace files, and appropriate storage controls when working with sensitive data.

## 9. Command-Line Reference

| Command | Purpose |
| --- | --- |
| `agenttrace-demo record` | Record a synthetic agent failure |
| `agenttrace-demo replay` | Reproduce the recorded failure offline |
| `agenttrace-demo evaluate` | Evaluate baseline behavior |
| `agenttrace-demo evaluate --candidate omit_status` | Detect a schema regression |
| `agenttrace-demo evaluate --candidate wrong_status` | Detect a behavioral regression |
| `agenttrace graph --output graph_trace.json` | Record and replay a LangGraph workflow |
| `agenttrace explain` | Run the root-cause isolation demonstration |
| `agenttrace telemetry graph_trace.json` | Export recorded execution spans |
| `agenttrace --help` | Display available advanced CLI commands |

## 10. Project Structure

```text
AgentTrace/
├── .github/
│   └── workflows/
│       └── ci.yml
├── src/
│   └── agenttrace/
│       ├── __init__.py
│       ├── advanced_cli.py
│       ├── cli.py
│       ├── evaluate.py
│       ├── example.py
│       ├── graph_demo.py
│       ├── langgraph_adapter.py
│       ├── otel_export.py
│       ├── plugin.py
│       ├── recorder.py
│       ├── replay.py
│       ├── root_cause.py
│       └── trace.py
├── tests/
├── fixtures/
├── .gitignore
├── pyproject.toml
├── LICENSE
└── README.md
```

## 11. Testing and Results

The following results were obtained using local synthetic demonstrations and automated tests.

| Metric | Result |
| --- | --- |
| Automated tests | 61 passed |
| Local test execution time | 0.39 seconds |
| Last measured code coverage | 88% |
| Baseline regression cases | 3/3 passed |
| Seeded regressions detected | 2/2 |
| Live provider calls during offline replay | 0 |
| LangGraph recording and replay | Passed |
| OpenTelemetry spans in graph demo | 3 |
| Root-cause demonstration executions | 5 |
| Known dependency vulnerabilities at audit time | 0 |

Coverage was measured before the latest security tests were added.

These results demonstrate behavior on the included synthetic cases. They are not production performance guarantees or evidence of effectiveness across all AI agent systems.

### Run Tests

```bash
python -m pytest -v
```

### Measure Coverage

```bash
python -m pip install coverage
python -m coverage run --source=agenttrace -m pytest -q
python -m coverage report -m
```

Generate an HTML coverage report:

```bash
python -m coverage html
```

Open `htmlcov/index.html` in a browser.

## 12. Continuous Integration

AgentTrace uses GitHub Actions for automated validation.

The CI workflow is configured to test:

- Python 3.10
- Python 3.11
- Python 3.12
- Python 3.13
- Python 3.14

The pipeline includes:

- Package installation
- Automated test execution
- Baseline regression evaluation
- LangGraph recording and replay
- Root-cause demonstration
- OpenTelemetry export

The workflow runs on pushes and pull requests targeting the main branch and supports manual execution.

## 13. Technology Stack

| Category | Technology |
| --- | --- |
| Programming Language | Python |
| Agent Orchestration | LangGraph |
| Observability | OpenTelemetry |
| Testing | Pytest |
| Coverage | Coverage.py |
| Debugging | Delta Debugging |
| Serialization | JSON |
| Fingerprinting | SHA-256 |
| Package Management | pip and pyproject.toml |
| CI/CD | GitHub Actions |
| Security Auditing | pip-audit |
| Version Control | Git and GitHub |

## 14. Design Principles

AgentTrace follows several core engineering principles:

- Separate recording from live execution.
- Never silently fall back to live providers during replay.
- Distinguish reproducibility from correctness.
- Fail closed when recorded interactions do not match.
- Minimize unnecessary collection of sensitive data.
- Keep execution traces inspectable and portable.
- Make agent regression testing compatible with CI workflows.
- Keep demonstrations reproducible without external services.

## 15. Limitations

- Replay requires instrumented model and tool interactions.
- Uninstrumented randomness, time, and external state can affect execution.
- The included demonstrations use synthetic models and tools.
- Regression evaluation only checks explicitly defined behavior contracts.
- Root-cause isolation depends on a sufficiently stable failure predicate.
- Sensitive-field detection cannot identify every possible secret.
- Concurrent and distributed agent execution has not been comprehensively validated.
- Production-scale performance has not been benchmarked.

## 16. Future Improvements

Potential extensions include:

- Interactive web-based trace viewer
- Additional agent framework integrations
- Expanded trace schema validation
- Configurable output redaction policies
- Trace encryption and integrity verification
- Support for asynchronous and distributed agents
- Production-scale benchmarking
- Increased automated test coverage
- PyPI package distribution

The core recording, replay, regression evaluation, LangGraph, OpenTelemetry, pytest, and root-cause capabilities are already implemented.

## License

AgentTrace is available under the MIT License.

See [LICENSE](LICENSE) for details.

---

Built to make AI agent failures easier to reproduce, understand, and prevent.