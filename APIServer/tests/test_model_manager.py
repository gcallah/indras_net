"""
Tests that the model manager reports model failures instead of hanging.
"""
import os
from unittest import TestCase

import werkzeug.exceptions as wz

from APIServer.model_manager import modelManager, ModelManager
from propargs.propargs import PropArgs

from APIServer.props_api import get_props

# Without a user type, a model given props asks its questions on stdin and
# the test hangs. CI sets this; so do we, for local runs.
os.environ.setdefault("user_type", "test")

BASIC_ID = 0
NO_SUCH_MODEL = 999
# Every active model, so we can check that each one uses the props it is given:
ACTIVE_IDS = [0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17,
              18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29,
              30, 31, 32, 33, 34]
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

    def test_another_server_process_can_reach_a_model(self):
        """
        A production server runs several worker processes, each with its
        own model manager: a model made by one must answer the others.
        """
        model = modelManager.spawn_model(model_id=BASIC_ID, payload=None)
        other_worker = ModelManager()
        model = other_worker.run_model(model.exec_key, 3)
        self.assertEqual(model.period, 3)
        self.assertEqual(modelManager.get_model(model.exec_key).period, 3)
        other_worker.terminate_model(model.exec_key)
        with self.assertRaises(wz.NotFound):
            modelManager.run_model(model.exec_key, 1)
        other_worker.exit()

    def test_unknown_exec_key(self):
        with self.assertRaises(wz.NotFound):
            modelManager.run_model("no-such-key", 1)

    def test_models_use_their_props(self):
        """
        The front end sends edited props: every model must build itself
        from them, not from its defaults. We change the grid height, or,
        for models with no grid, their first numeric question.
        """
        for model_id in ACTIVE_IDS:
            with self.subTest(model_id=model_id):
                # What GET /models/props/<id> sends the front end:
                props = PropArgs.create_props(
                    str(model_id), prop_dict=get_props(model_id)).to_json()
                name, val = changed_prop(props)
                self.assertIsNotNone(name, "no numeric prop to change")
                props[name]["val"] = val
                model = modelManager.spawn_model(model_id=model_id,
                                                 payload=props)
                if name == "grid_height":
                    self.assertEqual(model.env.height, val)
                else:
                    self.assertEqual(model.get_prop(name), val)
                modelManager.terminate_model(model.exec_key)


def changed_prop(props):
    """
    Pick a prop to change and a new, in-range value for it.
    """
    names = ["grid_height"] if "grid_height" in props else [
        nm for nm, p in props.items()
        if p.get("question") and p.get("atype") in ("INT", "DBL")]
    if not names:
        return None, None
    prop = props[names[0]]
    low, high = prop.get("lowval"), prop.get("hival")
    if prop["atype"] == "INT":
        new = prop["val"] + 1
        if high is not None and new > high:
            new = prop["val"] - 1
    else:
        new = (low + high) / 2 if low is not None and high is not None \
            else prop["val"] * 1.5
        if new == prop["val"]:
            new = (new + high) / 2
    return names[0], new
