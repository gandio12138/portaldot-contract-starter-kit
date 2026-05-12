# Demo Video Script

Target length: 3-5 minutes.

## 0:00-0:30 - Project Overview

Show the GitHub repository and README.

Talking points:

- This is a Portaldot contract starter kit for the Portaldot Online Mini Hackathon S1.
- It includes an open-source ink! milestone escrow contract and Python helper scripts.
- The MVP demonstrates a practical workflow: lock native POT for a milestone, then release or refund it.

## 0:30-1:30 - Contract Walkthrough

Show:

- `contracts/milestone_escrow/lib.rs`
- `contracts/milestone_escrow/Cargo.toml`

Talking points:

- The contract is payable at deployment.
- It stores payer, payee, locked amount, and status.
- Only the payer can release or refund while the escrow is active.
- Events are emitted for creation, release, and refund.

## 1:30-2:30 - Local Validation

Run:

```bash
make test
```

Optional if `cargo-contract` is installed:

```bash
make build
```

Talking points:

- Unit tests validate creation, zero-deposit rejection, and payer-only controls.
- `make build` produces the contract Wasm and proves the ink! contract can be built for deployment.
- Full metadata bundling is available through `make bundle` when supported by the local cargo-contract toolchain.

## 2:30-3:45 - Portaldot SDK Script

Run from repo root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
make chain-info
```

Optional with a safe dev seed:

```bash
PORTALDOT_SEED_URI="//Alice" python scripts/portaldot.py balance
```

Talking points:

- The script uses Portaldot defaults: `wss://mainnet.portaldot.io`, SS58 format 42, and POT decimals.
- Write commands require an explicit seed URI.
- Deploy/release/refund are separated from read-only checks.

## 3:45-5:00 - Submission Close

Show:

- `docs/SUBMISSION.md`
- `.env.example`

Talking points:

- The repository includes setup instructions, contract source, SDK scripts, and demo flow.
- Real deployment requires POT for gas and a funded Portaldot account.
- The core contract is open source and ready for reviewers to inspect.
