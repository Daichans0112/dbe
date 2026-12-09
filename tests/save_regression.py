import json
import unittest
from browser_bridge import Bridge

class SaveRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b=Bridge()
        b.act(dict(op='new',seed=42,role='B'))
        cls.initial=json.loads(json.dumps(b.slots))
    def setUp(self):
        self.b=Bridge()
        self.b.restore(self.initial)
    def test_autosave(self):
        self.assertEqual(json.loads(self.b.slots['auto']),self.b.state)
    def test_manual_slots(self):
        for slot in ('1','2','3'):
            with self.subTest(slot=slot):
                self.b.act(dict(op='save',slot=slot))
                self.assertEqual(self.b.slots[slot],self.b.slots['auto'])
    def test_load(self):
        self.b.act(dict(op='save',slot='1'))
        before=self.b.state
        self.b.act(dict(op='advance',days=1))
        self.b.act(dict(op='load',slot='1'))
        self.assertEqual(self.b.state,before)
    def test_json_roundtrip(self):
        c=Bridge()
        c.restore(json.loads(json.dumps(self.b.slots)))
        self.assertEqual(c.state,self.b.state)
    def test_invalid_restore_atomic(self):
        for bad in ([],{'4':'{}'},{'1':self.initial['auto']},{'auto':'invalid'}):
            with self.subTest(bad=bad):
                before=dict(self.b.slots)
                with self.assertRaises((ValueError,KeyError,TypeError)):
                    self.b.restore(bad)
                self.assertEqual(self.b.slots,before)
    def test_confirmation(self):
        with self.assertRaises(ValueError):
            self.b.act(dict(op='new',seed=43))
        self.assertEqual(self.b.slots,self.initial)
    def test_invalid_manual_slot(self):
        with self.assertRaises(ValueError):
            self.b.act(dict(op='save',slot='4'))
        self.assertEqual(self.b.slots,self.initial)
    def test_world_identity(self):
        ids=[p['id'] for p in self.b.world()['players']]
        self.assertEqual(len(ids),len(set(ids)))
    def test_empty_restore(self):
        self.assertFalse(self.b.restore({})['ready'])
        self.assertEqual(self.b.slots,{})
    def test_invalid_advance(self):
        with self.assertRaises(ValueError):
            self.b.act(dict(op='advance',days=2))
        self.assertEqual(self.b.slots,self.initial)

if __name__=='__main__':
    unittest.main(verbosity=2)
