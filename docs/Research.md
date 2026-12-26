# Blockchain — Phase 1: Research & Conceptual Understanding

**Day:** 1  
**Phase:** Research & Conceptual Understanding

---

## 1. Initial Understanding

### 1.1 What I Already Know

- Blockchain is a decentralized way of storing data that is protected against modification.
    
- Everyone can see the stored information, and anyone can verify transactions.
    
- Incorrect data introduced into the blockchain can affect the correctness of the entire system.
    
- Blockchain is commonly used in cryptocurrency.
    

### 1.2 What I Don't Know Yet

- How blockchain works internally.
    
- How blockchain can be implemented in different applications.
    

---

## 2. Research Notes

### 2.1 YouTube — Blockchain Development Overview

Blockchain is a Web3 technology.

There are two broad development areas:

- **Core Development:** Working on the underlying blockchain technology.
    
- **Application Development:** Building applications that interact with blockchain networks.
    

#### Important Application Development Technologies

|Technology|Purpose / Description|
|---|---|
|Solidity|Smart contract development.|
|Web3.js|Integrating applications with blockchain.|
|Truffle|Writing smart contracts.|
|Ganache|Offline testing and mocking.|
|MetaMask|Browser extension that allows users to perform transactions.|
|DApp|Decentralized Application.|

---

## 3. NIST IR 8202 — Blockchain Technology Overview

### 3.1 Definition

Blockchains are distributed digital ledgers of cryptographically signed transactions grouped into blocks.

Each block is cryptographically linked to the previous one, making the blockchain tamper-evident. This happens after validation and a consensus decision.

As new blocks are added, older blocks become increasingly difficult to modify, creating tamper resistance.

New blocks are replicated across copies of the ledger within the network, and conflicts are resolved automatically using established rules.

### 3.2 Key Characteristics

- **Decentralization:** No single owner.
    
- **Availability:** No single point of failure.
    
- **Transparency:** Transactions are publicly visible.
    
- **Pseudonymity:** Owners use pseudonyms.
    
- **Immutability:** Transactions cannot be overwritten.
    
- **Cryptographic Security:** Data is protected against tampering.
    
- **Shared Ledger:** Information is shared across the network.
    
- **Distribution:** Data is distributed across multiple locations.
    
- **Scalability:** Identified as a key characteristic. [Unclear in original notes]
    

### 3.3 Types of Blockchain Networks

There are two categories of blockchain networks:

#### 3.3.1 Permissionless Blockchains

- Open to the public.
    
- Usually open source.
    
- Anyone can read or publish information.
    
- Bad actors pose a security threat.
    
- Security is maintained through consensus mechanisms.
    

#### 3.3.2 Permissioned Blockchains

- Require permission from a centralized or decentralized authority to read or publish information.
    
- Access permissions can be revoked at any time.
    
- Consensus protocols are generally softer and faster because participant identities are established.
    
- Useful for known entities working together.
    
- Enable continuous auditing rather than periodic audits.
    
- Privacy can be maintained more easily.
    
- Since users are identified before authorization, bad actors are easier to identify.
    
- Useful in legal contexts.
    

---

## 4. Core Blockchain Components

### 4.1 Hash Functions

Hash functions are used to generate a checksum (hash digest) from data.

#### Checksum and Its Use in Blockchain

The hash of the current block's data is stored in its header, and the hash of that header is stored in the next block.

This creates a chain of dependencies between blocks:

- The current block's data is protected through its hash.
    
- The next block stores the hash of the current block's header.
    
- This process continues throughout the blockchain.
    

The relationship resembles a row of dominoes, where modifying one element affects the subsequent elements.

#### Nonce

A nonce is a number added to the data to produce a different checksum for the same data.

The relationship can be represented as:

```
hash(data + nonce) = digest
```

### 4.2 Transactions

A transaction represents an interaction between two parties.

It generally includes:

- Asset.
    
- Public key.
    
- Address.
    

Additional observations:

- Transactions are propagated through the network.
    
- Some implementations also add empty blocks to prevent bad actors from catching up. [Unclear in original notes]
    
- Assets can be split or combined, with corresponding changes to their value.
    

### 4.3 Cryptographic Keys

Asymmetric-key cryptography enables a trust relationship between users who do not know or trust one another.

It provides a mechanism to:

- Verify the integrity of transactions.
    
- Verify the authenticity of transactions.
    
- Allow transactions to remain public.
    

### 4.4 Addresses

Addresses are public-facing strings created by hashing the public key together with a few other elements.

Examples and observations:

- Quick Response Codes (QR codes) can represent addresses.
    
- Implementations use addresses as the `to` and `from` endpoints of transactions.
    
- A single user can have multiple addresses.
    

### 4.5 Wallets

Wallets store:

- Private keys.
    
- Public keys.
    
- Addresses.
    

### 4.6 Ledgers

The blockchain itself serves as the ledger.

#### Advantages Over Centralized Storage

- Backup.
    
- No single point of failure.
    
- No dependence on a single geographic location.
    
- Protection against network outages.
    
- Transparency.
    
- Valid transactions.
    
