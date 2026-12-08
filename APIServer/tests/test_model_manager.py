"""
Tests that the model manager reports model failures instead of hanging.
"""
from unittest import TestCase

import werkzeug.exceptions as wz

from APIServer.model_manager import modelManager

BASIC_ID = 0
NO_SUCH_MODEL = 999
# Props that make the basic model raise an exception while it is created:
BAD_PROPS = {"grid_height": {"val": "abc"}, "grid_width": {"val": None}}


class ModelManagerTestCase(TestCase):
    def test_unknown_model(self):
        with self.assertRaises(wz.NotFound):
            modelManager.spawn_model(model_id=NO_SUCH_MODEL, payload={})

    def test_model_that_crashes(self):
        with self.assertRaises(wz.InternalServerError) as cm:
            modelManager.spawn_model(model_id=BASIC_ID, payload=BAD_PROPS)
        self.assertIn("TypeError", cm.exception.description)

    def test_good_model_runs(self):
        model = modelManager.spawn_model(model_id=BASIC_ID, payload=None)
        model = modelManager.run_model(model.exec_key, 2)
        self.assertEqual(model.period, 2)
        modelManager.terminate_model(model.exec_key)
