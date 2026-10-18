#!/usr/bin/env python3
"""Numerical unit checks; synthetic fixtures are not experimental results."""
import json
import unittest
import numpy as np
from evaluate_extension import EXT, BASE, extension_fault, slip_statistics

class RobustnessTests(unittest.TestCase):
    def setUp(self):
        self.t = np.linspace(0, 8, 801)
        self.wheels = np.column_stack([self.t + i for i in range(6)])
        self.protocol = json.loads((EXT/"protocol.json").read_text())
        self.config = json.loads((BASE/"experiment_config.json").read_text())

    def test_bias_channels_window_and_input_preservation(self):
        original = self.wheels.copy()
        for name in ("C4", "G1", "G2"):
            spec = self.protocol["additional_encoder_conditions"][name]
            output, mask = extension_fault(self.wheels, self.t, spec)
            expected = original.copy()
            for i in spec["indices"]:
                expected[(self.t>=2)&(self.t<6), i] += spec["bias_rad_s"]
            np.testing.assert_allclose(output, expected)
            np.testing.assert_array_equal(mask, (self.t>=2)&(self.t<6))
            np.testing.assert_array_equal(self.wheels, original)

    def test_stale_velocity_holds_then_recovers(self):
        spec = self.protocol["additional_encoder_conditions"]["C5"]
        result, mask = extension_fault(self.wheels, self.t, spec)
        np.testing.assert_allclose(result[200:300,2], self.wheels[199,2])
        np.testing.assert_allclose(result[400:500,2], self.wheels[399,2])
        np.testing.assert_array_equal(result[~mask], self.wheels[~mask])
        np.testing.assert_array_equal(result[:,[0,1,3,4,5]],self.wheels[:,[0,1,3,4,5]])
        np.testing.assert_array_equal(self.t,np.linspace(0,8,801))

    def test_ideal_rolling_zero_slip(self):
        wheels = np.full((len(self.t),6), .15/self.config["wheel_radius_m"])
        gt = np.column_stack((.15*self.t, np.zeros_like(self.t), np.zeros_like(self.t)))
        stats, _, _, ratio, eligible = slip_statistics(self.t,wheels,gt,self.config)
        np.testing.assert_allclose(ratio[eligible],0,atol=1e-12)
        self.assertEqual(stats["duration_slip_gt_20pct_s"],0)

    def test_half_forward_speed_half_slip_rotated_heading(self):
        wheels=np.full((len(self.t),6),.15/self.config["wheel_radius_m"])
        gt=np.column_stack((np.zeros_like(self.t),.075*self.t,np.full_like(self.t,np.pi/2)))
        stats, _, true_v, ratio, eligible=slip_statistics(self.t,wheels,gt,self.config)
        np.testing.assert_allclose(true_v,.075,atol=1e-12)
        np.testing.assert_allclose(ratio[eligible],.5,atol=1e-12)
        self.assertAlmostEqual(stats["duration_slip_gt_20pct_s"],8)

if __name__ == "__main__":
    unittest.main(verbosity=2)
