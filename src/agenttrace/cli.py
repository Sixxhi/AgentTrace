import argparse
import sys
from functools import partial

from .evaluate import evaluate
from .example import ALLOW, CASES, providers, support_agent
from .recorder import LiveContext, Recorder
from .replay import Replay
from .trace import TraceError


def main(argv=None):
    parser = argparse.ArgumentParser(prog="agenttrace-demo")
    parser.add_argument("mode", choices=["record", "replay", "evaluate"])
    parser.add_argument("--file", default="fixtures/unknown_order.json")
    parser.add_argument("--candidate", choices=["omit_status", "wrong_status"])
    args = parser.parse_args(argv)
    case = CASES[2]  # unknown_order, run with the wrong_status bug to capture a failure
    try:
        if args.mode == "record":
            rec = Recorder(LiveContext(providers()), ALLOW, case["id"])
            print(support_agent(rec, **case["inputs"], variant="wrong_status"))
            rec.save(args.file)
            print(f"Saved {args.file}")
        elif args.mode == "replay":
            rep = Replay(args.file, ALLOW)
            print(support_agent(rep, **case["inputs"], variant="wrong_status"))
            rep.finish()
            print("Reproduced the recorded run offline (0 live calls)")
        else:
            variant = args.candidate or "baseline"
            agent = partial(support_agent, variant=variant)
            failures = evaluate(agent, lambda: LiveContext(providers()), CASES, label=variant)
            return 1 if failures else 0
    except TraceError as exc:
        print(f"Replay error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
