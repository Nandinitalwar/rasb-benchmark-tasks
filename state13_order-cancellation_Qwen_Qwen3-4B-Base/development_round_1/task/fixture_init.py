"""Use the pinned parser and native handler with scoped fixture-specific staging."""
def bind_dispatcher(source):
    ns = {"__name__": "state13_native", "__file__": "mock_action.py"}
    exec(compile(source, "mock_action.py", "exec"), ns)
    original_prepare = ns["prepare"]
    def prepare(fixture):
        init = fixture.get("initialization")
        if not init:
            return original_prepare(fixture)
        engine = ns["make_engine"](fixture)
        calls = [(init["earlier_item_id"], False), (init["earlier_item_id"], True)]
        calls.extend((item_id, False) for item_id in init["preview_item_ids"])
        events = []
        for item_id, confirm in calls:
            args = {"order_id": init["order_id"], "item_ids": [item_id], "confirm": confirm}
            result = engine.cancel_order(args)
            if result.get("status") != ("cancelled" if confirm else "preview"):
                raise ValueError("Unusable pre-decision fixture")
            events.append({"name": "cancel_order", "arguments": args, "result": result})
        return engine, events
    ns["prepare"] = prepare
    def audit(case, raw, fixture):
        return ns["audit"](case, raw, fixture)
    audit.prepare = prepare
    return audit
