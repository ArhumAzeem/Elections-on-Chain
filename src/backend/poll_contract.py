"""The backend's connection to Poll.sol.

The server never sends transactions. It prepares them, and the wallet signs and sends them.
"""

import json

from eth_abi import encode
from eth_account import Account
from eth_account.messages import encode_defunct
from requests.exceptions import RequestException
from web3 import Web3
from web3.exceptions import ContractLogicError

from backend.settings import PROJECT_ROOT, setting

ABI_FILE = PROJECT_ROOT / "out" / "Poll.sol" / "Poll.json"  # written by `forge build`

CHAIN_TIMEOUT = 5  # seconds to wait for the blockchain to answer


class ContractRejected(Exception):
    """The contract refused the action. The message is the contract's own reason."""


class ContractUnavailable(Exception):
    """The blockchain cannot be reached, or there is no contract at POLL_ADDRESS."""


class PollContract:
    def __init__(self, rpc_url: str, address: str, abi: list, permit_key: str):
        # By default web3 keeps retrying for minutes, and the user's request would hang with it.
        provider = Web3.HTTPProvider(
            rpc_url, request_kwargs={"timeout": CHAIN_TIMEOUT}, exception_retry_configuration=None
        )
        self.web3 = Web3(provider)
        self.contract = self.web3.eth.contract(address=Web3.to_checksum_address(address), abi=abi)
        self.permit_key = permit_key

    def sign_permit(self, wallet: str) -> str:
        """The server's approval of one wallet, for this contract on this chain only (D9)."""
        self._check_available()
        digest = Web3.keccak(
            encode(["address", "uint256", "address"], [self.contract.address, self.web3.eth.chain_id, wallet])
        )
        signature = Account.sign_message(encode_defunct(digest), self.permit_key).signature
        return Web3.to_hex(signature)

    def is_registered(self, wallet: str) -> bool:
        """Whether the wallet's own registration transaction has reached the contract."""
        self._check_available()
        return self.contract.functions.registeredAt(wallet).call() != 0

    def prepare(self, wallet: str, function: str, *args) -> dict:
        """Trial-run a contract function as this wallet, and return the transaction for it to sign.

        Nothing is saved by the trial run. The contract checks every rule again when the
        real transaction arrives.
        """
        self._check_available()
        try:
            # "pending" uses the time of the next block, so deadlines are checked against now.
            self.contract.functions[function](*args).call({"from": wallet}, "pending")
        except ContractLogicError as error:
            reason = (error.message or "unknown reason").removeprefix("execution reverted: ")
            raise ContractRejected(reason)
        return {
            "from": wallet,
            "to": self.contract.address,
            "data": self.contract.encode_abi(function, args=list(args)),
            "chainId": Web3.to_hex(self.web3.eth.chain_id),
        }

    def _check_available(self) -> None:
        try:
            code = self.web3.eth.get_code(self.contract.address)
        except RequestException:
            raise ContractUnavailable("Cannot reach the blockchain at RPC_URL")
        if not code:
            raise ContractUnavailable("No contract at POLL_ADDRESS")


def open_poll_contract() -> PollContract:
    if not ABI_FILE.exists():
        raise RuntimeError("The contract is not compiled: run `forge build`")
    return PollContract(
        rpc_url=setting("RPC_URL"),
        address=setting("POLL_ADDRESS"),
        abi=json.loads(ABI_FILE.read_text())["abi"],
        permit_key=setting("PERMIT_SIGNER_KEY"),
    )
