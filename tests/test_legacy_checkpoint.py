"""Tests for the selective legacy-checkpoint reader.

They need torch, which is not in the analysis environment, so they are
skipped there. Run them in the ESM environment with
``<esm-env>/bin/python -I -m unittest discover -s tests``.
"""
# Postpone evaluation of type annotations.
from __future__ import annotations

# Standard-library tools for the fixture and the tests.
import argparse
import importlib.util
import pickle
import sys
import tempfile
import unittest
from pathlib import Path

# The reader lives in the data pipeline folder.
PIPELINE = Path(__file__).resolve().parent.parent / "data_pipeline"
sys.path.insert(0, str(PIPELINE))

# The tests run only where torch is installed.
HAS_TORCH = importlib.util.find_spec("torch") is not None


@unittest.skipUnless(HAS_TORCH, "torch is not installed")
class LegacyCheckpointTests(unittest.TestCase):
    """Check the reader against torch's own loader."""

    def setUp(self):
        """Write a small legacy-format checkpoint to a temp file."""
        # torch and the module under test are imported here, so the
        # skip decorator can act first.
        import legacy_checkpoint
        import torch

        # Keep both on the instance for the tests.
        self.torch = torch
        self.lc = legacy_checkpoint
        # Temporary folder, removed after each test.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "ckpt.pt"
        # Tensors of several shapes, dtypes and storage layouts.
        base = torch.arange(12, dtype=torch.float32)
        self.model = {
            "a.weight": torch.randn(3, 4),
            "b.bias": torch.arange(5, dtype=torch.float32),
            "view": base.view(3, 4)[1:],        # shares storage with 'whole'
            "whole": base,
            "ints": torch.arange(6, dtype=torch.int64).view(2, 3).t(),
        }
        # Optimiser state, which the reader must skip.
        self.optimizer = {"state": torch.randn(1000)}
        # Save in the legacy (non-zip) format.
        torch.save({"args": argparse.Namespace(arch="x"), "model": self.model,
                    "optimizer": self.optimizer}, self.path,
                   _use_new_zipfile_serialization=False)

    def test_model_tensors_equal_torch_load(self):
        """The model tensors equal those loaded by torch."""
        # The reader's result and torch's own result.
        tensors, others = self.lc.load_entry(self.path)
        reference = self.torch.load(self.path, weights_only=False)["model"]
        self.assertEqual(set(tensors), set(reference))
        for name, expected in reference.items():
            # Values, shape, strides and dtype all match.
            self.assertTrue(self.torch.equal(tensors[name], expected), name)
            self.assertEqual(tensors[name].shape, expected.shape)
            self.assertEqual(tensors[name].stride(), expected.stride())
            self.assertEqual(tensors[name].dtype, expected.dtype)
        # Other entries are returned as read.
        self.assertEqual(others["args"].arch, "x")

    def test_other_entries_are_not_read(self):
        """Tensors of other entries stay as placeholders."""
        # Read the checkpoint; only the model entry is loaded.
        _, others = self.lc.load_entry(self.path)
        self.assertIsInstance(others["optimizer"]["state"],
                              self.lc.TensorRef)

    def test_truncated_file_fails_the_layout_check(self):
        """A file missing its last bytes is refused."""
        # Cut eight bytes off the end.
        data = self.path.read_bytes()
        self.path.write_bytes(data[:-8])
        with self.assertRaises(RuntimeError):
            self.lc.load_entry(self.path)

    def test_zip_format_is_refused(self):
        """A checkpoint in the newer zip format is refused."""
        # Overwrite with the new zip format.
        self.torch.save({"model": self.model}, self.path)
        with self.assertRaises((RuntimeError, pickle.UnpicklingError)):
            self.lc.load_entry(self.path)


# Run the tests when executed as a script.
if __name__ == "__main__":
    # Hand over to unittest.
    unittest.main()
