// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Script} from "forge-std/Script.sol";
import {Poll} from "../src/Poll.sol";

/// @notice Deploys Poll. Reads PERMIT_SIGNER_KEY and PROBATION_SECONDS from .env.
contract Deploy is Script {
    function run() external returns (Poll poll) {
        // Only the signer's address goes on the chain; the key stays on the server.
        address permitSigner = vm.addr(vm.envUint("PERMIT_SIGNER_KEY"));
        // A deployment that forgets the setting gets the real 7-day rule (D10, D43).
        uint256 probation = vm.envOr("PROBATION_SECONDS", uint256(7 days));

        vm.startBroadcast();
        poll = new Poll(permitSigner, probation);
        vm.stopBroadcast();
    }
}
