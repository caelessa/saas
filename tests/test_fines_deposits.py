"""Run this suite in a fresh interpreter, isolated from other app imports."""
import subprocess,sys,unittest
from pathlib import Path
if __name__=="__main__":
    import fines_deposits_fixture
    unittest.main(module=fines_deposits_fixture)
else:
    class FineSubprocessTests(unittest.TestCase):
        def test_fines_integration(self):
            result=subprocess.run([sys.executable,str(Path(__file__).resolve())],capture_output=True,text=True,timeout=180)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
