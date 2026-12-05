"""Teaching fixture only: no network, Stripe SDK, keys, payments or real customers.

Models a successful create with a lost reply and a same-key replay. This is not
Stripe conformance testing. Persistence, concurrency and expiry are omitted.
"""
import json


class Illustration:
    def __init__(self):
        self.saved = {}
        self.objects = []

    def create(self, key, parameters, lose_reply=False):
        if key in self.saved:
            old_parameters, response = self.saved[key]
            if old_parameters != parameters:
                raise ValueError("Same key, changed inputs")
            return response
        response = {"id": f"demo_object_{len(self.objects)+1:03}"}
        self.objects.append(response)
        self.saved[key] = (dict(parameters), response)
        if lose_reply:
            raise TimeoutError("Illustrated lost reply after local creation")
        return response


def run():
    safe = Illustration()
    try:
        safe.create("demo-operation-001", {"label": "fictional record"}, lose_reply=True)
    except TimeoutError:
        pass
    after_timeout = len(safe.objects)
    repeated = safe.create("demo-operation-001", {"label": "fictional record"})
    assert after_timeout == 1
    assert len(safe.objects) == 1
    assert repeated == {"id": "demo_object_001"}
    try:
        safe.create("demo-operation-001", {"label": "different input"})
    except ValueError:
        mismatch_rejected = True
    else:
        raise AssertionError("Changed inputs accepted")
    unsafe = Illustration()
    unsafe.create("demo-original", {"label": "fictional record"})
    unsafe.create("demo-new-key", {"label": "fictional record"})
    assert len(unsafe.objects) == 2
    return {
        "kind": "local_teaching_fixture_not_provider_test",
        "network_calls": 0,
        "payment_attempts": 0,
        "real_customer_data": False,
        "objects_after_lost_reply": after_timeout,
        "objects_after_same_key_retry": len(safe.objects),
        "same_object_returned": repeated,
        "changed_inputs_rejected": mismatch_rejected,
        "objects_with_different_keys": len(unsafe.objects),
        "assertions_passed": 5,
        "omitted": ["durable storage", "concurrency", "expiry", "provider error caching"]
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
