"""The endpoints, with a fake contract."""

import pytest
from conftest import ALICE, BOB, register, revoke, status

from backend.poll_contract import ContractRejected, ContractUnavailable

POLL = {"question": "Best colour?", "options": ["Red", "Blue"], "deadline": 2_000_000_000}
VOTE = {"poll_id": 0, "option": 1}


@pytest.fixture
def alice(client, contract):
    """Alice, registered and confirmed by the contract."""
    register(client, ALICE, "alice@example.com")
    contract.registered.add(ALICE.address)
    contract.prepared.clear()
    return ALICE


# ---------------------------------------------------------------- registration


def test_register_returns_a_permit_and_transaction_and_stays_pending(client):
    answer = register(client, ALICE, "alice@example.com")
    assert answer.status_code == 202
    assert answer.json() == {
        "wallet": ALICE.address,
        "status": "pending",
        "permit": "0xpermit",
        "transaction": {"from": ALICE.address, "data": "register"},
    }


def test_wallet_becomes_active_only_when_the_contract_has_it(client, contract):
    assert status(client, ALICE) == "not registered"
    register(client, ALICE, "alice@example.com")
    assert status(client, ALICE) == "pending"
    contract.registered.add(ALICE.address)
    assert status(client, ALICE) == "active"


def test_unsent_registration_can_be_requested_again(client):
    first = register(client, ALICE, "alice@example.com")
    assert register(client, ALICE, "alice@example.com").json() == first.json()


def test_one_email_cannot_get_permits_for_two_wallets(client):
    register(client, ALICE, "alice@example.com")
    answer = register(client, BOB, "alice@example.com")
    assert answer.status_code == 409
    assert answer.json() == {"detail": "Email already belongs to another wallet"}
    assert status(client, BOB) == "not registered"


def test_registered_wallet_cannot_register_again(client, alice):
    answer = register(client, alice, "new@example.com")
    assert answer.status_code == 409
    assert answer.json() == {"detail": "Wallet is already registered"}


def test_contract_problem_does_not_use_up_the_email(client, contract):
    contract.error = ContractUnavailable("down")
    assert register(client, ALICE, "alice@example.com").status_code == 503
    contract.error = None
    assert register(client, BOB, "alice@example.com").status_code == 202


def test_address_is_accepted_in_any_letter_case(client, alice):
    answer = client.get("/api/registration-status", params={"wallet": alice.address.lower()})
    assert answer.json() == {"wallet": alice.address, "status": "active"}


WRONG_CASE = "0x" + ALICE.address[2:].swapcase()  # the letter case of an address is its typing check


@pytest.mark.parametrize("wallet", ["0xabc", "hello", ALICE.address[:-1], WRONG_CASE])
def test_invalid_address_is_refused(client, wallet):
    assert client.get("/api/registration-status", params={"wallet": wallet}).status_code == 422
    assert client.post("/api/register", data={"email": "a@example.com", "wallet": wallet}).status_code == 422


# ---------------------------------------------------------------- polls and votes


def test_create_poll_prepares_the_transaction(client, contract, alice):
    answer = client.post("/api/polls", data={"wallet": alice.address, **POLL})
    assert answer.status_code == 200
    assert answer.json() == {
        "status": "ready to sign",
        "transaction": {"from": alice.address, "data": "createPoll"},
    }
    assert contract.prepared == [
        (alice.address, "createPoll", ("Best colour?", ["Red", "Blue"], 2_000_000_000))
    ]


def test_vote_prepares_the_transaction(client, contract, alice):
    answer = client.post("/api/vote", data={"wallet": alice.address, **VOTE})
    assert answer.status_code == 200
    assert contract.prepared == [(alice.address, "vote", (0, 1))]


