import argparse
from agent import run_agent
from replay import Replay
from trace_store import Recorder


def fake_lookup(name, key):
    return key == "present"


def evaluate(candidate):
    failed = False
    for key, expected in [("present", "found"), ("missing", "not_found")]:
        result = run_agent(fake_lookup, key, candidate)
        actual = result.get("status")
        passed = actual == expected
        print(f"{key}: {'PASS' if passed else 'FAIL'} "
              f"(expected {expected}, got {actual})")
        failed = failed or not passed
    return int(failed)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["record", "replay", "evaluate"])
    parser.add_argument("--file", default="failure.json")
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()

    if args.mode == "evaluate":
        return evaluate(args.candidate)
    if args.mode == "record":
        provider = Recorder(fake_lookup)
        print(run_agent(provider, "missing", candidate=True))
        provider.save(args.file)
    else:
        provider = Replay(args.file)
        print(run_agent(provider, "missing", candidate=True))
        provider.finish()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
