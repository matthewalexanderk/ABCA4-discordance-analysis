#!/usr/bin/env bash
# Runs the analysis steps in order, from the repository root, in the analysis environment (environment/requirements.txt).
# Step 0 (fetching external data, data_pipeline/) is not run here: it downloads about 1.2 GB and, for ESM1b, 7.8 GB.
# The derived tables it writes are already in data/derived/. See data_pipeline/README.md to rebuild them.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
run() { echo ">>> $*"; "$PY" -I "$@"; }

run scripts/run_concordance_models.py concordant discordant
run scripts/run_single_family_discordant.py
run scripts/run_position_check_all.py
run scripts/explain_concordant_discordant.py
run scripts/make_v2_figures.py
run scripts/make_comparison_decision_plots.py
run scripts/make_call_rate_tables.py
run scripts/run_sensitivity.py
run scripts/run_calibrated_cutoff_models.py
echo "Done. The cohort, baseline and descriptive tables are recomputed and checked by notebooks/ABCA4_end_to_end.ipynb."
