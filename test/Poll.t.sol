// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {Poll} from "../src/Poll.sol";
import {ECDSA} from "@openzeppelin/contracts/utils/cryptography/ECDSA.sol";
import {MessageHashUtils} from "@openzeppelin/contracts/utils/cryptography/MessageHashUtils.sol";

contract PollTest is Test {
    uint256 internal constant SERVER_KEY = 0xA11CE;
    uint256 internal constant PROBATION = 7 days;
    uint256 internal constant VOTING = 30 days; // long enough to cover registration waits

    Poll internal poll;
    address internal creator = makeAddr("creator");
    address internal alice = makeAddr("alice");
    address internal bob = makeAddr("bob");
    address internal carol = makeAddr("carol");

    function setUp() public {
        poll = new Poll(vm.addr(SERVER_KEY), PROBATION);
    }

    // ---------------------------------------------------------------- helpers

    /// Permit the server signs for one wallet, bound to the target contract, this chain and the wallet.
    function _permit(Poll target, uint256 key, address wallet) internal view returns (bytes memory) {
        bytes32 digest = keccak256(abi.encode(address(target), block.chainid, wallet));
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(key, MessageHashUtils.toEthSignedMessageHash(digest));
        return abi.encodePacked(r, s, v);
    }

    function _register(address wallet) internal {
        vm.prank(wallet);
        poll.register(_permit(poll, SERVER_KEY, wallet));
    }

    /// Registers a wallet and moves the clock past probation so it can vote.
    function _registerAndWait(address wallet) internal {
        _register(wallet);
        vm.warp(block.timestamp + PROBATION);
    }

    /// Creator and voters registered and past probation; poll open for VOTING seconds from now.
    function _openPoll(address[] memory voters) internal returns (uint256 id) {
        _registerAndWait(creator);
        for (uint256 i = 0; i < voters.length; i++) {
            _registerAndWait(voters[i]);
        }
        id = _createPoll(creator, block.timestamp + VOTING);
    }

    function _options2() internal pure returns (string[] memory o) {
        o = new string[](2);
        o[0] = "Yes";
        o[1] = "No";
    }

    function _options3() internal pure returns (string[] memory o) {
        o = new string[](3);
        o[0] = "Red";
        o[1] = "Blue";
        o[2] = "Green";
    }

    function _createPoll(address by, uint256 deadline) internal returns (uint256 id) {
        vm.prank(by);
        id = poll.createPoll("What is your favourite colour?", _options3(), deadline);
    }

    function _vote(address by, uint256 id, uint256 option) internal {
        vm.prank(by);
        poll.vote(id, option);
    }

    function _voters1(address a) internal pure returns (address[] memory v) {
        v = new address[](1);
        v[0] = a;
    }

    function _voters2(address a, address b) internal pure returns (address[] memory v) {
        v = new address[](2);
        v[0] = a;
        v[1] = b;
    }

    function _voters3(address a, address b, address c) internal pure returns (address[] memory v) {
        v = new address[](3);
        v[0] = a;
        v[1] = b;
        v[2] = c;
    }

    // ---------------------------------------------------------------- constructor

    function test_ConstructorStoresSignerAndProbation() public view {
        assertEq(poll.permitSigner(), vm.addr(SERVER_KEY));
        assertEq(poll.probation(), PROBATION);
    }

    function test_ConstructorRejectsZeroSigner() public {
        vm.expectRevert(bytes("Zero permit signer"));
        new Poll(address(0), PROBATION);
    }

    // ---------------------------------------------------------------- registration

    function test_RegisterWithValidPermit() public {
        _register(alice);
        assertEq(poll.registeredAt(alice), block.timestamp);
    }

    function test_RegisterRejectsPermitFromOtherKey() public {
        vm.prank(alice);
        vm.expectRevert(bytes("Invalid permit"));
        poll.register(_permit(poll, 0xBAD, alice));
    }

    function test_RegisterRejectsPermitIssuedToAnotherWallet() public {
        // Bob reuses the permit the server issued to Alice.
        vm.prank(bob);
        vm.expectRevert(bytes("Invalid permit"));
        poll.register(_permit(poll, SERVER_KEY, alice));
    }

    function test_RegisterRejectsPermitForAnotherContract() public {
        Poll other = new Poll(vm.addr(SERVER_KEY), PROBATION);
        vm.prank(alice);
        vm.expectRevert(bytes("Invalid permit"));
        poll.register(_permit(other, SERVER_KEY, alice));
    }

    function test_RegisterRejectsPermitForAnotherChain() public {
        uint256 chainId = block.chainid;
        vm.chainId(chainId + 1);
        bytes memory permit = _permit(poll, SERVER_KEY, alice);
        vm.chainId(chainId);

        vm.prank(alice);
        vm.expectRevert(bytes("Invalid permit"));
        poll.register(permit);
    }

    function test_RegisterRejectsMalformedPermit() public {
        vm.prank(alice);
        vm.expectRevert(abi.encodeWithSelector(ECDSA.ECDSAInvalidSignatureLength.selector, 2));
        poll.register(hex"1234");
    }

    function test_RegisterTwiceReverts() public {
        _register(alice);
        vm.prank(alice);
        vm.expectRevert(bytes("Already registered"));
        poll.register(_permit(poll, SERVER_KEY, alice));
    }

    function test_RevokedWalletCannotRegister() public {
        vm.prank(alice);
        poll.revokeKey();
        vm.prank(alice);
        vm.expectRevert(bytes("Key revoked"));
        poll.register(_permit(poll, SERVER_KEY, alice));
    }

    // ---------------------------------------------------------------- T1: normal use

    function test_NormalUse_CreateRegisterVoteRead() public {
        uint256 id = _openPoll(_voters2(alice, bob));
        assertEq(id, 0);
        assertEq(poll.pollCount(), 1);

        _vote(alice, id, 2);
        _vote(bob, id, 2);

        (address c, string memory q, string[] memory opts, uint256 createdAt, uint256 dl) = poll.getPoll(id);
        assertEq(c, creator);
        assertEq(q, "What is your favourite colour?");
        assertEq(opts.length, 3);
        assertEq(opts[1], "Blue");
        assertLe(createdAt, block.timestamp);
        assertEq(dl, createdAt + VOTING);

        uint256[] memory counts = poll.getTally(id);
        assertEq(counts[0], 0);
        assertEq(counts[1], 0);
        assertEq(counts[2], 2);
        assertEq(poll.totalVotes(id), 2);
        assertTrue(poll.hasVoted(id, alice));

        vm.warp(dl + 1);
        (Poll.Outcome outcome, uint256 winner) = poll.getResult(id);
        assertEq(uint256(outcome), uint256(Poll.Outcome.Winner));
        assertEq(winner, 2);
    }

    function test_PollTagIsPublic() public view {
        assertEq(poll.TAG(), "Public");
    }

    // ---------------------------------------------------------------- creating polls

    function test_CreatePollNeedsRegistration() public {
        vm.prank(carol);
        vm.expectRevert(bytes("Not registered"));
        poll.createPoll("Q?", _options2(), block.timestamp + 1 days);
    }

    function test_CreatePollDoesNotNeedProbation() public {
        _register(creator);
        uint256 id = _createPoll(creator, block.timestamp + 1 hours);
        assertEq(poll.pollCount(), id + 1);
    }

    function test_RevokedCreatorCannotCreatePoll() public {
        _register(creator);
        vm.prank(creator);
        poll.revokeKey();
        vm.prank(creator);
        vm.expectRevert(bytes("Key revoked"));
        poll.createPoll("Q?", _options2(), block.timestamp + 1 days);
    }

    function test_CreatePollRejectsOneOption() public {
        _register(creator);
        string[] memory o = new string[](1);
        o[0] = "Only";
        vm.prank(creator);
        vm.expectRevert(bytes("Invalid option count"));
        poll.createPoll("Q?", o, block.timestamp + 1 days);
    }

    function test_CreatePollRejectsTooManyOptions() public {
        _register(creator);
        string[] memory o = new string[](11);
        for (uint256 i = 0; i < 11; i++) o[i] = "x";
        vm.prank(creator);
        vm.expectRevert(bytes("Invalid option count"));
        poll.createPoll("Q?", o, block.timestamp + 1 days);
    }

    function test_CreatePollAcceptsMaxOptions() public {
        _register(creator);
        string[] memory o = new string[](10);
        for (uint256 i = 0; i < 10; i++) o[i] = "x";
        vm.prank(creator);
        poll.createPoll("Q?", o, block.timestamp + 1 days);
        assertEq(poll.pollCount(), 1);
    }

    function test_CreatePollRejectsEmptyOption() public {
        _register(creator);
        string[] memory o = _options2();
        o[1] = "";
        vm.prank(creator);
        vm.expectRevert(bytes("Empty option"));
        poll.createPoll("Q?", o, block.timestamp + 1 days);
    }

    function test_CreatePollRejectsEmptyQuestion() public {
        _register(creator);
        vm.prank(creator);
        vm.expectRevert(bytes("Empty question"));
        poll.createPoll("", _options2(), block.timestamp + 1 days);
    }

    function test_CreatePollQuestionLengthLimit() public {
        _register(creator);
        uint256 max = poll.MAX_QUESTION_LENGTH();
        assertEq(max, 256);
        uint256 deadline = block.timestamp + 1 days;

        vm.prank(creator);
        poll.createPoll(string(new bytes(max)), _options2(), deadline);

        vm.prank(creator);
        vm.expectRevert(bytes("Question too long"));
        poll.createPoll(string(new bytes(max + 1)), _options2(), deadline);
    }

    function test_CreatePollOptionLengthLimit() public {
        _register(creator);
        uint256 max = poll.MAX_OPTION_LENGTH();
        uint256 deadline = block.timestamp + 1 days;
        string[] memory o = _options2();

        o[1] = string(new bytes(max));
        vm.prank(creator);
        poll.createPoll("Q?", o, deadline);

        o[1] = string(new bytes(max + 1));
        vm.prank(creator);
        vm.expectRevert(bytes("Option too long"));
        poll.createPoll("Q?", o, deadline);
    }

    function test_CreatePollDurationLimits() public {
        _register(creator);
        uint256 shortest = block.timestamp + poll.MIN_DURATION();
        uint256 longest = block.timestamp + poll.MAX_DURATION();

        _createPoll(creator, shortest);
        _createPoll(creator, longest);

        vm.prank(creator);
        vm.expectRevert(bytes("Invalid duration"));
        poll.createPoll("Q?", _options2(), shortest - 1);

        vm.prank(creator);
        vm.expectRevert(bytes("Invalid duration"));
        poll.createPoll("Q?", _options2(), longest + 1);
    }

    // ---------------------------------------------------------------- T2: rule-breaking votes

    function test_VoteTwiceReverts() public {
        uint256 id = _openPoll(_voters1(alice));
        _vote(alice, id, 0);

        vm.prank(alice);
        vm.expectRevert(bytes("Already voted"));
        poll.vote(id, 1);
    }

    function test_VoteAfterDeadlineReverts() public {
        uint256 id = _openPoll(_voters1(alice));
        (,,,, uint256 dl) = poll.getPoll(id);

        vm.warp(dl + 1);
        vm.prank(alice);
        vm.expectRevert(bytes("Poll has ended"));
        poll.vote(id, 0);
    }

    function test_UnregisteredVoterReverts() public {
        uint256 id = _openPoll(_voters1(alice));

        vm.prank(carol);
        vm.expectRevert(bytes("Not registered"));
        poll.vote(id, 0);
    }

    function test_VoteDuringProbationReverts() public {
        _registerAndWait(creator);
        uint256 id = _createPoll(creator, block.timestamp + VOTING);
        _register(alice);
        vm.warp(block.timestamp + PROBATION - 1);

        vm.prank(alice);
        vm.expectRevert(bytes("Still in probation"));
        poll.vote(id, 0);
    }

    function test_InvalidOptionReverts() public {
        uint256 id = _openPoll(_voters1(alice));

        vm.prank(alice);
        vm.expectRevert(bytes("Invalid option"));
        poll.vote(id, 3);
    }

    function test_VoteOnMissingPollReverts() public {
        _registerAndWait(alice);
        vm.prank(alice);
        vm.expectRevert(bytes("No such poll"));
        poll.vote(42, 0);
    }

    function test_RevokedVoterCannotVote() public {
        uint256 id = _openPoll(_voters1(alice));
        vm.prank(alice);
        poll.revokeKey();

        vm.prank(alice);
        vm.expectRevert(bytes("Key revoked"));
        poll.vote(id, 0);
    }

    function test_VoteInCancelledPollReverts() public {
        uint256 id = _openPoll(_voters1(alice));
        vm.prank(creator);
        poll.revokeKey();

        vm.prank(alice);
        vm.expectRevert(bytes("Poll cancelled"));
        poll.vote(id, 0);
    }

    function test_VoteCannotBeChanged() public {
        uint256 id = _openPoll(_voters1(alice));
        _vote(alice, id, 0);

        vm.prank(alice);
        vm.expectRevert(bytes("Already voted"));
        poll.vote(id, 2);
        assertEq(poll.getTally(id)[0], 1);
        assertEq(poll.getTally(id)[2], 0);
    }

    // ---------------------------------------------------------------- T3: edge cases

    function test_TieIsDraw() public {
        uint256 id = _openPoll(_voters2(alice, bob));
        _vote(alice, id, 0);
        _vote(bob, id, 1);

        (,,,, uint256 dl) = poll.getPoll(id);
        vm.warp(dl + 1);
        (Poll.Outcome outcome,) = poll.getResult(id);
        assertEq(uint256(outcome), uint256(Poll.Outcome.Draw));
    }

    function test_ThreeWayTieIsDraw() public {
        uint256 id = _openPoll(_voters3(alice, bob, carol));
        _vote(alice, id, 0);
        _vote(bob, id, 1);
        _vote(carol, id, 2);

        (,,,, uint256 dl) = poll.getPoll(id);
        vm.warp(dl + 1);
        (Poll.Outcome outcome,) = poll.getResult(id);
        assertEq(uint256(outcome), uint256(Poll.Outcome.Draw));
    }

    function test_NoVotesOutcome() public {
        uint256 id = _openPoll(_voters1(alice));

        (,,,, uint256 dl) = poll.getPoll(id);
        vm.warp(dl + 1);
        (Poll.Outcome outcome,) = poll.getResult(id);
        assertEq(uint256(outcome), uint256(Poll.Outcome.NoVotes));
    }

    function test_WinnerOutcome() public {
        uint256 id = _openPoll(_voters3(alice, bob, carol));
        _vote(alice, id, 1);
        _vote(bob, id, 1);
        _vote(carol, id, 0);

        (,,,, uint256 dl) = poll.getPoll(id);
        vm.warp(dl + 1);
        (Poll.Outcome outcome, uint256 winner) = poll.getResult(id);
        assertEq(uint256(outcome), uint256(Poll.Outcome.Winner));
        assertEq(winner, 1);
    }

    function test_ResultIsPendingWhileRunning() public {
        uint256 id = _openPoll(_voters1(alice));
        _vote(alice, id, 0);

        (Poll.Outcome outcome,) = poll.getResult(id);
        assertEq(uint256(outcome), uint256(Poll.Outcome.Pending));
    }

    function test_VoteAtExactDeadlineAccepted() public {
        uint256 id = _openPoll(_voters1(alice));
        (,,,, uint256 dl) = poll.getPoll(id);

        vm.warp(dl);
        _vote(alice, id, 0);
        assertEq(poll.totalVotes(id), 1);
    }

    function test_ReadsOfMissingPollRevert() public {
        vm.expectRevert(bytes("No such poll"));
        poll.getResult(0);
        vm.expectRevert(bytes("No such poll"));
        poll.isCancelled(0);
        vm.expectRevert(bytes("No such poll"));
        poll.cancelledAt(0);
        vm.expectRevert(bytes("No such poll"));
        poll.totalVotes(0);
    }

    // ---------------------------------------------------------------- T4: time travel

    function test_ProbationIsExactlySevenDays() public {
        _registerAndWait(creator);
        uint256 id = _createPoll(creator, block.timestamp + VOTING);
        uint256 registeredTime = block.timestamp;
        _register(alice);

        vm.warp(registeredTime + PROBATION - 1);
        vm.prank(alice);
        vm.expectRevert(bytes("Still in probation"));
        poll.vote(id, 0);

        vm.warp(registeredTime + PROBATION);
        _vote(alice, id, 0);
        assertEq(poll.totalVotes(id), 1);
    }

    function test_ZeroProbationDeploymentVotesImmediately() public {
        Poll quick = new Poll(vm.addr(SERVER_KEY), 0);
        vm.prank(creator);
        quick.register(_permit(quick, SERVER_KEY, creator));
        vm.prank(alice);
        quick.register(_permit(quick, SERVER_KEY, alice));

        vm.prank(creator);
        quick.createPoll("Q?", _options2(), block.timestamp + 1 hours);
        vm.prank(alice);
        quick.vote(0, 1);
        assertEq(quick.totalVotes(0), 1);
    }

    // ---------------------------------------------------------------- key revocation and cancellation

    function test_RevokeKeyOnlyOnce() public {
        vm.prank(alice);
        poll.revokeKey();
        vm.prank(alice);
        vm.expectRevert(bytes("Already revoked"));
        poll.revokeKey();
    }

    function test_CreatorRevocationDuringPollCancelsIt() public {
        uint256 id = _openPoll(_voters1(alice));
        _vote(alice, id, 0);

        vm.warp(block.timestamp + 1 hours);
        vm.prank(creator);
        poll.revokeKey();
        uint256 revokedTime = block.timestamp;

        assertTrue(poll.isCancelled(id));
        assertEq(poll.cancelledAt(id), revokedTime);

        // A cancelled poll stays visible with its counts, and has no result (D39, D45).
        (,,,, uint256 dl) = poll.getPoll(id);
        vm.warp(dl + 1);
        (Poll.Outcome outcome,) = poll.getResult(id);
        assertEq(uint256(outcome), uint256(Poll.Outcome.Cancelled));
        assertEq(poll.getTally(id)[0], 1);
        assertEq(poll.totalVotes(id), 1);
    }

    function test_CreatorRevocationAtExactDeadlineCancels() public {
        uint256 id = _openPoll(_voters1(alice));
        (,,,, uint256 dl) = poll.getPoll(id);

        vm.warp(dl);
        vm.prank(creator);
        poll.revokeKey();

        assertTrue(poll.isCancelled(id));
        assertEq(poll.cancelledAt(id), dl);
    }

    function test_CreatorRevocationAfterDeadlineDoesNotCancel() public {
        uint256 id = _openPoll(_voters1(alice));
        _vote(alice, id, 1);

        (,,,, uint256 dl) = poll.getPoll(id);
        vm.warp(dl + 1);
        vm.prank(creator);
        poll.revokeKey();

        assertFalse(poll.isCancelled(id));
        assertEq(poll.cancelledAt(id), 0);
        (Poll.Outcome outcome, uint256 winner) = poll.getResult(id);
        assertEq(uint256(outcome), uint256(Poll.Outcome.Winner));
        assertEq(winner, 1);
    }

    function test_RevocationOfVoterDoesNotCancelPoll() public {
        uint256 id = _openPoll(_voters1(alice));

        vm.prank(alice);
        poll.revokeKey();

        assertFalse(poll.isCancelled(id));
    }

    function test_RevokedVoterKeepsCastVote() public {
        uint256 id = _openPoll(_voters1(alice));
        _vote(alice, id, 2);

        vm.prank(alice);
        poll.revokeKey();

        assertTrue(poll.hasVoted(id, alice));
        assertEq(poll.getTally(id)[2], 1);
    }

    // ---------------------------------------------------------------- events

    function test_EmitsEvents() public {
        Poll quick = new Poll(vm.addr(SERVER_KEY), 0);
        bytes memory permit = _permit(quick, SERVER_KEY, alice);
        uint256 deadline = block.timestamp + 1 days;
        vm.startPrank(alice);

        vm.expectEmit(address(quick));
        emit Poll.Registered(alice, block.timestamp);
        quick.register(permit);

        vm.expectEmit(address(quick));
        emit Poll.PollCreated(0, alice, deadline);
        quick.createPoll("Q?", _options2(), deadline);

        vm.expectEmit(address(quick));
        emit Poll.Voted(0, alice, 1);
        quick.vote(0, 1);

        vm.expectEmit(address(quick));
        emit Poll.KeyRevoked(alice, block.timestamp);
        quick.revokeKey();

        vm.stopPrank();
    }
}
