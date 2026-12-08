"""
This is the test suite for model_db.py.
It assumes we have a model with ID 0 and module 'basic'.
"""

from unittest import TestCase, skip
import db.model_db as mdb
from lib.utils import get_indra_home

BASIC_ID = 0
BASIC_MOD = "basic"
indra_dir = get_indra_home()


class ModelDBTestCase(TestCase):
    def setUp(self):
        pass

    def tearDown(self):
        pass

    def test_get_models(self):
        self.assertTrue(isinstance(mdb.get_models(), list))

    def test_get_model_by_id(self):
        model = mdb.get_model_by_id(BASIC_ID)
        self.assertTrue(model[mdb.MODEL_ID] == BASIC_ID)

    def test_get_model_by_mod(self):
        model = mdb.get_model_by_mod(BASIC_MOD)
        self.assertTrue(model[mdb.MODEL_MOD] == BASIC_MOD)
