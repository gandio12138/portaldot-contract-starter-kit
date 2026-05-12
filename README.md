# Portaldot Contract Starter Kit

> A runnable Portaldot starter kit for the Portaldot Online Mini Hackathon S1: an open-source ink! milestone escrow contract plus Python SDK scripts for chain info, balance checks, deployment, and contract calls.

## Why This Exists

Portaldot Online Mini Hackathon S1 emphasizes low-barrier participation, runnable MVPs, clear demos, and open-source core contracts. This repo gives builders a small but complete starting point for Portaldot-native development: an ink! smart contract, Portaldot connection defaults, and scripts that demonstrate how to use POT as gas through Substrate-compatible tooling.

## What It Builds

`MilestoneEscrow` is a simple native POT escrow contract:

1. A payer deploys the contract with a payee address and a POT deposit.
2. The deposit is locked in the contract while the milestone is active.
3. The payer can release the deposit to the payee.
4. The payer can refund the deposit back to themselves before release.
5. The contract emits events for creation, release, and refund.

This is intentionally small enough for a hackathon demo, but it maps to a real workflow: milestone payments for contributors, grants, or freelance work.

## Project Structure

```text
contracts/milestone_escrow/   ink! smart contract
scripts/portaldot.py          Python helper CLI using substrate-interface
docs/DEMO_SCRIPT.md           3-5 minute demo outline
docs/SUBMISSION.md            DoraHacks BUIDL copy
.env.example                  non-secret environment reference
```

## Prerequisites

- Rust and Cargo
- `cargo-contract` for ink! builds
- Python 3.10+
- Portaldot node access, defaulting to `wss://mainnet.portaldot.io`
- POT for gas when deploying or sending write transactions

Install `cargo-contract` if needed. This starter kit uses ink! 5, so use
`cargo-contract` 5.x rather than the older 4.x line:

```bash
cargo install cargo-contract --version 5.0.1 --locked
```

If your machine already has an older `cargo-contract 4.x`, replace it:

```bash
cargo uninstall cargo-contract
cargo install cargo-contract --version 5.0.1 --locked
cargo contract --version
```

Install Python dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Build And Test

Run local Rust tests:

```bash
make test
```

Build ink! artifacts for deployment:

```bash
make build
```

`make build` uses `cargo contract build -Z original-manifest --generate code-only`
so it works reliably with the ink! 5 template and produces the contract Wasm.

Expected artifact:

```text
contracts/milestone_escrow/target/ink/milestone_escrow.wasm
```

If your local `cargo-contract` toolchain supports full metadata bundling, run:

```bash
make bundle
```

This should produce:

```text
contracts/milestone_escrow/target/ink/milestone_escrow.json
contracts/milestone_escrow/target/ink/milestone_escrow.contract
```

## Portaldot Commands

Show chain info:

```bash
make chain-info
```

Check an address balance:

```bash
python scripts/portaldot.py balance --address 5...
```

Check the signer balance:

```bash
PORTALDOT_SEED_URI="//Alice" python scripts/portaldot.py balance
```

Deploy the contract:

```bash
PORTALDOT_SEED_URI="<your seed URI>" \
python scripts/portaldot.py deploy \
  --payee 5... \
  --deposit 100000000000000
```

Deployment requires both Wasm and metadata artifacts. If `make bundle` is not
available on your machine, use the contract source and `make build` output for
the demo, then generate the full bundle in a compatible cargo-contract
environment before mainnet deployment.

Read escrow state:

```bash
PORTALDOT_SEED_URI="<your seed URI>" \
python scripts/portaldot.py read --contract 5...
```

Dry-run a release call:

```bash
PORTALDOT_SEED_URI="<your seed URI>" \
python scripts/portaldot.py release --contract 5... --dry-run
```

Submit a release call:

```bash
PORTALDOT_SEED_URI="<your seed URI>" \
python scripts/portaldot.py release --contract 5...
```

## Safety Notes

- Do not commit `.env` or seed phrases.
- Use local development keys only on local nodes.
- On mainnet, use a wallet with a small POT balance for demos.
- The script defaults to read-only commands unless you explicitly run `deploy`, `release`, or `refund`.

## Hackathon Fit

- Built on Portaldot-compatible contracts pallet and SDK workflow
- Uses POT as the native gas/deposit asset
- Provides a runnable MVP contract
- Keeps the core contract open source
- Includes GitHub-ready README and demo script
