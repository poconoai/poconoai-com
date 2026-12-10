.PHONY: build dry-run check

# The only build tool in this repository is tools/build-partials.js (Node.js, no npm install).
# Earlier targets called tools/*.py scripts that are not in the repository; they were removed in the
# December 2026 refresh so `make` never pretends to run a check that does not exist.

build:
	node tools/build-partials.js

dry-run:
	node tools/build-partials.js --dry-run --verbose

# Fails (exit 1) when any page is out of sync with partials/.
check:
	node tools/build-partials.js --check
