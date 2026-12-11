# Common tasks. Run from the repository root with the environment from README.md activated.
.PHONY: test lint verify replay notebook reproduce

# Unit tests.
test:
	python -m pytest tests

# Style: ruff on the whole tree, then the comment check on every tracked python file.
lint:
	ruff check .
	python3 -I scripts/check_comments.py $(shell git ls-files '*.py')

# Compare every result table with results/output_hashes.csv.
verify:
	python3 -I scripts/verify_outputs.py

# Rebuild every derived data table offline from the saved raw files (needs RAW_DIR for the untracked ones).
RAW_DIR ?= data/raw
replay:
	python3 -I data_pipeline/replay_derivations.py --raw-dir $(RAW_DIR)

# Execute the end-to-end notebook in place.
notebook:
	cd notebooks && jupyter nbconvert --to notebook --execute --inplace ABCA4_end_to_end.ipynb

# Rerun every analysis step (about one hour), then compare the tables.
reproduce:
	PYTHON=$$(which python) ./run_all.sh
	$(MAKE) verify
