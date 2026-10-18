#!/usr/bin/env python3
"""Analytical checks for odometry, corruption, frame alignment and physics gradients.

Synthetic arrays here are test fixtures, never experimental measurements.
"""
import copy
import json
from pathlib import Path
import unittest
import tempfile

import numpy as np
import torch

from evaluate import (corrupt, estimate, errors, integrate, local_frame, metric,
                      SixWheelEstimator, LEFT_WHEELS, RIGHT_WHEELS, read_csv)
from train import ResidualNet, losses, rollout

CONFIG = json.loads((Path(__file__).resolve().parents[1] / "experiment_config.json").read_text())


class ExperimentNumerics(unittest.TestCase):
    def test_nominal_analytic_velocity(self):
        v = estimate(np.full((1,6), 5.), "mean", CONFIG)
        np.testing.assert_allclose(v, [[.2, 0]], atol=1e-14)
        v = estimate(np.array([[4.,4.,4.,6.,6.,6.]]), "median", CONFIG)
        np.testing.assert_allclose(v, [[.2, .08/.22]], atol=1e-14)

    def test_one_outlier_and_majority_breakdown(self):
        x = np.array([[5.,5.,13.,5.,5.,5.]])
        np.testing.assert_allclose(estimate(x,"median",CONFIG), [[.2,0]], atol=1e-14)
        np.testing.assert_allclose(estimate(x,"mean",CONFIG), [[.2+.32/6,-.32/(3*.22)]])
        x[0,0] = 13
        np.testing.assert_allclose(estimate(x,"median",CONFIG), [[.36,-.32/.22]])

    def test_zero_is_valid_fault_value(self):
        x = np.array([[5.,5.,0.,5.,5.,5.]])
        np.testing.assert_allclose(estimate(x,"median",CONFIG), [[.2,0]], atol=1e-14)
        np.testing.assert_allclose(estimate(x,"mean",CONFIG), [[1/6,.2/(3*.22)]])

    def test_nonfinite_and_missing_encoder_rejected(self):
        estimator = SixWheelEstimator()
        values = dict(zip(LEFT_WHEELS+RIGHT_WHEELS, [5.]*6))
        values[LEFT_WHEELS[0]] = np.nan
        with self.assertRaises(ValueError):
            estimator.estimate(values)
        values.pop(LEFT_WHEELS[0])
        with self.assertRaises(ValueError):
            estimator.estimate(values)

    def test_bad_geometry_rejected(self):
        with self.assertRaises(ValueError):
            SixWheelEstimator(wheel_radius=0)
        with self.assertRaises(ValueError):
            SixWheelEstimator(wheel_separation=-.1)

    def test_quarter_circle_analytic_pose(self):
        t = np.linspace(0, np.pi/2, 2001)
        pred = integrate(t, np.tile([1.,1.], (len(t),1)))
        np.testing.assert_allclose(pred[-1], [1.,1.,np.pi/2], atol=1e-7)

    def test_bad_time_rejected(self):
        with self.assertRaises(ValueError):
            integrate(np.array([0.,0.]), np.zeros((2,2)))
        with self.assertRaises(ValueError):
            integrate(np.array([0.,.6]), np.zeros((2,2)))

    def test_world_frame_and_yaw_unwrap(self):
        pose = np.array([[3.,7.,np.pi/2], [3.,8.,np.pi/2]])
        np.testing.assert_allclose(local_frame(pose), [[0,0,0],[1,0,0]], atol=1e-14)
        wrap = np.array([[0,0,np.pi-.1],[0,0,-np.pi+.1]])
        self.assertAlmostEqual(local_frame(wrap)[-1,2], .2)

    def test_corruption_is_paired_and_does_not_modify_raw(self):
        raw = np.full((101,6), 5.)
        t = np.linspace(0,10,101)
        bad, mask = corrupt(raw,t,"C3",CONFIG)
        self.assertEqual(mask.sum(),50)
        self.assertTrue(np.array_equal(raw,np.full((101,6),5.)))
        self.assertTrue(np.all(bad[mask][:,[0,2]] == 13))
        self.assertTrue(np.all(bad[mask][:,[1,3,4,5]] == 5))
        self.assertTrue(np.all(bad[~mask] == 5))
        zero, _ = corrupt(raw,t,"C2",CONFIG)
        self.assertTrue(np.all(zero[mask,2] == 0))

    def test_metric_definition_and_heading_wrap(self):
        gt = np.zeros((2,3))
        pred = np.array([[0,0,2*np.pi-.1],[3,4,.1]])
        m = metric(pred,gt)
        self.assertAlmostEqual(m["position_rmse_m"],np.sqrt(12.5))
        self.assertEqual(m["max_position_error_m"],5)
        self.assertEqual(m["final_drift_m"],5)
        self.assertAlmostEqual(m["heading_rmse_rad"],.1)

    def test_differentiable_rollout_matches_baseline(self):
        t = np.linspace(0,1,101)
        vel = np.tile([.2,.4],(101,1))
        expected = integrate(t,vel)[-1]
        result = rollout(torch.tensor(vel[None,1:]),torch.tensor(np.diff(t)[None]))
        np.testing.assert_allclose(result.numpy()[0],expected,atol=1e-12)

    def test_repeated_encoder_stamp_matches_live_first_sample_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"encoder.csv"
            path.write_text("stamp_ns,v\n100,1.0\n100,2.0\n200,3.0\n")
            with self.assertRaises(ValueError):
                read_csv(path)
            stamps, values, _ = read_csv(path, allow_duplicate_stamps=True)
            np.testing.assert_array_equal(stamps, [100,200])
            np.testing.assert_array_equal(values[:,0], [1.0,3.0])
            path.write_text("stamp_ns,v\n200,1.0\n100,2.0\n")
            with self.assertRaises(ValueError):
                read_csv(path, allow_duplicate_stamps=True)

    def test_physics_loss_changes_parameter_gradient(self):
        torch.manual_seed(1)
        model = ResidualNet()
        data = dict(x=torch.zeros((2,50,8)),base=torch.zeros((2,50,2)),
                    y=torch.zeros((2,50,2)),dt=torch.full((2,50),.01),
                    endpoint=torch.tensor([[.05,0,.1],[.05,0,.1]]),
                    horizon=torch.full((2,),.5))
        index = torch.arange(2)
        loss, _, phys = losses(model,data,index,0.)
        loss.backward()
        grad_without = model.net[-1].bias.grad.clone()
        model.zero_grad()
        loss, _, phys = losses(model,data,index,1.)
        loss.backward()
        self.assertGreater(phys.item(),0)
        self.assertGreater(torch.linalg.norm(model.net[-1].bias.grad-grad_without).item(),.01)


if __name__ == "__main__":
    unittest.main(verbosity=2)
