"""R1 backend: seven API endpoints and one HTML page for each.

The poll lists are not implemented yet and answer 501. Requests made on behalf of a wallet
are refused with 403 unless that wallet is registered and active.

Registering, creating a poll and voting return a transaction. Nothing has happened on the
chain until the wallet signs and sends it.
"""

from pathlib import Path
from typing import Annotated

from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi import Depends, FastAPI, Form, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import AfterValidator, Field
from web3 import Web3

from backend.poll_contract import ContractRejected, ContractUnavailable, open_poll_contract
from backend.wallet_store import ACTIVE, PENDING, REVOKED, EmailTaken, WalletTaken, open_wallet_store

PAGES = Path(__file__).parent / "pages"

app = FastAPI(title="Elections on chain")
wallets = open_wallet_store()
poll_contract = open_poll_contract()


@app.exception_handler(ContractRejected)
def contract_rejected(request, error):
    return JSONResponse({"detail": str(error)}, status_code=400)


@app.exception_handler(ContractUnavailable)
def contract_unavailable(request, error):
    return JSONResponse({"detail": str(error)}, status_code=503)


def parse_address(value: str) -> str:
    """Check an Ethereum address and return its standard form, so each wallet has one spelling."""
    if not Web3.is_address(value):
        raise ValueError("not a valid wallet address")
    address = Web3.to_checksum_address(value)
    # Mixed letter case is a built-in typing check. All-lower or all-upper addresses have none.
    digits = value[-40:]
    if digits not in (digits.lower(), digits.upper(), address[2:]):
        raise ValueError("wallet address has a typing mistake")
    return address


Address = Annotated[str, AfterValidator(parse_address)]
Uint256 = Annotated[int, Field(ge=0, lt=2**256)]  # the numbers Poll.sol accepts


def wallet_status(wallet: str) -> str | None:
    """The wallet's saved status. A pending wallet is saved as active once the contract has it."""
    status = wallets.status(wallet)
    if status == PENDING and poll_contract.is_registered(wallet):
        wallets.confirm(wallet)
        return ACTIVE
    return status


def registered_wallet(wallet: Annotated[Address, Form()]) -> str:
    """Runs before an endpoint that acts for a wallet, and stops the request unless it is active."""
    status = wallet_status(wallet)
    if status is None:
        raise HTTPException(403, "Wallet is not registered")
    if status == PENDING:
        raise HTTPException(403, "Registration is pending: sign and send its transaction")
    if status != ACTIVE:
        raise HTTPException(403, "Wallet is revoked")
    return wallet


RegisteredWallet = Annotated[str, Depends(registered_wallet)]


def signed_by(wallet: str, message: str, signature: str) -> bool:
    """Whether the signature was made with this wallet's private key."""
    try:
        return Account.recover_message(encode_defunct(text=message), signature=signature) == wallet
    except Exception:  # a malformed signature can fail in several ways; none of them is proof
        return False


def ready_to_sign(transaction: dict) -> dict:
    return {"status": "ready to sign", "transaction": transaction}


def not_implemented() -> JSONResponse:
    return JSONResponse({"status": "not implemented"}, status_code=501)


# ---------------------------------------------------------------- API


@app.post("/api/register", status_code=202)  # accepted, but not registered yet
def register(email: Annotated[str, Form()], wallet: Annotated[Address, Form()]):
    # The email is not verified yet.
    if wallet_status(wallet) in (ACTIVE, REVOKED):
        raise HTTPException(409, "Wallet is already registered")

    # Prepared before reserving, so a contract problem does not use up the email.
    permit = poll_contract.sign_permit(wallet)
    transaction = poll_contract.prepare(wallet, "register", permit)
    try:
        # Reserved now, or one email could collect permits for many wallets and then use them all.
        wallets.reserve(wallet, email)
    except WalletTaken:
        raise HTTPException(409, "Wallet is already registered")
    except EmailTaken:
        raise HTTPException(409, "Email already belongs to another wallet")
    return {"wallet": wallet, "status": PENDING, "permit": permit, "transaction": transaction}


@app.get("/api/registration-status")
def registration_status(wallet: Address):
    return {"wallet": wallet, "status": wallet_status(wallet) or "not registered"}


@app.post("/api/revoke")
def revoke(wallet: Annotated[Address, Form()], signature: Annotated[str, Form()]):
    if wallet_status(wallet) not in (ACTIVE, REVOKED):
        raise HTTPException(403, "Wallet is not registered")
    # Only the wallet's owner can sign this message, so nobody can revoke someone else's (D38).
    if not signed_by(wallet, f"Elections on chain: revoke {wallet}", signature):
        raise HTTPException(403, "Signature does not match this wallet")

    # The server stops the wallet at once. The transaction also revokes it in the contract, which
    # cancels its running polls (D39). Repeating the request gives the transaction again.
    wallets.revoke(wallet)
    return {"wallet": wallet, "status": REVOKED, "transaction": poll_contract.prepare(wallet, "revokeKey")}


@app.post("/api/polls")
def create_poll(
    wallet: RegisteredWallet,
    question: Annotated[str, Form()],
    options: Annotated[list[str], Form()],  # repeat the field once per option
    deadline: Annotated[Uint256, Form()],  # Unix time in seconds, as in Poll.sol
):
    return ready_to_sign(poll_contract.prepare(wallet, "createPoll", question, options, deadline))


@app.get("/api/polls/running")
def running_polls():
    return not_implemented()


@app.get("/api/polls/finished")
def finished_polls():
    return not_implemented()


@app.post("/api/vote")
def vote(
    wallet: RegisteredWallet,
    poll_id: Annotated[Uint256, Form()],
    option: Annotated[Uint256, Form()],  # option index, starting at 0, as in Poll.sol
):
    return ready_to_sign(poll_contract.prepare(wallet, "vote", poll_id, option))


# ---------------------------------------------------------------- pages


@app.get("/register")
def register_page():
    return FileResponse(PAGES / "register.html")


@app.get("/registration-status")
def registration_status_page():
    return FileResponse(PAGES / "registration_status.html")


@app.get("/revoke")
def revoke_page():
    return FileResponse(PAGES / "revoke.html")


@app.get("/create-poll")
def create_poll_page():
    return FileResponse(PAGES / "create_poll.html")


@app.get("/running")
def running_page():
    return FileResponse(PAGES / "running.html")


@app.get("/finished")
def finished_page():
    return FileResponse(PAGES / "finished.html")


@app.get("/vote")
def vote_page():
    return FileResponse(PAGES / "vote.html")
