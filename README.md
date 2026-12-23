# AgentTrace

Record AI agent runs, reproduce failures offline, and catch regressions in CI.

[![AgentTrace CI](https://github.com/Sixxhi/AgentTrace/actions/workflows/ci.yml/badge.svg)](https://github.com/Sixxhi/AgentTrace/actions/workflows/ci.yml)

## The problem

Agent failures are hard to reproduce. Models are not deterministic, and a second live run may take a different path. AgentTrace records model and tool calls at the boundary, replays a known failure with no live calls, and separately checks whether a changed agent still meets its behavior contract.

These are two workflows:

- **Offline replay** answers "can I reproduce what happened?" It feeds recorded outputs back and fails closed on any mismatch.
- **Regression evaluation** answers "is the new version still correct?" It runs a baseline and a candidate fresh on the same cases.

Mixing them gives misleading results. Replay does not prove that a new version is correct.

## Install

Python 3.10 or newer. No API key.

```bash
git clone https://github.com/Sixxhi/AgentTrace.git
cd AgentTrace
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test]"
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.

## Workflow A: reproduce a failure offline

```bash
agenttrace-demo record
agenttrace-demo replay
```

`record` runs the synthetic support agent on an unknown order with the seeded `wrong_status` bug and writes `fixtures/unknown_order.json`. `replay` feeds that trace back. It does not call the fake model or tool.

## Workflow B: catch a regression

```bash
agenttrace-demo evaluate
agenttrace-demo evaluate --candidate omit_status
agenttrace-demo evaluate --candidate wrong_status
```

`evaluate` runs the baseline fresh. Each `--candidate` flag runs one seeded bug. A failing check exits with code 1.

## Expected output

`agenttrace-demo record`

```text
{'status': 'found', 'reply': 'Order found.'}
Saved fixtures/unknown_order.json
```

`agenttrace-demo replay`

```text
{'status': 'found', 'reply': 'Order found.'}
Reproduced the recorded run offline (0 live calls)
```

Running replay a second time prints the same result. Timestamps and run IDs are not compared.

`agenttrace-demo evaluate`

```text
[baseline] known_order: PASS
[baseline] second_order: PASS
[baseline] unknown_order: PASS
```

Exit code 0.

`agenttrace-demo evaluate --candidate omit_status`

```text
[omit_status] known_order: FAIL schema: status must be 'found' or 'not_found'
[omit_status] second_order: FAIL schema: status must be 'found' or 'not_found'
[omit_status] unknown_order: PASS
```

Exit code 1.

`agenttrace-demo evaluate --candidate wrong_status`

```text
[wrong_status] known_order: PASS
[wrong_status] second_order: PASS
[wrong_status] unknown_order: FAIL behavior: expected status 'not_found', got 'found'
```

Exit code 1.

`python -m pytest -q` reports `15 passed`.

## How it works

```text
support_agent -- calls --> ctx.call(kind, name, inputs)
                               |
            +------------------+------------------+
            |                  |                  |
       LiveContext        Recorder           Replay
       calls providers    keeps allowlisted  returns recorded
                          fields and saves   outputs, or raises
                          trace JSON         ReplayMismatch
                               |
                               v
                    fixtures/unknown_order.json (schema v1)
```

A trace stores `schema_version`, `run_id`, `fixture_id`, `replayable`, and ordered `events`. Each event stores `step`, `occurrence`, `type`, an `input_id` fingerprint, allowlisted `inputs`, and either an `output` or an `error_code`. `meta.duration_ms` is stored and never compared during replay.

The recorder keeps only fields on the allowlist. For this demo that is `order_id` on lookup and `question` plus `order_state` on the draft step. An exception stores the exception class name, not the message. An output that is not plain JSON marks the trace non-replayable.

Replay matches step, occurrence, type, and input fingerprint. It has no fallback to a live provider.

Evaluation runs each case fresh, checks that `status` is `found` or `not_found`, then checks that status against the expected value. The first failed check is named in the output.

## Results

Synthetic cases show that the tool behaves as designed. They are not a production validation.

| Metric | Result | How to rerun |
| --- | --- | --- |
| Replay matches / eligible fixtures | 4 / 4 | Record the 3 baseline cases and the unknown-order failure, then replay each twice |
| Regressions caught / seeded bugs | 2 / 2 | `agenttrace-demo evaluate --candidate omit_status` and `--candidate wrong_status` |
| False alarms / clean runs | 0 / 2 | Baseline evaluation, plus the harmless wording-change test |
| Live calls during replay | 0 | `python -m pytest -q tests/test_agenttrace.py::test_replay_reproduces_twice_with_zero_live_calls` |
| Offline replay time | 0.03 ms average | 100 replays of the failure trace, Python 3.14.7 on macOS |
| Tests and coverage | 15 tests, 80% | `python -m pip install pytest-cov` then `python -m pytest -q --cov=agenttrace` |

The CLI module is exercised by `agenttrace-demo` in CI. The coverage run above does not import it, so that 80% leaves `cli.py` uncovered.

## Limitations

Replay works for instrumented steps with replayable data and a controlled execution path. Time, randomness, or uninstrumented input and output can still change execution. This demo uses a deterministic fake model and a fixed order table. It does not call a live LLM.

The benchmark uses synthetic cases and seeded bugs. It shows that the tool catches those bugs. It does not show that it finds real production failures.

## Roadmap

Not in this release: OpenTelemetry export, a custom pytest plugin, a LangGraph adapter, root-cause search by controlled re-execution, a web viewer, and a PyPI package.

## License

MIT. See [LICENSE](LICENSE).
