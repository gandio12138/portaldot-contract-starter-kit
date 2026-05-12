.PHONY: test build bundle chain-info balance

test:
	cd contracts/milestone_escrow && cargo test

build:
	cd contracts/milestone_escrow && cargo contract build -Z original-manifest --generate code-only

bundle:
	cd contracts/milestone_escrow && cargo contract build

chain-info:
	python scripts/portaldot.py chain-info

balance:
	python scripts/portaldot.py balance
