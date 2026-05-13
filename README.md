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
docs/PORTALDOT_DEPLOYMENT_NOTES.md
                               endpoint/runtime compatibility notes
.env.example                  non-secret environment reference
```

## Prerequisites

- Rust and Cargo
- `cargo-contract` for ink! builds
- Python 3.10+
- A local contracts node for development and the demo video
- POT for gas when deploying or sending write transactions. On the local dev
  node, Alice is pre-funded.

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

`make build` uses a manifest-explicit `cargo contract build` command with
`-Z original-manifest --generate code-only` and produces the contract Wasm.

Expected artifact:

```text
contracts/milestone_escrow/target/ink/milestone_escrow.wasm
```

Build full artifacts for UI or SDK deployment:

```bash
make bundle
```

This produces:

```text
contracts/milestone_escrow/target/ink/milestone_escrow.wasm
contracts/milestone_escrow/target/ink/milestone_escrow.json
contracts/milestone_escrow/target/ink/milestone_escrow.contract
```

## Local Node Demo

For the demo, run a local contracts node that supports ink! 5 contracts. The
tested node is `substrate-contracts-node 0.42.0`.

The local node is used intentionally for the submitted demo. At the time this
project was prepared, the hackathon did not have a confirmed official testnet
or public deployment endpoint with a working ink! 5 Contracts runtime. The
community Railway `--dev` endpoint mentioned in Discord was useful for
connectivity and balance checks, but its metadata exposed the older Contracts
interface and was not usable for deploying this ink! 5 artifact. A local
contracts node is therefore the most honest reproducible path: reviewers can
start the same runtime, deploy the contract, and verify the escrow state.

Download the macOS binary:

```bash
mkdir -p /tmp/portaldot-local-node
cd /tmp/portaldot-local-node
curl -L -o substrate-contracts-node-mac-universal.tar.gz \
  https://github.com/paritytech/substrate-contracts-node/releases/download/v0.42.0/substrate-contracts-node-mac-universal.tar.gz
tar -xzf substrate-contracts-node-mac-universal.tar.gz
chmod +x substrate-contracts-node-mac/substrate-contracts-node
```

Return to the repo root, then start the local node in a separate terminal:

```bash
make local-node
```

Open the local node in Polkadot.js Apps:

```text
https://polkadot.js.org/apps/?rpc=ws%3A%2F%2F127.0.0.1%3A9944#/accounts
```

To top up a wallet for recording:

1. Open Accounts.
2. Find Alice.
3. Click Send.
4. Paste the target wallet address.
5. Enter any amount.
6. Sign. The local Alice dev account needs no password.

Build the contract bundle, inspect the local chain, and deploy:

```bash
make demo-local
```

If you want one terminal command that starts the local node in the background,
runs the full demo flow, then stops the node after completion, use:

```bash
make demo-local-with-node
```

The script uses color automatically when stdout is a terminal. If your recorder
or terminal strips colors, force them with:

```bash
make demo-local-with-node DEMO_COLOR=always
```

The demo script runs tests, builds artifacts, prints chain info, checks Alice's
balance, runs preflight, deploys the escrow contract, reads contract state, and
dry-runs release. It prints a final evidence summary with the contract address,
extrinsic hash, and block hash, and also saves the latest evidence under
`.demo/latest-evidence.txt`.

The submitted demo video can be silent. The script output is structured so the
recording can show the full run without voice-over or background audio.

Manual equivalent:

```bash
make bundle
make local-chain-info
make local-balance
make local-preflight
make local-deploy
```

`make local-deploy` defaults to Alice as payer, Bob as payee, and `1 POT`
(`100000000000000` base units) as the escrow deposit. It prints the
`extrinsic_hash`, `block_hash`, and deployed `contract` address.

Read the escrow state:

```bash
make local-read LOCAL_CONTRACT=<contract-address>
```

Dry-run a release call:

```bash
make local-release-dry-run LOCAL_CONTRACT=<contract-address>
```

If your shell has a local proxy configured, the Makefile clears proxy variables
for local `127.0.0.1:9944` calls. The Python script also disables proxy use
automatically for localhost URLs.

## Portaldot Commands

Show chain info:

```bash
make chain-info
```

This prints the Portaldot endpoint, native token, decimals, current existential
deposit, Contracts pallet version, and the `instantiate_with_code` argument
shape exposed by the connected node. Portaldot mainnet uses POT with 14
decimals, so chain fees for deployment and state-changing calls are paid in POT
by the signing account.

Check an address balance:

```bash
.venv/bin/python scripts/portaldot.py balance --address 5...
```

Check the signer balance:

```bash
PORTALDOT_SEED_URI="//Alice" .venv/bin/python scripts/portaldot.py balance
```

Run a deployment preflight for the signer:

```bash
PORTALDOT_SEED_URI="<your seed URI>" \
.venv/bin/python scripts/portaldot.py preflight \
  --deposit 100000000000000
```

The signer must hold enough POT for the existential deposit, the planned escrow
deposit, contract storage deposit, and gas fees. For this submission path, the
demo evidence comes from the reproducible local contracts node. Remote Portaldot
deployment evidence can be added if the hackathon team explicitly requires a
specific public endpoint.

Deploy the contract:

```bash
PORTALDOT_SEED_URI="<your seed URI>" \
.venv/bin/python scripts/portaldot.py deploy \
  --payee 5... \
  --deposit 100000000000000
```

Deployment requires both Wasm and metadata artifacts from `make bundle`.

## Deployment Compatibility Note

The current repo builds an ink! 5 contract with cargo-contract 5.x. It has been
tested successfully on local `substrate-contracts-node 0.42.0`, whose
`Contracts.PalletVersion` is `16`.

Portaldot public endpoint documentation and reachable runtime metadata still
need official confirmation before treating a remote deployment as final
hackathon evidence:

- Official Chain Info lists `wss://mainnet.portaldot.io`, SS58 `42`, token
  `POT`, and decimals `14`.
- No official hackathon testnet/faucet/deployment endpoint has been confirmed
  for contract deployment evidence.
- Official Python SDK docs show the older deploy shape with `endowment` and a
  single integer `gas_limit`.
- Official Module Interface docs show newer Contracts parameters with `value`,
  `WeightV2`, and `storage_deposit_limit`.
- Discord hackathon support has suggested a community Railway `--dev` endpoint,
  but that node reports the older deploy interface and was not usable for
  deploying the current ink! 5 artifact, so it is not used as this repo's final
  demo path.

See `docs/PORTALDOT_DEPLOYMENT_NOTES.md` for the compatibility notes and the
official question draft.

Read escrow state:

```bash
PORTALDOT_SEED_URI="<your seed URI>" \
.venv/bin/python scripts/portaldot.py read --contract 5...
```

Dry-run a release call:

```bash
PORTALDOT_SEED_URI="<your seed URI>" \
.venv/bin/python scripts/portaldot.py release --contract 5... --dry-run
```

Submit a release call:

```bash
PORTALDOT_SEED_URI="<your seed URI>" \
.venv/bin/python scripts/portaldot.py release --contract 5...
```

## Safety Notes

- Do not commit `.env` or seed phrases.
- Use local development keys only on local nodes.
- On mainnet or testnet, use a wallet with enough POT for ED, gas, storage
  deposit, and the escrow deposit.
- The script defaults to read-only commands unless you explicitly run `deploy`, `release`, or `refund`.

## Hackathon Fit

- Built on Portaldot-compatible contracts pallet and SDK workflow
- Uses POT as the native gas/deposit asset
- Provides a runnable MVP contract
- Keeps the core contract open source
- Includes GitHub-ready README and demo script
