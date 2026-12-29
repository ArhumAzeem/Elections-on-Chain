"""Shared pieces for the backend tests.

Unit tests use a fake contract and a temporary folder, so they need no blockchain, no .env,
and never touch the project's own wallet files.
"""

import pytest
from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi.testclient import TestClient

import backend.poll_contract
import backend.wallet_store

# app.py opens the real store and contract when it is imported. Each test supplies its own instead.
backend.wallet_store.open_wallet_store = lambda: None
backend.poll_contract.open_poll_contract = lambda: None

from backend import app as app_module  # noqa: E402
from backend.wallet_store import CsvWalletStore  # noqa: E402

# Test keys only. The first three are anvil's public test accounts.
ALICE = Account.from_key("0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80")
BOB = Account.from_key("0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d")
CAROL = Account.from_key("0x5de4111afa1a4b94908f83103eb1f1706367c2e68ca870fc3fb9a804cdab365a")


class FakePollContract:
    """Stands in for the contract. Tests set what it knows and how it fails."""

    def __init__(self):
        self.registered = set()  # wallets whose registration transaction has arrived
        self.error = None  # raised by prepare() when set
        self.prepared = []  # what the server asked for: (wallet, function, arguments)

    def sign_permit(self, wallet):
        return "0xpermit"

    def is_registered(self, wallet):
        return wallet in self.registered

    def prepare(self, wallet, function, *args):
        if self.error:
            raise self.error
        self.prepared.append((wallet, function, args))
        return {"from": wallet, "data": function}


@pytest.fixture
def store(tmp_path):
    return CsvWalletStore(tmp_path, "test key")


@pytest.fixture
def contract():
    return FakePollContract()


@pytest.fixture
def client(store, contract, monkeypatch):
    monkeypatch.setattr(app_module, "wallets", store)
    monkeypatch.setattr(app_module, "poll_contract", contract)
    return TestClient(app_module.app)


def register(client, account, email):
    return client.post("/api/register", data={"email": email, "wallet": account.address})


def status(client, account):
    return client.get("/api/registration-status", params={"wallet": account.address}).json()["status"]


def revoke(client, account, signer=None):
    message = encode_defunct(text=f"Elections on chain: revoke {account.address}")
    signature = (signer or account).sign_message(message).signature.to_0x_hex()
    return client.post("/api/revoke", data={"wallet": account.address, "signature": signature})
