"""R1 backend: seven API endpoints and one HTML page for each.

Working: register, registration status and revoke. The other endpoints check their input, then
answer 501 Not Implemented and repeat what they received. Requests made on behalf of a
wallet are refused with 403 unless that wallet is registered and active.
"""

from pathlib import Path
from typing import Annotated

from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi import Depends, FastAPI, Form, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import AfterValidator
from web3 import Web3

from backend.wallet_store import ACTIVE, REVOKED, EmailTaken, WalletTaken, open_wallet_store

PAGES = Path(__file__).parent / "pages"

app = FastAPI(title="Elections on chain")
wallets = open_wallet_store()


def parse_address(value: str) -> str:
    """Check an Ethereum address and return its standard form, so each wallet has one spelling."""
    if not Web3.is_address(value):
        raise ValueError("not a valid wallet address")
    return Web3.to_checksum_address(value)


Address = Annotated[str, AfterValidator(parse_address)]


def registered_wallet(wallet: Annotated[Address, Form()]) -> str:
    """Runs before an endpoint that acts for a wallet, and stops the request unless it is active."""
    status = wallets.status(wallet)
    if status is None:
        raise HTTPException(403, "Wallet is not registered")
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


def not_implemented(**received) -> JSONResponse:
    return JSONResponse({"status": "not implemented", "received": received}, status_code=501)


# ---------------------------------------------------------------- API


@app.post("/api/register", status_code=201)
def register(email: Annotated[str, Form()], wallet: Annotated[Address, Form()]):
    # The email is not verified yet.
    try:
        wallets.add(wallet, email)
    except WalletTaken:
        raise HTTPException(409, "Wallet is already registered")
    except EmailTaken:
        raise HTTPException(409, "Email has already registered a wallet")
    return {"wallet": wallet, "status": ACTIVE}


@app.get("/api/registration-status")
def registration_status(wallet: Address):
    return {"wallet": wallet, "status": wallets.status(wallet) or "not registered"}


@app.post("/api/revoke")
def revoke(wallet: RegisteredWallet, signature: Annotated[str, Form()]):
    # Only the wallet's owner can sign this message, so nobody can revoke someone else's (D38).
    if not signed_by(wallet, f"Elections on chain: revoke {wallet}", signature):
        raise HTTPException(403, "Signature does not match this wallet")
    wallets.revoke(wallet)
    return {"wallet": wallet, "status": REVOKED}


@app.post("/api/polls")
def create_poll(
    wallet: RegisteredWallet,
    question: Annotated[str, Form()],
    options: Annotated[list[str], Form()],  # repeat the field once per option
    deadline: Annotated[int, Form()],  # Unix time in seconds, as in Poll.sol
):
    return not_implemented(wallet=wallet, question=question, options=options, deadline=deadline)


@app.get("/api/polls/running")
def running_polls():
    return not_implemented()


@app.get("/api/polls/finished")
def finished_polls():
    return not_implemented()


@app.post("/api/vote")
def vote(
    wallet: RegisteredWallet,
    poll_id: Annotated[int, Form()],
    option: Annotated[int, Form()],  # option index, starting at 0, as in Poll.sol
):
    return not_implemented(wallet=wallet, poll_id=poll_id, option=option)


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
