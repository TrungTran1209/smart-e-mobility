from backend.shared.rules import checksum


def test_hash_is_independent_of_repository_order():
    first = {"vehicles": [{"id": "b", "pin": 20}, {"id": "a", "pin": 30}]}
    second = {"vehicles": [{"pin": 30, "id": "a"}, {"pin": 20, "id": "b"}]}
    assert checksum(first) == checksum(second)
