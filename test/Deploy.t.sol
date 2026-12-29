// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {Deploy} from "../script/Deploy.s.sol";
import {Poll} from "../src/Poll.sol";

contract DeployTest is Test {
    /// One test, because settings are shared by all tests and those run in parallel.
    function test_DeployUsesSettings() public {
        Deploy script = new Deploy();

        vm.setEnv("PERMIT_SIGNER_KEY", "0xA11CE");
        vm.setEnv("PROBATION_SECONDS", "604800");
        Poll production = script.run();
        assertEq(production.permitSigner(), vm.addr(0xA11CE));
        assertEq(production.probation(), 7 days);
        assertEq(production.pollCount(), 0);

        vm.setEnv("PROBATION_SECONDS", "0");
        assertEq(script.run().probation(), 0);

        vm.setEnv("PERMIT_SIGNER_KEY", "");
        vm.expectRevert();
        script.run();
    }
}
