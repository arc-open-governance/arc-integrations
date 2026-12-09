"""take_value: by id, by family, digest verification, honest misses."""

import pytest

from arc_integrations.values_client import ValuesClient, render_value
import arc_values


@pytest.fixture(scope="module")
def client():
    return ValuesClient()


def test_registry_pin_verifies(client):
    assert client.registry_pin == arc_values.REGISTRY_SHA256
    assert arc_values.verify_registry_pin() == client.registry_pin


def test_take_value_by_id(client):
    value = client.take_value("pos-vina-count-reconciliation")
    assert value["id"] == "pos-vina-count-reconciliation"
    # The loader already recomputed the digest; recompute again independently.
    assert arc_values.value_digest(value) == value["digest"]
    text = render_value(value)
    assert "pos-vina-count-reconciliation" in text
    assert value["digest"] in text


def test_take_value_by_family(client):
    values = client.take_family("retry-idempotency-replay")
    assert len(values) >= 5
    for value in values:
        assert value["family"] == "retry-idempotency-replay"
        assert arc_values.value_digest(value) == value["digest"]


def test_families_present(client):
    families = client.families()
    assert "retry-idempotency-replay" in families
    assert len(families) == 12


def test_unknown_id_is_an_honest_miss(client):
    with pytest.raises(KeyError):
        client.take_value("pos-does-not-exist")


def test_unknown_family_is_an_honest_miss(client):
    with pytest.raises(KeyError):
        client.take_family("not-a-family")
