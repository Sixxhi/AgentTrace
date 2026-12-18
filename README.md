# AgentTrace
 AgentTrace is a Python developer tool that records AI agent runs, reproduces a known failure offline without calling any model or tool, and checks in CI whether a changed agent still meets its behavior contract.

## Limitation

Replay works for instrumented steps with replayable data and a controlled execution path. Time, randomness, or uninstrumented input and output can still change execution. Inject fixed sources in the demo where needed.
