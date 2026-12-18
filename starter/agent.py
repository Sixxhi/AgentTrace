def run_agent(step, key, candidate=False):
    found = step("lookup", key)
    if candidate:
        return {"status": "found"}  # Intentional demo bug
    return {"status": "found" if found else "not_found"}
