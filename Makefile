PYTHON ?= .venv/bin/python
LOCAL_NODE_BIN ?= /tmp/portaldot-local-node/substrate-contracts-node-mac/substrate-contracts-node
LOCAL_WS ?= ws://127.0.0.1:9944
LOCAL_SEED_URI ?= //Alice
LOCAL_PAYEE ?= 5FHneW46xGXgs5mUiveU4sbTyGBzmstUspZC92UhjJM694ty
LOCAL_DEPOSIT ?= 100000000000000
LOCAL_REF_TIME ?= 590891658
LOCAL_PROOF_SIZE ?= 35058
LOCAL_SALT ?= local-$(shell date +%s)
LOCAL_CONTRACT ?=
DEMO_COLOR ?= auto
NO_PROXY_ENV = env -u http_proxy -u https_proxy -u all_proxy -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY NO_PROXY=127.0.0.1,localhost,::1

.PHONY: test build bundle chain-info balance preflight local-node local-chain-info local-balance local-preflight local-deploy local-read local-release-dry-run demo-local demo-local-with-node

test:
	cd contracts/milestone_escrow && cargo test

build:
	cargo contract build --manifest-path contracts/milestone_escrow/Cargo.toml -Z original-manifest --generate code-only

bundle:
	cargo contract build --manifest-path contracts/milestone_escrow/Cargo.toml --generate all

chain-info:
	$(PYTHON) scripts/portaldot.py chain-info

balance:
	$(PYTHON) scripts/portaldot.py balance

preflight:
	$(PYTHON) scripts/portaldot.py preflight

local-node:
	$(LOCAL_NODE_BIN) --dev --tmp --rpc-port 9944 --rpc-methods unsafe --finalize-delay-sec 1

local-chain-info:
	$(NO_PROXY_ENV) PORTALDOT_WS=$(LOCAL_WS) $(PYTHON) scripts/portaldot.py chain-info

local-balance:
	$(NO_PROXY_ENV) PORTALDOT_WS=$(LOCAL_WS) PORTALDOT_SEED_URI="$(LOCAL_SEED_URI)" $(PYTHON) scripts/portaldot.py balance

local-preflight:
	$(NO_PROXY_ENV) PORTALDOT_WS=$(LOCAL_WS) PORTALDOT_SEED_URI="$(LOCAL_SEED_URI)" $(PYTHON) scripts/portaldot.py preflight --deposit $(LOCAL_DEPOSIT)

local-deploy:
	$(NO_PROXY_ENV) PORTALDOT_WS=$(LOCAL_WS) PORTALDOT_SEED_URI="$(LOCAL_SEED_URI)" $(PYTHON) scripts/portaldot.py deploy --payee $(LOCAL_PAYEE) --deposit $(LOCAL_DEPOSIT) --ref-time $(LOCAL_REF_TIME) --proof-size $(LOCAL_PROOF_SIZE) --salt "$(LOCAL_SALT)"

local-read:
	test -n "$(LOCAL_CONTRACT)" || (echo "Set LOCAL_CONTRACT=<contract-address>" && exit 1)
	$(NO_PROXY_ENV) PORTALDOT_WS=$(LOCAL_WS) PORTALDOT_SEED_URI="$(LOCAL_SEED_URI)" $(PYTHON) scripts/portaldot.py read --contract $(LOCAL_CONTRACT)

local-release-dry-run:
	test -n "$(LOCAL_CONTRACT)" || (echo "Set LOCAL_CONTRACT=<contract-address>" && exit 1)
	$(NO_PROXY_ENV) PORTALDOT_WS=$(LOCAL_WS) PORTALDOT_SEED_URI="$(LOCAL_SEED_URI)" $(PYTHON) scripts/portaldot.py release --contract $(LOCAL_CONTRACT) --dry-run

demo-local:
	@DEMO_COLOR=$(DEMO_COLOR) PYTHON=$(PYTHON) LOCAL_WS=$(LOCAL_WS) LOCAL_SEED_URI="$(LOCAL_SEED_URI)" LOCAL_PAYEE=$(LOCAL_PAYEE) LOCAL_DEPOSIT=$(LOCAL_DEPOSIT) LOCAL_REF_TIME=$(LOCAL_REF_TIME) LOCAL_PROOF_SIZE=$(LOCAL_PROOF_SIZE) scripts/local_demo.sh

demo-local-with-node:
	@DEMO_COLOR=$(DEMO_COLOR) PYTHON=$(PYTHON) LOCAL_NODE_BIN=$(LOCAL_NODE_BIN) LOCAL_WS=$(LOCAL_WS) LOCAL_SEED_URI="$(LOCAL_SEED_URI)" LOCAL_PAYEE=$(LOCAL_PAYEE) LOCAL_DEPOSIT=$(LOCAL_DEPOSIT) LOCAL_REF_TIME=$(LOCAL_REF_TIME) LOCAL_PROOF_SIZE=$(LOCAL_PROOF_SIZE) scripts/local_demo.sh --start-node
