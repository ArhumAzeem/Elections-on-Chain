"""Rules any WalletStore must keep. A database version should pass these too, apart from the
last section, which looks inside the files."""

from concurrent.futures import ThreadPoolExecutor

import pytest

from backend.wallet_store import ACTIVE, PENDING, REVOKED, CsvWalletStore, EmailTaken, WalletTaken

EMAIL = "alice@example.com"


def add_active(store, wallet, email):
    store.reserve(wallet, email)
    store.confirm(wallet)


def test_unknown_wallet_has_no_status(store):
    assert store.status("0xA") is None


def test_status_goes_from_pending_to_active_to_revoked(store):
    store.reserve("0xA", EMAIL)
    assert store.status("0xA") == PENDING
    store.confirm("0xA")
    assert store.status("0xA") == ACTIVE
    store.revoke("0xA")
    assert store.status("0xA") == REVOKED


def test_same_email_and_wallet_can_reserve_again_while_pending(store):
    store.reserve("0xA", EMAIL)
    store.reserve("0xA", EMAIL)
    assert store.status("0xA") == PENDING


def test_pending_email_cannot_reserve_a_second_wallet(store):
    store.reserve("0xA", EMAIL)
    with pytest.raises(EmailTaken):
        store.reserve("0xB", EMAIL)
    assert store.status("0xB") is None


@pytest.mark.parametrize("spelling", [EMAIL, "ALICE@Example.com", "  alice@example.com "])
def test_used_email_cannot_register_a_second_wallet(store, spelling):
    add_active(store, "0xA", EMAIL)
    with pytest.raises(EmailTaken):
        store.reserve("0xB", spelling)


def test_registered_wallet_cannot_reserve_again(store):
    add_active(store, "0xA", EMAIL)
    with pytest.raises(WalletTaken):
        store.reserve("0xA", "new@example.com")
    store.reserve("0xB", "new@example.com")  # the refused attempt did not use up the email


def test_revoked_wallet_and_its_email_stay_used(store):
    add_active(store, "0xA", EMAIL)
    store.revoke("0xA")
    with pytest.raises(WalletTaken):
        store.reserve("0xA", "new@example.com")
    with pytest.raises(EmailTaken):
        store.reserve("0xB", EMAIL)


def test_someone_elses_reservation_does_not_block_the_wallet(store):
    store.reserve("0xA", "stranger@example.com")
    add_active(store, "0xA", EMAIL)
    assert store.status("0xA") == ACTIVE


def test_confirm_changes_only_that_wallet(store):
    store.reserve("0xA", EMAIL)
    store.reserve("0xB", "bob@example.com")
    store.confirm("0xA")
    assert store.status("0xB") == PENDING


def test_confirm_without_a_reservation_saves_nothing(store):
    store.confirm("0xA")
    assert store.status("0xA") is None


def test_confirming_again_does_not_undo_a_revocation(store):
    add_active(store, "0xA", EMAIL)
    store.revoke("0xA")
    store.confirm("0xA")
    assert store.status("0xA") == REVOKED


def test_unknown_wallet_cannot_be_revoked(store):
    with pytest.raises(KeyError):
        store.revoke("0xA")


def test_simultaneous_requests_give_an_email_one_wallet(store):
    def attempt(number):
        try:
            store.reserve(f"0x{number}", EMAIL)
            return True
        except EmailTaken:
            return False

    with ThreadPoolExecutor(20) as pool:
        assert sum(pool.map(attempt, range(20))) == 1


# ---------------------------------------------------------------- the files


def test_wallets_survive_a_restart(store, tmp_path):
    add_active(store, "0xA", EMAIL)
    store.reserve("0xB", "bob@example.com")

    reopened = CsvWalletStore(tmp_path, "test key")
    assert reopened.status("0xA") == ACTIVE
    assert reopened.status("0xB") == PENDING
    with pytest.raises(EmailTaken):
        reopened.reserve("0xC", EMAIL)


def test_wallets_csv_holds_only_confirmed_wallets(store, tmp_path):
    add_active(store, "0xA", EMAIL)
    store.reserve("0xB", "bob@example.com")
    assert (tmp_path / "wallets.csv").read_text() == "wallet,status\n0xA,active\n"


def test_link_between_email_and_wallet_is_removed_on_confirmation(store, tmp_path):
    pending = tmp_path / "pending_registrations.csv"
    store.reserve("0xA", EMAIL)
    assert "0xA" in pending.read_text()
    store.confirm("0xA")
    assert pending.read_text() == "email_hash,wallet\n"


def test_emails_are_never_written_in_plain_text(store, tmp_path):
    add_active(store, "0xA", EMAIL)
    store.reserve("0xB", "bob@example.com")
    for file in tmp_path.iterdir():
        assert "example" not in file.read_text()
