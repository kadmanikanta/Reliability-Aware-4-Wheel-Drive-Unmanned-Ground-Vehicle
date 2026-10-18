# Modified files and review scope

This work made no Git commit or push. The conference subtree was already untracked
when the sprint began; an untracked listing is not a list of newly authored files.

Updated:
- ../README.md — current research methods, measured C0–C6/G1/G2 results, five seeds,
  verified launch/reproduction commands and limitations.
- ../.gitignore — conference outputs, bags, checkpoints, environments, credentials,
  caches and duplicate reproduction/training copies.
- EXPERIMENT_REPORT.md — consolidated actual measurements and verification evidence.
- MODIFIED_FILES.md — this review inventory.

Created experimental output families:
- sprint_20261014/ — preserved initial benchmark: collection/synchronization,
  M1–M4 training/evaluation, configs, raw CSV/NPZ datasets, tables, figures, logs,
  local ignored models/environment and source/checksum provenance.
- robustness_20261014/ — controlled physical contact-friction trials, additional
  encoder faults, four additional neural seeds, audit/reproduction/documentation
  scripts, raw datasets, predictions, five additional figure pairs and tables.

The baseline scientific artifacts are frozen and checked against
[the copied original manifest](robustness_20261014/provenance/frozen_baseline_artifact_sha256.json).
The current [integrity audit](robustness_20261014/logs/integrity_audit.json) verifies
original journal/platform source hashes as well.

Preserved pre-existing tracked changes:
- Parent .gitignore.
- Parent ros2_ws/src/robot_simulation/launch/simulation.launch.py.
- Parent ros2_ws/src/robot_simulation/package.xml.

The parent journal README, original six-wheel platform, conference live estimator
implementation, existing bags and rejected recordings were not replaced or deleted.
The physical launch wrapper reuses the original simulation launch with separate
copied world files. No model was retuned after test evaluation.

Local checkpoints, the ML environment, ROS outputs, existing large bags and
duplicated seed datasets are intentionally ignored. Original measured datasets
remain preserved and available for review. LaTeX table fragments require booktabs;
an IEEE manuscript compilation was not performed.
