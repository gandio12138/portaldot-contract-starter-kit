#!/usr/bin/env python3
"""Portaldot helper CLI for the MilestoneEscrow starter kit.

Defaults are aligned with the Portaldot developer docs:
- WebSocket: wss://mainnet.portaldot.io
- SS58 format: 42
- Native token: POT, 14 decimals

Write commands require PORTALDOT_SEED_URI or --seed-uri.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Any

from substrateinterface import Keypair, SubstrateInterface
from substrateinterface.contracts import ContractCode, ContractInstance
from substrateinterface.exceptions import SubstrateRequestException


DEFAULT_WS = "wss://mainnet.portaldot.io"
DEFAULT_SS58 = 42
TYPE_REGISTRY_PRESET = "substrate-node-template"
DEFAULT_WS_TIMEOUT_SECONDS = 15
POT_DECIMALS = 14
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_METADATA = PROJECT_ROOT / "contracts" / "milestone_escrow" / "target" / "ink" / "milestone_escrow.json"
DEFAULT_WASM = PROJECT_ROOT / "contracts" / "milestone_escrow" / "target" / "ink" / "milestone_escrow.wasm"


def connect(url: str) -> SubstrateInterface:
    timeout = int(os.environ.get("PORTALDOT_WS_TIMEOUT", DEFAULT_WS_TIMEOUT_SECONDS))
    return SubstrateInterface(
        url=url,
        ss58_format=DEFAULT_SS58,
        type_registry_preset=TYPE_REGISTRY_PRESET,
        ws_options={"timeout": timeout},
    )


def make_keypair(seed_uri: str | None) -> Keypair:
    seed = seed_uri or os.environ.get("PORTALDOT_SEED_URI")
    if not seed:
        raise SystemExit("Missing seed. Set PORTALDOT_SEED_URI or pass --seed-uri.")
    return Keypair.create_from_uri(seed, ss58_format=DEFAULT_SS58)


def format_pot(planck: int) -> str:
    value = planck / 10**POT_DECIMALS
    return f"{value:.8f} POT"


def chain_info(args: argparse.Namespace) -> None:
    substrate = connect(args.url)
    print("chain:", substrate.chain)
    print("node:", substrate.name, substrate.version)
    print("ss58_format:", DEFAULT_SS58)
    print("type_registry_preset:", TYPE_REGISTRY_PRESET)
    print("token:", "POT")
    print("decimals:", POT_DECIMALS)


def balance(args: argparse.Namespace) -> None:
    substrate = connect(args.url)
    address = args.address
    if not address:
        address = make_keypair(args.seed_uri).ss58_address

    result = substrate.query("System", "Account", [address])
    free = int(result.value["data"]["free"])
    reserved = int(result.value["data"]["reserved"])
    print("address:", address)
    print("free:", format_pot(free), f"({free})")
    print("reserved:", format_pot(reserved), f"({reserved})")


def deploy(args: argparse.Namespace) -> None:
    substrate = connect(args.url)
    keypair = make_keypair(args.seed_uri)
    metadata = Path(args.metadata)
    wasm = Path(args.wasm)
    if not metadata.exists() or not wasm.exists():
        raise SystemExit(
            "Missing contract artifacts. Run `cargo contract build` in "
            "contracts/milestone_escrow first."
        )

    code = ContractCode.create_from_contract_files(
        metadata_file=str(metadata),
        wasm_file=str(wasm),
        substrate=substrate,
    )
    print("deploying from:", keypair.ss58_address)
    print("payee:", args.payee)
    print("deposit:", args.deposit, "raw POT base units")
    contract = code.deploy(
        keypair=keypair,
        constructor="new",
        args={"payee": args.payee},
        value=args.deposit,
        gas_limit={"ref_time": args.ref_time, "proof_size": args.proof_size},
        upload_code=True,
    )
    print("contract:", contract.contract_address)


def contract_instance(args: argparse.Namespace) -> tuple[ContractInstance, Keypair]:
    substrate = connect(args.url)
    keypair = make_keypair(args.seed_uri)
    contract = ContractInstance.create_from_address(
        contract_address=args.contract,
        metadata_file=str(Path(args.metadata)),
        substrate=substrate,
    )
    return contract, keypair


def read_escrow(args: argparse.Namespace) -> None:
    contract, keypair = contract_instance(args)
    result = contract.read(keypair, "get_escrow")
    print(result.contract_result_data)


def exec_message(args: argparse.Namespace, message: str) -> None:
    contract, keypair = contract_instance(args)
    dry_run = contract.read(keypair, message)
    print("dry_run:", dry_run.value)
    print("gas_required:", dry_run.gas_required)

    if args.dry_run:
        return

    try:
        receipt = contract.exec(keypair, message, args={}, gas_limit=dry_run.gas_required)
    except SubstrateRequestException as exc:
        raise SystemExit(f"failed to submit {message}: {exc}") from exc

    print("success:", receipt.is_success)
    if receipt.is_success:
        print("events:", receipt.contract_events)
    else:
        print("error:", receipt.error_message)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Portaldot MilestoneEscrow helper")
    parser.add_argument("--url", default=os.environ.get("PORTALDOT_WS", DEFAULT_WS))
    parser.add_argument("--seed-uri", default=None)

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("chain-info").set_defaults(func=chain_info)

    balance_parser = sub.add_parser("balance")
    balance_parser.add_argument("--address")
    balance_parser.set_defaults(func=balance)

    deploy_parser = sub.add_parser("deploy")
    deploy_parser.add_argument("--payee", required=True)
    deploy_parser.add_argument("--deposit", type=int, required=True, help="Raw POT base units")
    deploy_parser.add_argument("--metadata", default=str(DEFAULT_METADATA))
    deploy_parser.add_argument("--wasm", default=str(DEFAULT_WASM))
    deploy_parser.add_argument("--ref-time", type=int, default=25_990_000_000)
    deploy_parser.add_argument("--proof-size", type=int, default=11_990_383_647_911_208_550)
    deploy_parser.set_defaults(func=deploy)

    for name, func in (("read", read_escrow), ("release", None), ("refund", None)):
        message_parser = sub.add_parser(name)
        message_parser.add_argument("--contract", required=True)
        message_parser.add_argument("--metadata", default=str(DEFAULT_METADATA))
        if name in {"release", "refund"}:
            message_parser.add_argument("--dry-run", action="store_true")
            message_parser.set_defaults(func=lambda a, msg=name: exec_message(a, msg))
        else:
            message_parser.set_defaults(func=func)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    func: Any = args.func
    func(args)


if __name__ == "__main__":
    main()
