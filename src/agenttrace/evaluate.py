"""Regression evaluation: run baseline and candidate fresh, apply the same checks."""

def check_schema(result, case):
    if not isinstance(result, dict) or result.get("status") not in ("found", "not_found"):
        return "status must be 'found' or 'not_found'"
    return None


def check_behavior(result, case):
    if result.get("status") != case["expected_status"]:
        return f"expected status {case['expected_status']!r}, got {result.get('status')!r}"
    return None


CHECKS = [("schema", check_schema), ("behavior", check_behavior)]


def evaluate(agent, make_context, cases, label="run"):
    """Return the list of failures. Each failure names the case and check."""
    failures = []
    for case in cases:
        result = agent(make_context(), **case["inputs"])
        for check_name, check in CHECKS:
            problem = check(result, case)
            if problem:
                failures.append({"case": case["id"], "check": check_name, "detail": problem})
                break  # behavior check is meaningless if the schema already failed
    for case in cases:
        bad = [f for f in failures if f["case"] == case["id"]]
        print(f"[{label}] {case['id']}: " + ("PASS" if not bad else f"FAIL {bad[0]['check']}: {bad[0]['detail']}"))
    return failures
