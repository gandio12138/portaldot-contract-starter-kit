# Demo Video Script

Target length: 3-5 minutes.

The submitted video is intentionally silent. It does not include voice-over or
background audio; it only shows the repository, key files, command execution,
deployment output, state read, release dry-run, and the final evidence summary.

## 0:00-0:30 - Project Overview

Show the GitHub repository and README.

On-screen evidence:

- This is a Portaldot contract starter kit for the Portaldot Online Mini Hackathon S1.
- It includes an open-source ink! milestone escrow contract and Python helper scripts.
- The MVP demonstrates a practical workflow: lock native POT for a milestone, then release or refund it.

## 0:30-1:30 - Contract Walkthrough

Show:

- `contracts/milestone_escrow/src/lib.rs`
- `contracts/milestone_escrow/Cargo.toml`

On-screen evidence:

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
make bundle
```

On-screen evidence:

- Unit tests validate creation, zero-deposit rejection, and payer-only controls.
- `make build` produces the contract Wasm and proves the ink! contract can be built for deployment.
- `make bundle` produces the `.wasm`, `.json`, and `.contract` artifacts needed for SDK or UI deployment.

## 2:30-4:30 - Local Node Deployment

Start the local contracts node in a separate terminal:

```bash
make local-node
```

Open Polkadot.js Apps:

```text
https://polkadot.js.org/apps/?rpc=ws%3A%2F%2F127.0.0.1%3A9944#/accounts
```

Optional top-up flow:

- Find Alice in Accounts.
- Click Send.
- Paste the target wallet address.
- Enter any amount and sign. The local Alice account needs no password.

Run from repo root:

```bash
make demo-local
```

On-screen evidence:

- The demo script standardizes the recording output and captures the contract
  address, extrinsic hash, and block hash automatically.
- The local node is `substrate-contracts-node 0.42.0` and supports ink! 5.
- The local chain reports `Contracts.PalletVersion = 16`.
- The demo uses a local node because the hackathon has not confirmed an
  official contract deployment endpoint, and the community Railway node
  suggested in Discord exposes an older Contracts interface that was not usable
  for this ink! 5 artifact.
- Alice is the local payer and is pre-funded.
- The deploy step prints the deployment extrinsic, block hash, and contract address.
- Local calls use native chain balance for gas and the constructor locks `1 POT` in escrow.
- The final summary is saved to `.demo/latest-evidence.txt`.

If you want the script to start and stop the local node automatically, use:

```bash
make demo-local-with-node
```

Force color if the recorder does not detect a TTY:

```bash
make demo-local-with-node DEMO_COLOR=always
```

Manual fallback after deployment:

```bash
make local-read LOCAL_CONTRACT=<contract-address>
make local-release-dry-run LOCAL_CONTRACT=<contract-address>
```

## 4:30-5:00 - Submission Close

Show:

- `docs/SUBMISSION.md`
- `docs/PORTALDOT_DEPLOYMENT_NOTES.md`
- `.env.example`

On-screen evidence:

- The repository includes setup instructions, contract source, SDK scripts, and demo flow.
- The submitted demo uses a local contracts node because it is deployable, runnable, and reproducible.
- Remote Portaldot deployment evidence is still documented separately because no official hackathon deployment endpoint has been confirmed and the provided/community node path was not usable for this ink! 5 deployment.
- The core contract is open source and ready for reviewers to inspect.

## Recording Steps

Use this order for the first submitted demo video if official deployment
confirmation is still pending:

```bash
git status --short
source .venv/bin/activate
make demo-local-with-node
```

Silent-video checklist:

- The contract is open source and locally tested.
- The build produces the Wasm, metadata JSON, and `.contract` bundle.
- The script shows `ws://127.0.0.1:9944`, POT parameters,
  `Contracts.PalletVersion`, and the deploy argument shape reported by node metadata.
- Preflight confirms Alice has enough balance and the artifacts exist.
- The deploy step proves the contract deploys and prints local on-chain evidence.

Capture the final summary, or open the saved evidence:

```bash
cat .demo/latest-evidence.txt
```

The expected state is payer Alice, payee Bob, amount `100000000000000`, status
`Active`.