@pytest.mark.parametrize("path, fields", [("/api/polls", POLL), ("/api/vote", VOTE)])
class TestActingForAWallet:
    def test_unknown_wallet_is_refused(self, client, contract, path, fields):
        answer = client.post(path, data={"wallet": BOB.address, **fields})
        assert answer.status_code == 403
        assert answer.json() == {"detail": "Wallet is not registered"}
        assert contract.prepared == []

    def test_pending_wallet_is_refused(self, client, path, fields):
        register(client, BOB, "bob@example.com")
        answer = client.post(path, data={"wallet": BOB.address, **fields})
        assert answer.status_code == 403
        assert "pending" in answer.json()["detail"]

    def test_revoked_wallet_is_refused(self, client, alice, path, fields):
        revoke(client, alice)
        answer = client.post(path, data={"wallet": alice.address, **fields})
        assert answer.status_code == 403
        assert answer.json() == {"detail": "Wallet is revoked"}

    def test_contract_reason_is_passed_on(self, client, contract, alice, path, fields):
        contract.error = ContractRejected("Some rule")
        answer = client.post(path, data={"wallet": alice.address, **fields})
        assert answer.status_code == 400
        assert answer.json() == {"detail": "Some rule"}

    def test_unavailable_contract_is_reported(self, client, contract, alice, path, fields):
        contract.error = ContractUnavailable("No contract")
        assert client.post(path, data={"wallet": alice.address, **fields}).status_code == 503

    def test_every_field_is_required(self, client, alice, path, fields):
        complete = {"wallet": alice.address, **fields}
        for missing in complete:
            data = {name: value for name, value in complete.items() if name != missing}
            answer = client.post(path, data=data)
            assert answer.status_code == 422
            assert answer.json()["detail"][0]["loc"] == ["body", missing]


@pytest.mark.parametrize("number", ["-1", "1.5", "one", str(2**256)])
def test_numbers_the_contract_cannot_hold_are_refused(client, alice, number):
    for field in VOTE:
        data = {"wallet": alice.address, **VOTE, field: number}
        assert client.post("/api/vote", data=data).status_code == 422


# ---------------------------------------------------------------- revoking


def test_revoke_stops_the_wallet_and_returns_the_transaction(client, alice):
    answer = revoke(client, alice)
    assert answer.status_code == 200
    assert answer.json() == {
        "wallet": alice.address,
        "status": "revoked",
        "transaction": {"from": alice.address, "data": "revokeKey"},
    }
    assert status(client, alice) == "revoked"


def test_unsent_revocation_can_be_requested_again(client, alice):
    first = revoke(client, alice)
    assert revoke(client, alice).json() == first.json()


def test_revoke_takes_effect_even_if_the_contract_is_unavailable(client, contract, alice):
    status(client, alice)  # saves her as active
    contract.error = ContractUnavailable("down")
    assert revoke(client, alice).status_code == 503
    assert status(client, alice) == "revoked"


def test_nobody_else_can_revoke_a_wallet(client, alice):
    answer = revoke(client, alice, signer=BOB)
    assert answer.status_code == 403
    assert answer.json() == {"detail": "Signature does not match this wallet"}
    assert status(client, alice) == "active"


@pytest.mark.parametrize("signature", ["junk", "0x12", "0x" + "00" * 65, "0x" + "ff" * 65])
def test_malformed_signature_is_refused(client, alice, signature):
    answer = client.post("/api/revoke", data={"wallet": alice.address, "signature": signature})
    assert answer.status_code == 403
    assert status(client, alice) == "active"


def test_unregistered_or_pending_wallet_cannot_be_revoked(client):
    assert revoke(client, BOB).status_code == 403
    register(client, BOB, "bob@example.com")
    assert revoke(client, BOB).status_code == 403


# ---------------------------------------------------------------- the rest


@pytest.mark.parametrize(
    "page", ["register", "registration-status", "revoke", "create-poll", "running", "finished", "vote"]
)
def test_pages_load(client, page):
    answer = client.get(f"/{page}")
    assert answer.status_code == 200
    assert "<h1>" in answer.text


@pytest.mark.parametrize("path", ["/api/polls/running", "/api/polls/finished"])
def test_poll_lists_are_not_implemented_yet(client, path):
    assert client.get(path).status_code == 501
