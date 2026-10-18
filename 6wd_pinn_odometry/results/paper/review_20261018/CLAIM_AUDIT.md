# Claim audit and editorial notes

Checked against the project artifacts on 18 October 2026. No simulations,
training, or experimental metric tables were changed for this review.

## Quantitative claims

Paths below are relative to results/.

| Claim | Evidence |
|---|---|
| C3 M2/M3/M4 pooled position RMSE: 1.1077 / 0.0327 / 0.0324 m | sprint_20261014/tables/summary_metrics.csv; independently recomputed from nine evaluation_C3.npz files |
| Low-friction M2/M3/M4 pooled position RMSE: 0.5820 / 0.6700 / 0.6716 m | robustness_20261014/tables/physical_summary.csv; independently recomputed from nine evaluation_physical.npz files |
| C3 five-seed M3: 0.0302 ± 0.0044 m; M4: 0.0381 ± 0.0133 m | robustness_20261014/tables/multiseed_per_seed.csv and multiseed_summary.csv; mean and sample SD recomputed |
| Six train / three validation / nine test recordings | sprint_20261014/training_config.json; disjoint recording IDs verified |
| 1,410 parameters; eight inputs; tanh; output scaling; zero output initialization | sprint_20261014/scripts/train.py and training_config.json |
| Multi-step loss, actual timestep integration, horizon scaling, lambda=1 | sprint_20261014/scripts/train.py: rollout, sequence_target, losses |
| Same corrupted arrays for every estimator, valid zero values | sprint_20261014/scripts/evaluate.py and existing six-wheel estimator |

The review verifier checks saved predictions, not a fresh ROS/Gazebo run. Hashes
of the consulted source artifacts are in logs/source_sha256.json.

## Corrections and scope decisions

1. The supplied Word manuscript describes 0.000163 m endpoint drift as one
   low-friction straight trial. In physical_by_motion.csv, that value is
   mean_final_drift_m across three trials. The 0.5739 m maximum is also an
   aggregate maximum over those trials. Correct the later Results text.
2. Physical summary RMSE is pooled over synchronized samples, not the arithmetic
   mean of trajectory RMSEs. Use “pooled position RMSE.”
3. M3/M4 detailed table values use seed 20261014; five-seed means and sample
   standard deviations are separate quantities.
4. The physical comparison uses a matched control with longer stops than
   baseline C0. Do not compare its pooled metrics as if trial durations matched.
5. A median is bounded by two healthy same-side readings; it does not guarantee
   exact ground speed. Two faulty same-side readings remove that guarantee.
6. M4 integrates predicted twists and compares endpoints with supervised
   training-pose transitions. It is not an independent physics sensor, contact
   model, or unsupervised PDE solver.
7. The observability statement assumes unmeasured/unconstrained slip. These
   experiments demonstrate transfer failures; they do not constitute a formal
   observability proof for every encoder-only dynamical model.
8. Nine relevant references are cited in this review. The 19-entry bibliography
   in the supplied Word file has not been wholesale certified. Unused entries
   are not carried into the review bibliography.
9. Physical contact changes remain distinct from offline encoder corruption.
   The final protocol must report the runtime DART engine and specified ground
   friction parameters without calling them measured contact-pair coefficients.

## Primary sources consulted

- [Mandow et al., skid-steer kinematics, author-hosted paper](https://babel.isa.uma.es/_utils/downloads/logdownloads.php?f=downloads/jafma/papers/mandow2007ekw.pdf&t=pdf&u=jafma).
- [Zuo et al., visual-based kinematics and pose estimation](https://arxiv.org/abs/2006.04335).
- [Okawara et al., online calibration](https://arxiv.org/abs/2404.02515).
- [WhONet](https://arxiv.org/abs/2104.02581).
- [Navone et al., online wheel correction](https://arxiv.org/abs/2303.11725).
- [WING](https://arxiv.org/abs/2407.10101).
- [Karpatne et al., theory-guided data science](https://arxiv.org/abs/1612.08544).
- [Raissi et al., author project and PDE formulation](https://maziarraissi.github.io/PINNs/).
- [Savitzky–Golay bibliographic DOI](https://doi.org/10.1021/ac60214a047): existing project reference retained; publisher page could not be retrieved during this review.

Crossref metadata for the added Okawara and WING references are saved in logs/.
These publications provide methodological context; none supplies the performance
numbers of the present experiment.
