# Paper figure and table captions

All figures are based on actual Gazebo model poses and measured encoders.
C1–C3 are offline encoder corruption, not controlled physical-slip interventions.

- **trajectories.pdf:** Ground-truth and estimated planar paths for the first
  held-out repeat of straight, turning and combined motion under C0–C3. Each
  panel uses a single initial SE(2) alignment; no trajectory fitting is applied.
- **fault_comparison.pdf:** Sample-weighted position and wrapped-heading RMSE
  across nine held-out trajectories per condition, compared against Gazebo model
  ground truth. Each estimator receives the identical six encoder measurements.
- **repeat_variation.pdf:** Mean position RMSE and sample standard deviation over
  three repeated test runs, separately for each motion and fault condition.
  Bars are run variation, not confidence intervals or neural-seed uncertainty.
- **training_curves.pdf:** Supervised training loss, SE(2) consistency loss and
  validation trajectory score for matched M3/M4 networks. Checkpoints are selected
  using validation data; test data do not contribute to these curves.
- **summary_metrics.tex:** Two-column LaTeX table of pooled error metrics, requiring
  the booktabs package. The reported mean final drift averages endpoint position
  errors over nine test runs. Maximum error is the largest sample error.
- **motion_metrics.csv:** Three-repeat mean and sample standard deviation of
  position RMSE, heading RMSE, maximum position error and final drift by motion,
  fault condition and estimator.

IEEE submission readiness still requires author review, appropriate citations,
paper-specific numbering and caption placement. No hardware or controlled-slip
figure is supplied.
