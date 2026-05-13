# Portaldot Deployment Notes

This note records the deployment path used for the Portaldot Online Mini
Hackathon S1 demo and the remaining remote-runtime questions.

## Current Submission Path

The project uses a reproducible local contracts node for development,
deployment, and demo recording:

- Endpoint: `ws://127.0.0.1:9944`
- Node: `substrate-contracts-node 0.42.0`
- Contracts pallet version observed locally: `16`
- Contract stack: ink! `5.1.1` plus cargo-contract `5.x`
- Local payer: `//Alice`
- Default local payee in the Makefile: `//Bob`
- Default escrow deposit: `100000000000000` base units, equal to `1 POT`
- Evidence source: `make demo-local-with-node`, saved to
  `.demo/latest-evidence.txt`

This is the current final demo path because it is deployable, runnable, and
easy for reviewers to reproduce. It also matches the hackathon need for a
working MVP demonstration without blocking on the public Portaldot runtime
documentation mismatch.

The local node runs with `--tmp`, so contract address, extrinsic hash, and
block hash are per-run evidence. For the final video/submission, use the values
printed in the recording and saved in `.demo/latest-evidence.txt`.

The local node is not a shortcut around deployment work. It is used because no
official hackathon testnet/faucet/deployment endpoint has been confirmed for
contract evidence, and the available public/community node path did not support
this current ink! 5 deployment. The Railway `--dev` endpoint suggested in
Discord connected successfully and had prefunded Alice funds, but it exposed an
older Contracts pallet interface and did not accept the current cargo-contract
5 / ink! 5 artifact. For a judging demo, a reproducible local runtime is more
defensible than presenting a public endpoint that cannot deploy the contract.

## Local Commands

After installing the local contracts node binary described in `README.md`,
the recommended recording command is:

```bash
make demo-local-with-node
```

It starts the local node in the background if needed, runs validation,
deployment, state read, and release dry-run, then prints a final evidence
summary. The latest summary is saved to `.demo/latest-evidence.txt`.

Manual equivalent:

```bash
make local-node
make test
make build
make bundle
source .venv/bin/activate
make local-chain-info
make local-balance
make local-preflight
make local-deploy
```

Capture the `extrinsic_hash`, `block_hash`, and `contract` address printed by
`make local-deploy`, then verify state:

```bash
make local-read LOCAL_CONTRACT=<contract-address>
make local-release-dry-run LOCAL_CONTRACT=<contract-address>
```

If the shell has a local proxy configured, the Makefile and Python script clear
proxy variables for localhost calls so `ws://127.0.0.1:9944` connects directly.

## Public Runtime Mismatch

The public Portaldot documentation and currently reachable metadata still need
official confirmation before treating a remote deployment as required evidence:

- Official Chain Info lists `wss://mainnet.portaldot.io`, SS58 `42`, token
  `POT`, and decimals `14`.
- No official Season 1 contract deployment endpoint, public testnet, faucet, or
  funding path has been confirmed for BUIDL deployment evidence.
- The official Python SDK ink! example uses the older deploy shape:
  `endowment` plus a single integer `gas_limit`.
- The official Module Interface page documents newer Contracts extrinsics with
  `value`, `WeightV2`, and `storage_deposit_limit`.
- Previous metadata checks against reachable Portaldot endpoints showed
  `Contracts.PalletVersion = 0` and an older `instantiate_with_code` shape.
- ink! docs say ink! 5 compatibility can be checked with
  `contracts::palletVersion()` and should report `>= 9` for ink! 5
  compatibility when not using newer opt-in APIs.

That mismatch is separate from account funding. It means the accepted public
endpoint and runtime-compatible toolchain should be confirmed by the Portaldot
team before promising mainnet or testnet deployment evidence.

## Discord Implementation Signals

LevelMax, acting as a hackathon support/admin contact in Discord, gave useful
implementation hints:

- For the Portaldot UI error `Invalid JSON ABI structure supplied, expected a
  recent metadata version`, the suggested workaround was cargo-contract `4.0.0`
  and, if needed, ink! `4.3`.
- For Python SDK deploy failures, the suggested debugging path was to dry-run
  first, use the returned gas estimate, and inspect `system.ExtrinsicFailed`
  events for the exact module error.
- A later Discord message recommended a community public `--dev` node on
  Railway: `wss://drip-backend-production-8d86.up.railway.app/node`.
- The Railway node was described as SS58 `42`, token `POT`, decimals `14`,
  prefunded with `//Alice`, and useful when local node setup blocks progress.
- The same message described it as supporting ink! `4.x` plus cargo-contract
  `4.x`.

Those notes are useful background, but this repo does not use the Railway node
as the final demo path because it was not usable for deploying the current
ink! 5 artifact.

## Official Question Draft

Subject: Season 1 deployment evidence: endpoint/runtime and ink! version
confirmation

Hi Portaldot team, I am preparing the DoraHacks submission for a small open
source ink! contract starter kit. The project has a working local demo on
`ws://127.0.0.1:9944` using `substrate-contracts-node 0.42.0`,
`Contracts.PalletVersion = 16`, ink! `5.1.1`, and cargo-contract `5.x`.

Current public-runtime findings:

- Official Chain Info lists mainnet as `wss://mainnet.portaldot.io`, SS58 `42`,
  token `POT`, decimals `14`.
- No official Season 1 testnet/faucet/deployment endpoint has been confirmed
  for contract evidence.
- The Python SDK docs show contract deployment with `endowment` and a single
  integer `gas_limit`.
- The Module Interface docs show newer Contracts extrinsics with `value`,
  `WeightV2`, and `storage_deposit_limit`.
- My metadata checks on reachable Portaldot endpoints showed
  `Contracts.PalletVersion = 0` and an older `instantiate_with_code` shape.
- ink! docs say ink! 5 compatibility can be checked with
  `contracts::palletVersion()` and should be `>= 9`.
- Discord guidance mentioned the community Railway dev node
  `wss://drip-backend-production-8d86.up.railway.app/node`, but I do not want to
  use that as final public deployment evidence unless the team confirms it is
  acceptable.

Could you please confirm:

1. Is a reproducible local dev-node deployment demo sufficient for Season 1
   BUIDL evidence?
2. If public-chain evidence is required, which endpoint should builders use:
   official mainnet, official testnet, or the community Railway dev node?
3. Which ink! and cargo-contract versions should builders target for the
   accepted endpoint?
4. If a testnet endpoint is accepted, what is the official WebSocket URL and how
   should builders obtain test POT?
5. Are the Python SDK docs or the Module Interface docs the source of truth for
   the current `Contracts.instantiate_with_code` parameters?

Once confirmed, I will add the required remote evidence or keep the local demo
as the submitted deployment proof.
