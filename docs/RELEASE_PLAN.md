# Release Plan

Four releases, each 4 days of work, 16 working days in total. Each release works on its own and
builds on the last. Requirements and D-numbers are in [PRD.md](PRD.md).

## Releases

Rows have IDs so they can become tasks. "–" means no change in that release.
✅ means done and tested; 🟡 means partly done, with what is left under [R1 progress](#r1-progress).

| ID | Component | R1 (days 1–4): Public voting | R2 (days 5–8): Safe and invite-only | R3 (days 9–12): School elections | R4 (days 13–16): Hidden votes |
|---|---|---|---|---|---|
| | **SMART CONTRACT** | | | | |
| C1 | **Poll creation** | ✅ Question, options and deadline stored on the chain; text cannot be edited (D30) | Rejects a poll without a signed text approval (D32) | School election type, with its email domain recorded (D13) | Creator can preselect hidden, never public (D18) |
| C2 | **Voting** | ✅ One vote per wallet per poll, no changes; voter is the sending wallet (D19, D44) | Invite-only polls accept invited wallets only (D2) | School elections accept only wallets with a permit for that election | No change: a published hidden vote is an ordinary vote sent late |
| C3 | **Registration and permits** | ✅ Wallet registers with a server-signed permit; each permit works once (D9) | – | Permit names one election and stops working when it closes | – |
| C4 | **Probation** | ✅ 7 days from registration, set at deployment (D10, D43) | Applies to open polls only (D6) | Skipped for school elections (D13) | – |
| C5 | **Invite list** | – | Creator adds voters, only in the first half of voting (D8); additions after the start are counted | – | – |
| C6 | **Deadline** | ✅ Votes rejected after the deadline (D26) | – | – | 90% point readable from the contract, for the hidden vote cutoff (D25) |
| C7 | **Tally and result** | ✅ Running total; winner, draw or no votes (D20) | Number invited and number voted | – | – |
| C8 | **Key revocation** | ✅ User revokes own key; a creator's revocation cancels their running polls (D38, D39) | Also ends invite list changes | Works for one-election wallets | Waiting hidden votes from a revoked wallet are rejected |
| C9 | **Events** | 🟡 Registered, poll created, voted, cancelled | Voter invited, text approval recorded | School election created | – |
| | **CONTRACT TESTS** | | | | |
| T1 | **Normal use** | ✅ Create, register, vote, read result | Approved poll; invited voter | Full school election | Batch published before the deadline |
| T2 | **Rule-breaking** | ✅ Vote twice, late, unregistered, during probation, in a cancelled poll | Unapproved poll, uninvited voter, addition after halfway | Permit for another election, or after the close | Same vote sent by both server and voter |
| T3 | **Edge cases** | ✅ Tie, three-way tie, no votes, vote at the exact deadline | Addition at the exact halfway point | Same school email requesting twice | Batch of one; empty batch |
| T4 | **Time travel** | ✅ Real 7-day rule tested by moving the local clock | Halfway lock | Permit expiry | 90% cutoff |
| | **WALLET AND KEYS** | | | | |
| W1 | **Creating a wallet** | Made in the browser, nothing to install (D28) | – | Separate temporary wallet per election | – |
| W2 | **Saving and restoring** | Download the key file and load it again (D41) | – | Optional, since it lasts one election | Reminder to keep it until the vote is published |
| W3 | **Signing** | Sends its own transactions | Creator signs invite list changes | – | Signs a vote for the server to publish later (D22) |
| | **WEBSITE** | | | | |
| U1 | **Poll list and page** | Browse polls, read question and options, time left | Filter by poll type | School elections listed | Shows how many votes are still hidden |
| U2 | **Create poll** | Form with preview and "cannot be edited" warning | Choose open or invite-only; show moderation result | Choose school election and domain | Preselect hidden |
| U3 | **Voting** | Confirmation step; "votes are public" warning (D19) | "You are not invited" message | School voter flow from link to vote | Public or hidden choice, small-batch warning |
| U4 | **Results** | Total per option, pending and confirmed votes, link to explorer (D34) | Invited, voted and added-late counts | – | Batched counter and next-update indicator (D16) |
| U5 | **Tags** | "Public", colour and text (D7) | "Invite only" | School tag naming the domain | – |
| U6 | **Sign-up** | Enter email, verify, register, probation countdown | – | School email sign-up | – |
| U7 | **Poll status notices** | Cancelled poll with reason, time and counts (D45) | Hidden-by-operator notice with reason and chain link | – | – |
| U8 | **Creator and voter pages** | My votes | Invite list management | Creator profile with polls hosted and votes received (D11) | Receipts and "your vote is published" notice (D21) |
| | **SERVER** | | | | |
| S1 | **Email verification** | 🟡 Send link or code, one permit per email (D5) | – | Check school domain; one permit per email per election | – |
| S2 | **Permit signing** | ✅ Signs verified wallets; key kept out of the repository | Separate key for text approval | Signs election-specific permits | Signs receipts |
| S3 | **Wallet funding** | Sends test coins once per verified wallet (D44) | – | Funds temporary wallets | – |
| S4 | **Abuse protection** | Rate limits by IP address and email address | Limit on poll submissions | Limits that allow a shared school network | Limit on queued votes |
| S5 | **Moderation** | – | Agent checks text before approval; rejected creators can appeal | Same checks for school elections | – |
| S6 | **Hidden vote queue** | – | – | – | Check, store, publish in batches; last batch at 90% (D24, D25) |
| | **DATA** | | | | |
| DB1 | **Email store** | 🟡 Keyed hashes in a separate database, no wallet stored (D15, D17) | Moves to a separate server | School emails stored per election | – |
| DB2 | **Copy of the chain** | Listens for events; one row per wallet per poll (D31) | Adds invites and approvals | Adds creator track record | Adds batch history |
| DB3 | **Recovery** | Resumes from the last processed block; handles replaced blocks (D33) | – | – | Queue survives a restart |
| | **OPERATIONS AND SECURITY** | | | | |
| O1 | **Deployment** | 🟡 Scripted, local then public test network; short probation for the demo | New contract version; old polls finish on the old one (D36) | New contract version | New contract version if the contract changes |
| O2 | **Monitoring** | Low test-coin balance warning | Moderation agent failures | Sign-up failures on election day | Queue length and late batches |
| O3 | **Key safety** | 🟡 Secrets in environment settings; stolen-key steps written down | Steps cover the approval key | – | Steps cover the receipt key |
| O4 | **Security review** | Check every rule against the PRD trust model | Bypassing moderation; prompt injection against the agent | Reusing or sharing permits | Dropped, delayed or leaked hidden votes |
| | **DOCUMENTATION AND DEMO** | | | | |
| M1 | **README** | Setup, architecture, trust model, known limits | Moderation rules and appeals | Guide for running a school election | What hidden votes do and do not protect |
| M2 | **Demo** | Double, late and permit-free votes sent straight to the contract | Uninvited vote and unapproved poll rejected | Sign-up to vote on the same day | Server restart without losing a vote |
| | **DONE WHEN** | A new user votes without owning coins, and every rule-breaking test is rejected | An unapproved poll and an uninvited vote are both rejected | A school voter can vote on the day they sign up, in that election only | Votes accepted before a server restart are still published |

Running polls always finish on the contract version they started on. (D36)

## Design decisions still needed

| Before | Decision |
|---|---|
| R1 ✅ | Maximum number of options and text length; shortest and longest poll. Decided: 2–10 options; question up to 256 bytes, option up to 80; 1 hour to 90 days |
| R1 | Contract tools, website framework, database and test network |
| R2 | Whether invited voters also need a verified email, or only the invitation |
| R2 | Who reviews appeals, and whether a poll may go ahead while the agent is down |
| R3 | Who may start a school election for a given domain |
| R4 | Shortest and longest wait between batches |

## R1 day by day

| Day | Work | Done when |
|---|---|---|
| 1 ✅ | Contract rules and tests, on a local blockchain | Rule-breaking tests are rejected |
| 2 | Website, browser wallet, deployment to a public test network | A vote from the website shows on a public explorer |
| 3 | Email permits, probation, wallet funding, database copy; redeploy | A new user votes without owning coins |
| 4 | Fixes, README, demo rehearsal; no new features | The demo runs start to finish without help |

R2 to R4 follow the same rhythm: contract and tests, website, server, then a day for fixes and
documentation. Plan their days when each release starts.

## R1 progress

As of 2026-12-29. Unmarked R1 rows are not done; the website has only plain skeleton pages.

| ID | Done | Left |
|---|---|---|
| C9 | Registered, poll created, voted, key revoked | No separate cancelled event: a cancellation has to be worked out from the creator's key revocation |
| S1 | One wallet per email | Send a link or code to check the email |
| DB1 | Emails saved as keyed hashes; link to the wallet deleted once registration is confirmed | Move from local files to a separate database |
| O1 | Scripted deployment on a local chain, with adjustable probation | Public test network |
| O3 | Secrets in `.env`, kept out of the repository | Write down the stolen-key steps |

## If a release overruns

Keep the 4 days and cut scope. Never cut the contract tests or the permit check.

| Release | Cut first |
|---|---|
| R1 | Database copy: read results from the contract instead |
| R2 | Moving hashed emails to a separate server |
| R3 | Creator profile |
| R4 | Adaptive update interval: use a fixed one |

## Not scheduled

| Feature | Reason |
|---|---|
| Comments, search | Do not affect whether a poll can be trusted |
| Badges and violations | Badges can be farmed with fake polls, and nobody has been chosen to judge violations |
| Passkeys, zero-knowledge proofs | Need research first |