- Resistance to tampering.
    
- Fail-safe operation.
    

These benefits are attributed to distribution.

The underlying idea is that trust is transferred from a central authority to the public.

---

## 5. Blocks and the Blockchain Structure

### 5.1 Block Creation and Publication

When someone wants to make a transaction, they propagate it across the network.

However, the transaction only becomes part of the blockchain when a publishing node publishes a block containing it.

A block contains:

1. A header.
    
2. A list of valid and authentic transactions.
    

Transactions are generally validated by checking ownership through digital signatures.

Other participants can validate the published block and may even reject it.

### 5.2 Block Header

A block header usually contains the following information:

|Field|Description|
|---|---|
|Block number|The header number.|
|Previous block hash|Hash of the previous block.|
|Timestamp|Time associated with the block.|
|Data hash|Hash of the block's data.|
|Size|Block size.|
|Nonce|Nonce value.|

### 5.3 Chaining Blocks

Blocks are chained together by including the hash digest of the previous block's header in each subsequent block.

This forms the blockchain.

**Impact of modifying a block:**

- Editing one block changes its hash.
    
- Subsequent blocks contain the previous block's original hash.
    
- Consequently, modifying one block can make subsequent blocks invalid.
    

## 6. Consensus Mechanisms

### 6.1 Purpose of Consensus

Consensus mechanisms determine:

- Who will publish the next block.
- How conflicts are resolved.
- How simultaneous block publishing is handled.

Blockchain technologies use consensus models to enable a group of mutually distrusting users to work together.

Key observations:

- The first block in a blockchain is called the **Genesis Block**. It often has a hash of `0x00000000`.
- All users agree on and can validate the current system state.
- Users also agree on the consensus model used to publish and add blocks.
- When two valid chains exist, the longer chain is generally retained.
- Greater trust between participants generally allows for less intensive consensus models.

### 6.2 Types of Consensus Mechanisms

#### 6.2.1 Proof of Work (PoW)

- Whoever solves a mathematical puzzle first gets to publish the next block.
- Puzzle difficulty is controlled to regulate the block publishing rate.
- In Bitcoin, the puzzle involves finding a hash with a required number of leading zeros by changing the nonce.
- The puzzles are independent.
- Once solved:
  1. The block and its nonce are propagated across the network.
  2. Other full nodes validate the block.
  3. The block is added to their copies of the blockchain.
- The nonce serves as proof of work.
- This mechanism helps defend against attackers creating multiple nodes.

#### 6.2.2 Proof of Stake (PoS)

- Prioritizes users who have more at stake to lose if the system fails.
- There are multiple ways to select the user with the highest stake as the publishing node, including:
  - Random selection.
  - Age-based selection.
  - Delegation.
  - Voting on blocks.
- This model incentivizes wealthier participants.

#### 6.2.3 Round Robin

- Usually used in permissioned networks.
- Trusted nodes take turns publishing blocks.

#### 6.2.4 Proof of Authority / Identity

- The identity of the publishing node is revealed.
- The publishing node's identity is at stake.
- This model usually operates in high-trust environments.

### 6.3 Conflict Resolution

Conflict resolution is performed quickly to reduce potential damage.

Key observations:

- The longer chain is generally retained.
- Conflicts usually occur due to network latency.
- A transaction is considered accepted once its block becomes sufficiently old in the blockchain's history.
- The older a block becomes, the greater the chance that it will remain in the selected chain.
- Transactions from unselected chains return to the pending transaction pool.

### 6.4 Forks and Blockchain Updates

Soft forks and hard forks are used to update the system.

- These updates work when a sufficient number of nodes adopt the changes.
- Users running different hard-fork versions cannot interact with one another.
- Any change to the hashing algorithm requires a hard fork.
- Post-quantum cryptography is mentioned as a potential reason why a hashing algorithm change may become necessary.

---

## 7. Smart Contracts

Smart contracts consist of **data plus code**.

Their purpose, as noted, is to maintain the integrity of transactions.

---

## 8. Security Considerations and Miscellaneous Observations

### 8.1 Blockchain Security

- The tail blocks are not secure, so users wait for additional blocks before considering them secure.
- A 51% attack is simple but expensive.
- Developers and publishing nodes carry influence.

### 8.2 Additional Topic

**NIST IR 8202 — Section 7.5.1: Cyber and Network-Based Attacks**

[Further notes not provided.]

---

## 9. Satoshi Nakamoto's Paper

The following observations were taken from Satoshi Nakamoto's paper:

- The system is secure as long as honest nodes collectively control more CPU power than any cooperating group of attacker nodes.
- To perform a transaction, a user only needs to maintain a copy of the block headers of the longest proof-of-work chain.
- The user can obtain these headers by querying network nodes until convinced that they have the longest chain.

---

## 10. References

1. **NIST IR 8202 — Blockchain Technology Overview**
2. **YouTube — Blockchain Development Overview** [Original video title and URL not provided]
3. **Satoshi Nakamoto — Bitcoin: A Peer-to-Peer Electronic Cash System**
---

*Formatted and organized with assistance from ChatGPT (GPT-6).*