"""The backend against the real Poll.sol, on an anvil of its own.

These catch what a fake contract cannot: a permit the contract refuses, or a changed function.
Skipped when anvil is not installed or the contract is not compiled.
"""

import json
import shutil
import socket
import subprocess
import time

import pytest
from conftest import ALICE, BOB, CAROL, register, revoke, status
from web3 import Web3

from backend.poll_contract import ABI_FILE, ContractUnavailable, PollContract

pytestmark = pytest.mark.skipif(
    not shutil.which("anvil") or not ABI_FILE.exists(), reason="needs anvil and `forge build`"
)

PERMIT_KEY = "0x" + "11" * 32
PENDING, CANCELLED, NO_VOTES, DRAW, WINNER = range(5)  # Poll.Outcome


@pytest.fixture(scope="module")
def rpc_url():
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    anvil = subprocess.Popen(["anvil", "--port", str(port)], stdout=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(100):
            if Web3(Web3.HTTPProvider(url)).is_connected():
                break
            time.sleep(0.1)
        else:
            pytest.fail("anvil did not start")
        yield url
    finally:
        anvil.terminate()
        anvil.wait()


@pytest.fixture
def contract(rpc_url):
    """A newly deployed contract for each test. Replaces the fake one from conftest.py."""
    web3 = Web3(Web3.HTTPProvider(rpc_url))
    compiled = json.loads(ABI_FILE.read_text())
    factory = web3.eth.contract(abi=compiled["abi"], bytecode=compiled["bytecode"]["object"])
    signer = web3.eth.account.from_key(PERMIT_KEY).address
    transaction = factory.constructor(signer, 0).transact({"from": ALICE.address})
    address = web3.eth.wait_for_transaction_receipt(transaction)["contractAddress"]
    return PollContract(rpc_url, address, compiled["abi"], PERMIT_KEY)


def send(contract, answer):
    """What the browser wallet does: send the prepared transaction. anvil signs for its accounts."""
    transaction = contract.web3.eth.send_transaction(answer.json()["transaction"])
    assert contract.web3.eth.wait_for_transaction_receipt(transaction)["status"] == 1


def join(client, contract, account, email):
    send(contract, register(client, account, email))


def create_poll(client, contract, account, **changes):
    deadline = contract.web3.eth.get_block("latest")["timestamp"] + 7200
    poll = {"question": "Best colour?", "options": ["Red", "Blue"], "deadline": deadline, **changes}
    return client.post("/api/polls", data={"wallet": account.address, **poll})


def vote(client, account, poll_id, option):
    return client.post("/api/vote", data={"wallet": account.address, "poll_id": poll_id, "option": option})


def result(contract, poll_id):
    return contract.contract.functions.getResult(poll_id).call()


def test_wallet_is_active_only_after_its_transaction(client, contract):
    answer = register(client, ALICE, "alice@example.com")
    assert status(client, ALICE) == "pending"
    send(contract, answer)
    assert status(client, ALICE) == "active"


def test_register_create_vote_and_win(client, contract):
    join(client, contract, ALICE, "alice@example.com")
    join(client, contract, BOB, "bob@example.com")
    send(contract, create_poll(client, contract, ALICE))
    send(contract, vote(client, ALICE, 0, 1))
    send(contract, vote(client, BOB, 0, 1))

    assert contract.contract.functions.getPoll(0).call()[:3] == [ALICE.address, "Best colour?", ["Red", "Blue"]]
    assert contract.contract.functions.getTally(0).call() == [0, 2]
    assert result(contract, 0) == [PENDING, 0]

    contract.web3.provider.make_request("evm_increaseTime", [7300])
    contract.web3.provider.make_request("evm_mine", [])
    assert result(contract, 0) == [WINNER, 1]
    assert vote(client, ALICE, 0, 0).json() == {"detail": "Poll has ended"}


def test_preparing_a_vote_does_not_cast_it(client, contract):
    join(client, contract, ALICE, "alice@example.com")
    send(contract, create_poll(client, contract, ALICE))
    assert vote(client, ALICE, 0, 1).status_code == 200
    assert contract.contract.functions.totalVotes(0).call() == 0


def test_contract_reasons_reach_the_user(client, contract):
    join(client, contract, ALICE, "alice@example.com")
    send(contract, create_poll(client, contract, ALICE))
    send(contract, vote(client, ALICE, 0, 0))

    for answer, reason in [
        (vote(client, ALICE, 0, 1), "Already voted"),
        (vote(client, ALICE, 9, 0), "No such poll"),
        (create_poll(client, contract, ALICE, options=["Only"]), "Invalid option count"),
        (create_poll(client, contract, ALICE, question="x" * 257), "Question too long"),
        (create_poll(client, contract, ALICE, deadline=1000), "Invalid duration"),
    ]:
        assert answer.status_code == 400
        assert answer.json() == {"detail": reason}


def test_revoking_cancels_the_wallets_running_poll(client, contract):
    join(client, contract, ALICE, "alice@example.com")
    join(client, contract, CAROL, "carol@example.com")
    send(contract, create_poll(client, contract, CAROL))

    answer = revoke(client, CAROL)
    assert result(contract, 0) == [PENDING, 0]  # not cancelled until the transaction is sent
    send(contract, answer)
    assert result(contract, 0) == [CANCELLED, 0]
    assert vote(client, ALICE, 0, 0).json() == {"detail": "Poll cancelled"}
    assert revoke(client, CAROL).json() == {"detail": "Already revoked"}


def test_address_without_a_contract_is_reported(contract, rpc_url):
    elsewhere = PollContract(rpc_url, BOB.address, contract.contract.abi, PERMIT_KEY)
    with pytest.raises(ContractUnavailable, match="No contract"):
        elsewhere.prepare(ALICE.address, "revokeKey")


def test_chain_that_does_not_answer_is_reported_instead_of_hanging(contract, monkeypatch):
    monkeypatch.setattr("backend.poll_contract.CHAIN_TIMEOUT", 0.5)
    with socket.create_server(("127.0.0.1", 0)) as silent:  # accepts connections, never answers
        url = f"http://127.0.0.1:{silent.getsockname()[1]}"
        silent_chain = PollContract(url, BOB.address, contract.contract.abi, PERMIT_KEY)
        started = time.monotonic()
        with pytest.raises(ContractUnavailable, match="Cannot reach"):
            silent_chain.prepare(ALICE.address, "revokeKey")
        assert time.monotonic() - started < 3
