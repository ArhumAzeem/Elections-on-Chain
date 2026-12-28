// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ECDSA} from "@openzeppelin/contracts/utils/cryptography/ECDSA.sol";
import {MessageHashUtils} from "@openzeppelin/contracts/utils/cryptography/MessageHashUtils.sol";

/// @title Poll
/// @notice Public voting forum contract (release R1). One contract hosts many polls.
/// Wallets register with a permit signed by the server, wait out probation, then vote
/// once per poll. Votes are public at once. No operator has special powers here (D37).
contract Poll {
    enum Outcome {
        Pending,   // poll still running
        Cancelled, // creator revoked their key while the poll was running (D39)
        NoVotes,   // poll ended with no votes (S3)
        Draw,      // poll ended with a tie for the most votes (D20)
        Winner     // poll ended with one option holding the most votes
    }

    struct PollInfo {
        address creator;
        string question;
        string[] options;
        uint256 createdAt;
        uint256 deadline;
    }

    uint256 public constant MIN_OPTIONS = 2;
    uint256 public constant MAX_OPTIONS = 10;
    // Text limits are in bytes: one per plain English character, more for accents and emoji.
    uint256 public constant MAX_QUESTION_LENGTH = 256;
    uint256 public constant MAX_OPTION_LENGTH = 80;
    uint256 public constant MIN_DURATION = 1 hours;
    uint256 public constant MAX_DURATION = 90 days;
    string public constant TAG = "Public";

    /// @notice Server key that signs registration permits (D9).
    address public immutable permitSigner;
    /// @notice Seconds between registration and a wallet's first vote (D6, D10).
    /// Set at deployment only; production uses 7 days, test deployments may use less (D43).
    uint256 public immutable probation;

    uint256 public pollCount;
    mapping(uint256 => PollInfo) private polls;
    mapping(uint256 => mapping(uint256 => uint256)) private tally; // pollId => option => votes
    mapping(uint256 => uint256) private voteCount;                 // pollId => votes cast
    mapping(uint256 => mapping(address => bool)) public hasVoted;  // pollId => wallet => voted

    mapping(address => uint256) public registeredAt; // 0 if not registered
    mapping(address => uint256) public revokedAt;    // 0 if key not revoked

    event Registered(address indexed wallet, uint256 time);
    event KeyRevoked(address indexed wallet, uint256 time);
    event PollCreated(uint256 indexed pollId, address indexed creator, uint256 deadline);
    event Voted(uint256 indexed pollId, address indexed voter, uint256 option);

    constructor(address _permitSigner, uint256 _probation) {
        require(_permitSigner != address(0), "Zero permit signer");
        permitSigner = _permitSigner;
        probation = _probation;
    }

    // ---------------------------------------------------------------- registration

    /// @notice Register the caller's wallet with a permit signed by the server.
    /// The permit is bound to this contract, this chain and this wallet, and a wallet
    /// registers once, so each permit works once.
    function register(bytes calldata permit) external {
        require(registeredAt[msg.sender] == 0, "Already registered");
        require(revokedAt[msg.sender] == 0, "Key revoked");

        bytes32 digest = keccak256(abi.encode(address(this), block.chainid, msg.sender));
        address signer = ECDSA.recover(MessageHashUtils.toEthSignedMessageHash(digest), permit);
        require(signer == permitSigner, "Invalid permit");

        registeredAt[msg.sender] = block.timestamp;
        emit Registered(msg.sender, block.timestamp);
    }

    /// @notice Revoke the caller's own key. Votes already cast stay (D38).
    /// Running polls created by this key are cancelled (D39); see `isCancelled`.
    function revokeKey() external {
        require(revokedAt[msg.sender] == 0, "Already revoked");

        revokedAt[msg.sender] = block.timestamp;
        emit KeyRevoked(msg.sender, block.timestamp);
    }

    // ---------------------------------------------------------------- polls

    /// @notice Create a poll. Needs a registered, unrevoked wallet; probation is not required (S1).
    /// The question and options are stored on the chain and cannot be edited (D30).
    function createPoll(
        string calldata question,
        string[] calldata options,
        uint256 deadline
    ) external returns (uint256 pollId) {
        _requireActive(msg.sender);
        require(bytes(question).length > 0, "Empty question");
        require(bytes(question).length <= MAX_QUESTION_LENGTH, "Question too long");
        require(options.length >= MIN_OPTIONS && options.length <= MAX_OPTIONS, "Invalid option count");
        for (uint256 i = 0; i < options.length; i++) {
            require(bytes(options[i]).length > 0, "Empty option");
            require(bytes(options[i]).length <= MAX_OPTION_LENGTH, "Option too long");
        }
        require(
            deadline >= block.timestamp + MIN_DURATION && deadline <= block.timestamp + MAX_DURATION,
            "Invalid duration"
        );

        pollId = pollCount++;
        PollInfo storage p = polls[pollId];
        p.creator = msg.sender;
        p.question = question;
        p.createdAt = block.timestamp;
        p.deadline = deadline;
        for (uint256 i = 0; i < options.length; i++) {
            p.options.push(options[i]);
        }

        emit PollCreated(pollId, msg.sender, deadline);
    }

    /// @notice Vote for one option. One vote per wallet per poll; votes cannot be changed (D19).
    function vote(uint256 pollId, uint256 option) external {
        require(pollId < pollCount, "No such poll");
        _requireActive(msg.sender);
        require(block.timestamp >= registeredAt[msg.sender] + probation, "Still in probation");

        PollInfo storage p = polls[pollId];
        require(!isCancelled(pollId), "Poll cancelled");
        require(block.timestamp <= p.deadline, "Poll has ended");
        require(option < p.options.length, "Invalid option");
        require(!hasVoted[pollId][msg.sender], "Already voted");

        hasVoted[pollId][msg.sender] = true;
        tally[pollId][option] += 1;
        voteCount[pollId] += 1;

        emit Voted(pollId, msg.sender, option);
    }

    // ---------------------------------------------------------------- reads

    /// @notice A poll is cancelled when its creator's key was revoked before the deadline.
    function isCancelled(uint256 pollId) public view returns (bool) {
        require(pollId < pollCount, "No such poll");
        PollInfo storage p = polls[pollId];
        uint256 revoked = revokedAt[p.creator];
        return revoked != 0 && revoked <= p.deadline;
    }

    /// @notice Time the poll was cancelled (the creator's revocation time), or 0 if not cancelled.
    function cancelledAt(uint256 pollId) external view returns (uint256) {
        return isCancelled(pollId) ? revokedAt[polls[pollId].creator] : 0;
    }

    function getPoll(uint256 pollId)
        external
        view
        returns (address creator, string memory question, string[] memory options, uint256 createdAt, uint256 deadline)
    {
        require(pollId < pollCount, "No such poll");
        PollInfo storage p = polls[pollId];
        return (p.creator, p.question, p.options, p.createdAt, p.deadline);
    }

    /// @notice Total votes cast in a poll.
    function totalVotes(uint256 pollId) external view returns (uint256) {
        require(pollId < pollCount, "No such poll");
        return voteCount[pollId];
    }

    /// @notice Votes per option, in the order the options were given.
    function getTally(uint256 pollId) external view returns (uint256[] memory counts) {
        require(pollId < pollCount, "No such poll");
        uint256 n = polls[pollId].options.length;
        counts = new uint256[](n);
        for (uint256 i = 0; i < n; i++) {
            counts[i] = tally[pollId][i];
        }
    }

    /// @notice Result of a poll. `winner` is the option index when the outcome is Winner, otherwise 0.
    function getResult(uint256 pollId) external view returns (Outcome outcome, uint256 winner) {
        require(pollId < pollCount, "No such poll");
        if (isCancelled(pollId)) return (Outcome.Cancelled, 0);
        if (block.timestamp <= polls[pollId].deadline) return (Outcome.Pending, 0);
        if (voteCount[pollId] == 0) return (Outcome.NoVotes, 0);

        uint256 n = polls[pollId].options.length;
        uint256 best = 0;
        uint256 bestIndex = 0;
        uint256 bestCount = 0;
        for (uint256 i = 0; i < n; i++) {
            uint256 c = tally[pollId][i];
            if (c > best) {
                best = c;
                bestIndex = i;
                bestCount = 1;
            } else if (c == best) {
                bestCount += 1;
            }
        }
        if (bestCount > 1) return (Outcome.Draw, 0);
        return (Outcome.Winner, bestIndex);
    }

    // ---------------------------------------------------------------- internal

    function _requireActive(address wallet) internal view {
        require(registeredAt[wallet] != 0, "Not registered");
        require(revokedAt[wallet] == 0, "Key revoked");
    }
}
