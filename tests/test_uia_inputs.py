import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from validate_uia_inputs import validate
class UpInArmsInputs(unittest.TestCase):
 def test_complete_portable_bindings(self):
  report=validate();self.assertFalse(report['errors']);self.assertEqual(report['pages'],65);self.assertEqual(report['results'],219);self.assertFalse(report['foundryRuntimeTested'])
 @unittest.skipUnless((ROOT/'build/up-in-arms/native-records.json').exists(),'private native source inventory not distributed')
 def test_native_source_provenance_and_commands(self):
  report=validate(ROOT/'build/up-in-arms/native-records.json');self.assertTrue(report['nativeSourcesVerified']);self.assertFalse(report['errors'])
if __name__=='__main__':unittest.main()
