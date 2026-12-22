import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from orchestration.godot_runtime import GodotRuntime, GodotRuntimeError

class GodotRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        project=self.root/"game"/"Godot"
        project.mkdir(parents=True)
        (project/"project.godot").write_text("config_version=5\n",encoding="utf-8")
        self.runtime=GodotRuntime(self.root)
        self.runtime.state_dir=self.root/"state"
        self.runtime.state_file=self.runtime.state_dir/"runtime.json"
        self.runtime.log_file=self.runtime.state_dir/"runtime.log"

    def tearDown(self): self.temp.cleanup()

    @patch("orchestration.godot_runtime.sys.platform","linux")
    @patch("orchestration.godot_runtime.find_godot",return_value="/usr/bin/godot")
    @patch("orchestration.godot_runtime.godot_version",return_value="4.8.stable")
    @patch("orchestration.godot_runtime.subprocess.Popen")
    @patch("orchestration.godot_runtime.time.sleep")
    def test_launch_uses_fixed_project_arguments(self,sleep,popen,version,find):
        popen.return_value.pid=1234
        popen.return_value.poll.return_value=None
        with patch.object(self.runtime,"status",return_value={"running":False}):
            result=self.runtime.launch()
        self.assertTrue(result["started"])
        self.assertEqual(popen.call_args.args[0],["/usr/bin/godot","--path",str(self.root/"game"/"Godot")])
        self.assertTrue(popen.call_args.kwargs["start_new_session"])

    @patch("orchestration.godot_runtime.sys.platform","linux")
    def test_status_without_state_is_stopped(self):
        self.assertFalse(self.runtime.status()["running"])

    @patch("orchestration.godot_runtime.sys.platform","linux")
    def test_runtime_log_is_read(self):
        self.runtime.state_dir.mkdir(parents=True)
        self.runtime.log_file.write_text("Godot started\n",encoding="utf-8")
        self.assertIn("Godot started",self.runtime.read_log())

    @patch("orchestration.godot_runtime.sys.platform","linux")
    def test_missing_project_is_rejected(self):
        (self.runtime.project/"project.godot").unlink()
        with self.assertRaises(GodotRuntimeError): self.runtime.status()

if __name__=="__main__": unittest.main()
