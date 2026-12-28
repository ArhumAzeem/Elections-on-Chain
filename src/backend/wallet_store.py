"""Where registered wallets are saved.

The rest of the backend uses only WalletStore, its two errors and open_wallet_store().
To move to a database, write another WalletStore and return it from open_wallet_store().
"""

import csv
import hashlib
import hmac
import os
from pathlib import Path
from threading import Lock
from typing import Protocol

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).parents[2]

ACTIVE = "active"
REVOKED = "revoked"


class WalletTaken(Exception):
    """The wallet is already registered, active or revoked."""


class EmailTaken(Exception):
    """The email has already registered a wallet."""


class WalletStore(Protocol):
    def add(self, wallet: str, email: str) -> None:
        """Save a wallet as active. Raises WalletTaken or EmailTaken, and then saves nothing."""
        ...

    def status(self, wallet: str) -> str | None:
        """ACTIVE, REVOKED, or None if the wallet is not registered."""
        ...

    def revoke(self, wallet: str) -> None:
        """Mark a registered wallet as revoked. There is no way back."""
        ...


class CsvWalletStore:
    """Two files, so that emails are never stored with wallets (D15, D17):

    wallets.csv       wallet,status
    email_hashes.txt  one hash per used email, made with the secret key
    """

    def __init__(self, folder: Path, key: str):
        self.wallets_file = folder / "wallets.csv"
        self.hashes_file = folder / "email_hashes.txt"
        self.lock = Lock()  # one request at a time reads or changes the files

        if not self.wallets_file.exists():
            self._write_wallets({})
        self.hashes_file.touch()
        self.key = key.encode()

    def add(self, wallet: str, email: str) -> None:
        email_hash = self._hash(email)
        with self.lock:
            wallets = self._read_wallets()
            hashes = self.hashes_file.read_text().split()
            if wallet in wallets:
                raise WalletTaken
            if email_hash in hashes:
                raise EmailTaken

            # Sorted, so that line order does not reveal which email belongs to which wallet.
            self.hashes_file.write_text("\n".join(sorted([*hashes, email_hash])) + "\n")
            self._write_wallets({**wallets, wallet: ACTIVE})

    def status(self, wallet: str) -> str | None:
        with self.lock:
            return self._read_wallets().get(wallet)

    def revoke(self, wallet: str) -> None:
        with self.lock:
            wallets = self._read_wallets()
            if wallet not in wallets:
                raise KeyError(wallet)
            self._write_wallets({**wallets, wallet: REVOKED})

    def _hash(self, email: str) -> str:
        return hmac.new(self.key, email.strip().lower().encode(), hashlib.sha256).hexdigest()

    def _read_wallets(self) -> dict[str, str]:
        with self.wallets_file.open(newline="") as file:
            return {row["wallet"]: row["status"] for row in csv.DictReader(file)}

    def _write_wallets(self, wallets: dict[str, str]) -> None:
        with self.wallets_file.open("w", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(["wallet", "status"])
            writer.writerows(wallets.items())


def open_wallet_store() -> WalletStore:
    load_dotenv(PROJECT_ROOT / ".env")
    key = os.environ.get("EMAIL_HASH_KEY")
    if not key:
        raise RuntimeError("EMAIL_HASH_KEY is missing: add it to .env (make one with: openssl rand -hex 32)")
    return CsvWalletStore(PROJECT_ROOT, key)
