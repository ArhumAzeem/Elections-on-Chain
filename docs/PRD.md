# PRD: Public Voting Forum

**Status:** Final draft for review
**Date:** 2026-12-26
**Build plan:** [RELEASE_PLAN.md](RELEASE_PLAN.md)

D-numbers refer to the [decision log](#10-decision-log). S-numbers are
[mentor suggestions](#9-adopted-suggestions) adopted while finalising this document.

## 1. Summary

A public web forum where anyone can start a poll, people vote under pseudonyms, and results
update live. A smart contract stores the votes and enforces the rules, so nobody, including the
operator, can quietly alter a recorded vote.

## 2. Problem and users

**Problem:** when a poll is backed by an ordinary database, voters cannot easily check that the
operator, or someone who broke into the database, left the results alone.

**Main use case:** a public forum where anyone can start a poll. (D12)

**Special use case, later:** student elections with up to about 1,000 voters, open for one day.

**Why not a database that publishes signed votes?** A database shows only what its operator
chooses to publish: votes can be dropped, or different people shown different lists. Here
independent parties hold one shared record, so a recorded vote cannot quietly disappear and
everyone counts the same list.

## 3. Trust model

> Users do not have to trust the operator to keep and count recorded votes correctly. They do
> have to trust the operator to issue voting permits honestly.

| Actor | What they could try | Response | Status |
|---|---|---|---|
| Operator | Change or delete a recorded vote | Prevented by the contract and the chain | Prevented (D1) |
| Operator | Show false results on the website | Anyone can read the contract directly | Detectable |
| Operator | Switch probation off, or change rules during a poll | No operator powers in the contract | Prevented (D36, D37) |
| Operator | Give permits to fake voters, or refuse real ones | Registrations are public and countable | Accepted risk, disclosed (D9) |
| Operator | Record which email belongs to which wallet | The link is not stored, but the server sees both when it signs | Accepted risk, disclosed (D15) |
| Voter | Vote twice, vote late, or skip the website | Rejected by the contract | Prevented (D9, D19, D26) |
| Voter | Vote from many wallets | Email verification and probation | Reduced, not prevented (D5, D6) |
| Poll creator | Change the question after people vote | Text is stored on the chain | Prevented (D30) |
| Poll creator | Cancel a poll they are losing | Cancellation and counts stay visible | Accepted risk, disclosed (D39, D45) |
| Thief | Use a stolen server key to approve fake voters | Probation delays the effect; see section 6 | Reduced |
| Vote buyer | Pay a voter to prove how they voted | None | Accepted risk |

**Privacy claim:** the public record shows wallets, not names. Do not claim that nobody can know
who voted.

## 4. First release requirements

This is R1 in the release plan: 4 days of work. (D40, D46)

### Polls
- A registered wallet can create a poll with a question, options and a deadline. (S1)
- The full text is stored on the chain and cannot be edited. (D30)
- Every poll shows a "Public" tag, using colour and text. (D3, D7)

### Voting
- One vote per wallet per poll. A vote cannot be changed, and the website asks for confirmation
  first. (D19)
- All votes in this release are public at once, and the website says so before voting. (S2)
- The contract rejects votes after the deadline. (D26)
- A tie is declared a draw. A poll with no votes shows "No votes". (D20, S3)

### Eligibility
- A voter verifies an email address, and the server signs a permit for their wallet. (D5, D9)
- One permit per email. Emails are stored only as a keyed hash, apart from vote data and never
  with the wallet. (D15, D17, S4)
- The wallet registers in the contract with its permit, and can vote 7 days later. (D6, D10)
- Probation length is set at deployment. Test and demo deployments may use a shorter time or
  none; production has no switch. (D43)

### Wallets and fees
- The website creates the wallet in the browser, and the user can save the key. (D28, D41)
- The contract identifies the voter by the sending wallet. (D44)
- The server sends each wallet a small amount of test coins so it can register, vote and create
  polls. Voters never pay or handle coins. (D27, D29, D44)
- Before paying, the server checks that the email is verified and the wallet has not been funded.
  Verification emails are rate-limited. (S5)
- There is no key recovery. (S6)

### Revoking keys
- A user can revoke their own key. Votes already cast stay. (D38)
- If a creator revokes their key during a poll, the poll is cancelled without a result. (D39)
- A cancelled poll stays visible with the reason, time and vote counts. (D45)

### Live results
- A vote shows as "pending", then "confirmed" after a set number of blocks, 5 by default.
  (D34, S7)
- The database is a copy of the chain. After downtime, the server resumes from the last block it
  processed. One row per wallet per poll makes repeated events harmless. (D31, D33, S8)
- While catching up, the counter shows its last number marked "updating". If the copy still
  disagrees, the contract is right and the copy is rebuilt. (D35)
- Final results are read from the contract. Anyone can recount from the public votes. (D14)

## 5. Architecture

| Where | What |
|---|---|
| On the chain (public test network) | Registrations, poll text, votes, deadlines, tallies |
| Server | Email verification, permits, funding wallets, listening for contract events |
| Database | Hashed emails (kept separately) and a rebuildable copy of chain data |
| Browser | Website, wallet and private key |

## 6. When things go wrong

- **Contract bug:** deploy a fixed contract for new polls; running polls finish on the old one.
  Affected results are recalculated afterwards. A changed result needs operator approval, and
  participants are notified on the website. (D36)
- **Stolen server key:** stop using it, deploy a contract with a new key, publish when it leaked,
  and flag affected polls. (S9)
- **Test network retired or slow:** deployment is scripted, so the contract can move.

## 7. Later releases

Each release is 4 days of work. (D46)

| Release | Feature | Design already decided |
|---|---|---|
| R2 | Moderation agent | Checks text before it reaches the chain (D32) |
| R2 | Invite-only polls | The creator picks voters, and can add them only in the first half of voting (D2, D8, D42) |
| R3 | School elections | School-domain email and a wallet valid for one election; no 7-day wait (D13) |
| R3 | Creator profiles | Track record (D11) |
| R4 | Hidden votes | The voter chooses; the creator can preselect hidden only. The server holds the voter's signed transaction, gives a receipt and publishes in batches. Hidden voting closes at 90% of the voting period (D18, D21, D22, D24, D25) |
| R4 | Batched counter | Interval adapts to the voting rate, with an indicator for the next update (D16) |
| Not scheduled | Badges and violations, comments, search, passkeys, zero-knowledge proofs | Badges are decided (D11); the rest is not designed yet |

## 8. Known limits and open points

- **No moderation until R2.** Poll text can never be deleted from the chain, so the
  demo link should go only to people you trust.
- **Newcomers cannot vote in a poll that closes within 7 days** of their registration.
- **Correction approval (D36)** lets the operator block a correction. Publishing both results
  every time would avoid this.
- **Undecided:** who judges a creator "violation", and how a creator appeals a moderation decision.

## 9. Adopted suggestions

These came from the mentor, not from the student's interview answers.

| # | Suggestion |
|---|---|
| S1 | Creating a poll needs a registered wallet, but not completed probation |
| S2 | All votes are public in the first release, with a clear warning |
| S3 | A poll without votes shows "No votes" instead of a draw |
| S4 | Hashed emails use a separate database now; a separate server comes in R2 |
| S5 | One funding per verified wallet, and rate-limited emails |
| S6 | No key recovery |
| S7 | Confirmed means 5 blocks by default, and is configurable |
| S8 | Resume from the last processed block; one row per wallet per poll |
| S9 | Response plan for a stolen server key |

## 10. Decision log

| # | Date | Decision | Reasoning | Alternatives rejected |
|---|---|---|---|---|
| D1 | 2026-12-25 | Votes are recorded on a public blockchain | Anyone can inspect the votes and check for rigging | Database only: voters cannot easily check it if it is compromised |
| D2 | 2026-12-25 | For invite-only polls, the poll creator selects the voters | Stated in the Q1 answer; the bias risk is accepted | None discussed |
| D3 | 2026-12-25 | Every poll shows a visible tag stating its voting conditions | Readers can judge the result knowing who was allowed to vote | None discussed |
| D4 | 2026-12-25 | *Partly replaced by D42.* Open polls are in the first release, with measures that make extra wallets harder to use | Keeps the forum public | Invite-only polls only; open polls with just a warning |
| D5 | 2026-12-25 | Voters verify an email address | Adds friction without asking for legal documents; known to be imperfect because new emails are easy to create | Legal ID: too intrusive. MAC address limit: websites cannot see it |
| D6 | 2026-12-25 | Wallets serve a probation period before voting in open polls | Stops wallets created on the spot from swinging a poll | None discussed |
| D7 | 2026-12-25 | Tags use colour and text: "Public" or "Invite only" | Quick to recognise | None discussed |
| D8 | 2026-12-25 | The creator can add voters only during the first half of the voting period | Prevents last-minute influence | None discussed |
| D9 | 2026-12-25 | The server signs a permit for each verified wallet, and the contract checks it | The rule holds even when someone skips the website | Website-only check: bypassed by calling the contract directly. No email: weaker friction |
| D10 | 2026-12-25 | Probation is 7 days, can be disabled for testing (see D43), and has no exception for new users arriving by link | Keeps this version simple | None discussed |
| D11 | 2026-12-25 | Creators have a public profile with their track record and rank badges | Helps voters judge whether a creator is fair | None discussed |
| D12 | 2026-12-25 | The main use case is the public forum; student elections (about 1,000 voters, one day) are a special use case | Anyone should be able to start a poll | Student elections as the main case |
| D13 | 2026-12-25 | School elections use a school-domain email and a temporary wallet valid for one election | A 7-day wait does not suit a one-day election, and dropping it for everyone would let people vote from many wallets | Voting during probation |
| D14 | 2026-12-25 | The final check is public, and checks can run at intervals | Avoids rechecking everything on every vote | Full recheck on every vote |
| D15 | 2026-12-25 | Emails are hashed, kept on a separate server, and not linked to wallets after registration | A hacker should not be able to connect voters to votes by breaking into one server | None discussed |
| D16 | 2026-12-25 | The live counter updates in batches at an interval that adapts to the voting rate | When few people are voting, instant updates could reveal who voted for what | Updating on every vote |
| D17 | 2026-12-25 | Email hashes are mixed with a secret key | School emails are guessable, so a plain hash is not enough | Plain hash |
| D18 | 2026-12-25 | Each voter chooses whether their vote is public at once or hidden; the creator can preselect hidden only, and the voter can always override it | Gives voters control over their own privacy | One setting for every voter; creator preselecting public |
| D19 | 2026-12-25 | A vote cannot be changed; the website shows a confirmation first | Simple rule, with protection against misclicks | Changing a vote before the close |
| D20 | 2026-12-25 | A tie is declared a draw | No hidden or arbitrary tie-break | Any tie-break rule |
| D21 | 2026-12-25 | Hidden votes become public automatically at the next batch update, and the voter is notified | Voters never have to return, so no vote is lost for that reason | Sealed until the close, with voters returning to open their vote |
| D22 | 2026-12-25 | Hidden votes wait in a server queue, and voters get a signed receipt | Hides when each person voted | Sealed vote on the chain, opened by the server: reveals the time of the vote |
| D23 | 2026-12-25 | *Replaced by D25 and D26.* The result waits for a check with the server | Votes queued on time should still count after a server failure | |
| D24 | 2026-12-25 | Batch size follows voting rate and volume; a last remaining vote is published alone | Every vote cast on time is counted, even with less privacy | None discussed |
| D25 | 2026-12-25 | Hidden voting closes and the last batch is published at 90% of the voting period | Leaves time to notice and fix a missing vote | Final check with the server (D23): the operator could withhold the result or add late votes |
| D26 | 2026-12-25 | The contract enforces the deadline | The rule holds whatever the server does | Enforcing it on the server |
| D27 | 2026-12-25 | Voters never pay or handle coins | This is a voting tool, not a cryptocurrency product | Voters holding test coins |
| D28 | 2026-12-25 | The website creates the temporary wallet in the browser, and the voter saves the key | Nothing to install for a first-time voter | Wallet app such as MetaMask |
| D29 | 2026-12-25 | Use a public test network, with the server paying fees | Independent parties run the network, so the operator cannot rewrite votes | Own permissioned network: needs independent groups to run nodes |
| D30 | 2026-12-25 | The full question and options are stored on the chain | The creator cannot change the question after people vote | Database only; database text with its hash on the chain |
| D31 | 2026-12-25 | The server database holds a copy, and anyone can download the chain data | Users can check polls without relying on the website | None discussed |
| D32 | 2026-12-25 | A small automated agent checks poll text for hateful content | Text on the chain cannot be deleted | None discussed |
| D33 | 2026-12-25 | After downtime, the server recovers missed votes from the public chain | The chain is the source of truth; there is no backup server for now | Backup server: later |
| D34 | 2026-12-25 | Votes show as "pending", then "confirmed" | A new block can still be replaced | Counting at once; showing nothing until confirmed |
| D35 | 2026-12-25 | A counter that is behind shows the last processed number until the server catches up | Fits the batched counter (D16) | Showing the contract number at once |
| D36 | 2026-12-25 | Contracts are not upgradeable; fixes ship as a new contract. Affected results are recalculated after the poll ends | Rules cannot change during a poll | Upgradeable contract |
| D37 | 2026-12-25 | The operator has no special powers in the contract | Each power is one that voters would have to trust | Pausing, cancelling, key replacement |
| D38 | 2026-12-25 | Users can revoke their own key, but not a vote already cast | Limits the damage from a stolen key | None discussed |
| D39 | 2026-12-25 | Revoking a creator's key during an election cancels it without a result | Stops a thief running an election; confirmed in Q10 with the abuse risk known | Poll continues without the creator |
| D40 | 2026-12-25 | Four-day project; AI writes code and the student makes the design decisions | Time available | None discussed |
| D41 | 2026-12-25 | Open-poll voters use a browser wallet and can save its key | The wallet must outlast one browser session | Connecting a wallet app |
| D42 | 2026-12-26 | Invite-only polls move out of the first release | Four days is not enough for both poll types | Keeping both (D4) |
| D43 | 2026-12-26 | Probation can be switched off only in test deployments, never in production | A live switch would let the operator let fake wallets in | A switch in the production contract |
| D44 | 2026-12-26 | The contract identifies a voter by the wallet that sends the transaction. The server pays by sending that wallet a small amount of test coins | Keeps sender checks while voters still never pay (D27, D29) | Contract checks a signature and the server sends the vote |
| D45 | 2026-12-26 | A cancelled poll stays visible, with the reason, time and vote counts at that moment | Exposes a creator who cancels to avoid losing | Showing no result at all |
| D46 | 2026-12-26 | Each release is 4 days of work; four releases are planned | Every release is small enough to finish and show | One 4-day project split into daily releases |

## 11. Glossary

| Term | Meaning here |
|---|---|
| Operator | Whoever runs the website and server, and deploys the contract |
| Poll creator | The user who starts a poll |
| Open poll | A poll any eligible wallet can vote in; its tag reads "Public" |
| Permit | A message signed by the server saying a wallet has passed email verification |
| Registration | Recording a wallet in the contract with its permit; starts probation |
| Probation | The waiting time between registration and a wallet's first vote |
| Funding | The server sending a wallet enough test coins to pay its transaction fees |
| Pending / confirmed | A vote in a recent block that could still be replaced / one old enough to rely on |
| Sybil attack | One person posing as many voters by using many wallets |
| Hidden vote (later) | A vote kept off the chain until the next batch update |
| Receipt (later) | The server's signed statement that it accepted a hidden vote |
