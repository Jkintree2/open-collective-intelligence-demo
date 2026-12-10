import pytest

from app import door_keys


def test_a_key_is_long_prefixed_and_never_stored_as_itself():
    key, stored = door_keys.new_key()
    assert key.startswith("oci_") and len(key) >= 47
    assert stored == door_keys.key_hash(key) and key not in stored and len(stored) == 64


def test_two_keys_differ():
    assert door_keys.new_key()[0] != door_keys.new_key()[0]


@pytest.mark.parametrize("header", [None, "", "Basic abc", "Bearer", "Bearer  ", "Bearer nope", "bearer oci_x y"])
def test_a_header_that_is_not_a_bearer_key_is_no_key(header):
    assert door_keys.bearer(header) is None


def test_a_bearer_key_is_read_whatever_the_case_of_bearer():
    assert door_keys.bearer("bearer oci_abc") == "oci_abc"
