"""Where registered wallets are saved.

The rest of the backend uses only WalletStore, its two errors and open_wallet_store().
To move to a database, write another WalletStore and return it from open_wallet_store().
"""

import csv
import hashlib
import hmac
from pathlib import Path
from threading import Lock
from typing import Protocol

from backend.settings import PROJECT_ROOT, setting

PENDING = "pending"  # permit issued, but the contract has not registered the wallet yet
ACTIVE = "active"
REVOKED = "revoked"


class WalletTaken(Exception):
    """The wallet is already registered, active or revoked."""


class EmailTaken(Exception):
    """The email already belongs to another registration."""


class WalletStore(Protocol):
    def reserve(self, wallet: str, email: str) -> None:
        """Tie an email to a wallet until the wallet is confirmed.

        The same pair can be reserved again. Raises WalletTaken or EmailTaken, and then saves nothing.
        """
        ...

    def confirm(self, wallet: str) -> None:
        """Save a reserved wallet as active, and forget which email it came from."""
        ...

    def status(self, wallet: str) -> str | None:
        """PENDING, ACTIVE, REVOKED, or None if the wallet is unknown."""
        ...

    def revoke(self, wallet: str) -> None:
        """Mark a registered wallet as revoked. There is no way back."""
        ...


class CsvWalletStore:
    """Three files, so that emails are not linked to wallets after registration (D15, D17):

    wallets.csv                wallet,status for wallets the contract has registered
    email_hashes.txt           one hash per used email, made with the secret key
    pending_registrations.csv  email_hash,wallet; the line is removed on confirmation
    """

    def __init__(self, folder: Path, key: str):
        self.wallets_file = folder / "wallets.csv"
        self.hashes_file = folder / "email_hashes.txt"
        self.pending_file = folder / "pending_registrations.csv"
        self.lock = Lock()  # one request at a time reads or changes the files

        if not self.wallets_file.exists():
            self._write(self.wallets_file, ["wallet", "status"], {})
        if not self.pending_file.exists():
            self._write(self.pending_file, ["email_hash", "wallet"], {})
        self.hashes_file.touch()
        self.key = key.encode()

    def reserve(self, wallet: str, email: str) -> None:
        email_hash = self._hash(email)
        with self.lock:
            pending = self._read(self.pending_file)
            if wallet in self._read(self.wallets_file):
                raise WalletTaken
            if email_hash in self._read_hashes() or pending.get(email_hash, wallet) != wallet:
                raise EmailTaken
            self._write(self.pending_file, ["email_hash", "wallet"], {**pending, email_hash: wallet})

    def confirm(self, wallet: str) -> None:
        with self.lock:
            pending = self._read(self.pending_file)
            confirmed = {email_hash for email_hash, owner in pending.items() if owner == wallet}
            if not confirmed:
                return  # another request has just confirmed it

            wallets = self._read(self.wallets_file)
            self._write(self.wallets_file, ["wallet", "status"], {**wallets, wallet: ACTIVE})
            # Sorted, so that line order does not reveal which email belongs to which wallet.
            self.hashes_file.write_text("\n".join(sorted(self._read_hashes() | confirmed)) + "\n")
            waiting = {email_hash: owner for email_hash, owner in pending.items() if owner != wallet}
            self._write(self.pending_file, ["email_hash", "wallet"], waiting)

    def status(self, wallet: str) -> str | None:
        with self.lock:
            saved = self._read(self.wallets_file).get(wallet)
            if saved is None and wallet in self._read(self.pending_file).values():
                return PENDING
            return saved

    def revoke(self, wallet: str) -> None:
        with self.lock:
            wallets = self._read(self.wallets_file)
            if wallet not in wallets:
                raise KeyError(wallet)
            self._write(self.wallets_file, ["wallet", "status"], {**wallets, wallet: REVOKED})

    def _hash(self, email: str) -> str:
        return hmac.new(self.key, email.strip().lower().encode(), hashlib.sha256).hexdigest()

    def _read_hashes(self) -> set[str]:
        return set(self.hashes_file.read_text().split())

    # Both CSV files have two columns, and are handled as {first column: second column}.

    def _read(self, path: Path) -> dict[str, str]:
        with path.open(newline="") as file:
            return dict(list(csv.reader(file))[1:])

    def _write(self, path: Path, header: list[str], rows: dict[str, str]) -> None:
        with path.open("w", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(rows.items())


def open_wallet_store() -> WalletStore:
    return CsvWalletStore(PROJECT_ROOT, setting("EMAIL_HASH_KEY"))
