import io
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import soundfile as sf

from viet_voice.batch import lock_output_directory, lower_process_priority, main, run, synthesize_batch


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.storage = tempfile.TemporaryDirectory()
        self.addCleanup(self.storage.cleanup)
        self.calls = []

    def synthesize_fixture(self, text, voice, seed, **options):
        self.calls.append((text, seed, options))
        buffer = io.BytesIO()
        sf.write(buffer, np.ones(4410, dtype=np.float32) * .1, 44100, format="WAV", subtype="PCM_16")
        return buffer.getvalue()

    def run_batch(self, sentences, **options):
        return synthesize_batch(sentences, self.storage.name, synthesis_function=self.synthesize_fixture,
                                engine_fingerprint="fixture-v1", **options)

    def test_real_wav_metadata_resampling_cache_and_stable_order(self):
        initial = self.run_batch([{"id": "mot", "text": "Má về."}, {"id": "hai", "text": "Ngoại chờ."}],
                                 pronunciation_dictionary={"Má": "Mạ"})
        self.assertEqual(initial[0]["sample_rate"], 48000)
        self.assertAlmostEqual(initial[0]["dur"], .1)
        self.assertEqual(initial[0]["text_goc"], "Má về.")
        self.assertEqual(initial[0]["text_doc"], "Mạ về.")
        reordered = self.run_batch([{"id": "hai", "text": "Ngoại chờ."}, {"id": "ba", "text": "Mới."}, {"id": "mot", "text": "Má về."}],
                                   pronunciation_dictionary={"Má": "Mạ"})
        self.assertEqual([item["cached"] for item in reordered], [True, False, True])
        self.assertEqual(initial[0]["effective_seed"], reordered[2]["effective_seed"])
        self.assertEqual(len(self.calls), 3)
        self.assertTrue(Path(initial[0]["path"]).is_absolute())
        self.assertEqual(json.loads((Path(self.storage.name) / "batch-result.json").read_text(encoding="utf-8")), reordered)

    def test_settings_and_corrupt_wav_invalidate_cache(self):
        result = self.run_batch(["Một."])
        self.run_batch(["Một."], speed=1)
        self.assertEqual(len(self.calls), 2)
        Path(result[0]["file"]).write_bytes(b"broken")
        self.run_batch(["Một."], speed=1)
        self.assertEqual(len(self.calls), 3)

    def test_extra_input_fields_survive_without_overriding_audio_results(self):
        sentence = {"id": "scene-1", "text": "Ngoại chờ.", "sec": 7, "dur": 99,
                    "path": "foreign.wav", "cached": "untrusted", "configuration": {"voice_id": "wrong"},
                    "scene": {"location": "river"}}
        original_sentence = json.loads(json.dumps(sentence))
        result = self.run_batch([sentence])[0]
        self.assertEqual(result["sec"], 7)
        self.assertEqual(result["scene"], {"location": "river"})
        self.assertAlmostEqual(result["dur"], .1)
        self.assertNotEqual(result["path"], "foreign.wav")
        self.assertFalse(result["cached"])
        self.assertEqual(result["configuration"]["voice_id"], "huu_dat")
        self.assertEqual(result["input_metadata"]["dur"], 99)
        self.assertEqual(sentence, original_sentence)
        sentence["sec"] = 8
        sentence["scene"]["location"] = "home"
        cached = self.run_batch([sentence])[0]
        self.assertTrue(cached["cached"])
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(cached["sec"], 8)
        self.assertEqual(cached["scene"]["location"], "home")
        self.assertEqual(result["scene"]["location"], "river")
        stored = json.loads((Path(self.storage.name) / "batch-result.json").read_text(encoding="utf-8"))
        self.assertEqual(stored[0], cached)

    def test_missing_required_fields_and_non_json_metadata_fail_before_synthesis(self):
        invalid_inputs = [{"text": "Thiếu ID"}, {"id": "missing-text"},
                          {"id": "invalid", "text": "A", "sec": float("nan")},
                          {"id": "invalid", "text": "A", "scene": object()}]
        for item in invalid_inputs:
            with self.subTest(item=item), self.assertRaises(ValueError):
                self.run_batch([item])
        self.assertEqual(self.calls, [])
        self.assertEqual(list(Path(self.storage.name).iterdir()), [])

    def test_rejects_path_duplicates_collisions_and_foreign_lock(self):
        for sentences in ([{"id": "../x", "text": "a"}], [{"id": "a", "text": "a"}, {"id": "A", "text": "b"}]):
            with self.assertRaises(ValueError):
                self.run_batch(sentences)
        output_path = Path(self.storage.name)
        (output_path / "0001.wav").write_bytes(b"unowned")
        with self.assertRaises(ValueError):
            self.run_batch(["a"])
        self.assertEqual((output_path / "0001.wav").read_bytes(), b"unowned")
        with lock_output_directory(output_path):
            with self.assertRaisesRegex(ValueError, "batch khác"):
                self.run_batch(["a"])

    def test_failed_synthesis_releases_lock_and_existing_files(self):
        def fail(*arguments, **options):
            raise RuntimeError("fixture failure")
        with self.assertRaises(RuntimeError):
            synthesize_batch(["a"], self.storage.name, synthesis_function=fail, engine_fingerprint="fixture")
        with lock_output_directory(self.storage.name):
            pass

    def test_changed_dictionary_and_model_invalidate_cache(self):
        self.run_batch(["Má về."], pronunciation_dictionary={"Má": "Mạ"})
        self.run_batch(["Má về."], pronunciation_dictionary={"Má": "Máa"})
        synthesize_batch(["Má về."], self.storage.name, synthesis_function=self.synthesize_fixture,
                         engine_fingerprint="fixture-v2", pronunciation_dictionary={"Má": "Máa"})
        self.assertEqual(len(self.calls), 3)

    def test_unused_dictionary_entries_keep_cache_and_refresh_metadata(self):
        first = self.run_batch(["Má về."], pronunciation_dictionary={"Má": "Mạ"})
        second = self.run_batch(["Má về."], pronunciation_dictionary={"Má": "Mạ", "ngoại": "bà"})
        self.assertTrue(second[0]["cached"])
        self.assertEqual(first[0]["sha256"], second[0]["sha256"])
        self.assertEqual(second[0]["configuration"]["pronunciation_dictionary"], {"Má": "Mạ", "ngoại": "bà"})
        third = self.run_batch(["Mạ về."], pronunciation_dictionary={"ngoại": "bà"})
        self.assertTrue(third[0]["cached"])
        self.assertEqual(third[0]["text_goc"], "Mạ về.")
        self.assertEqual(len(self.calls), 1)
        stored_metadata = json.loads((Path(self.storage.name) / "0001.viet-voice.json").read_text(encoding="utf-8"))
        self.assertEqual(stored_metadata["text_goc"], "Mạ về.")

    def test_pause_markers_are_word_boundaries_in_spoken_text_metadata(self):
        result = self.run_batch(["A[pause=1s]B"], punctuation_pauses={}, pronunciation_dictionary={"pause": "nghỉ"})
        self.assertEqual(result[0]["text_doc"], "A B")
        self.assertEqual(result[0]["text_goc"], "A[pause=1s]B")

    def test_failure_identifies_sentence_and_preserves_completed_output(self):
        def fail_second(text, *arguments, **options):
            if text == "fail":
                raise RuntimeError("fixture failure")
            return self.synthesize_fixture(text, *arguments, **options)
        with self.assertRaisesRegex(RuntimeError, "Câu hai:"):
            synthesize_batch([{"id": "mot", "text": "done"}, {"id": "hai", "text": "fail"}], self.storage.name,
                             synthesis_function=fail_second, engine_fingerprint="fixture-v1")
        self.assertTrue((Path(self.storage.name) / "mot.wav").exists())
        self.assertTrue(self.run_batch([{"id": "mot", "text": "done"}])[0]["cached"])

    def test_resampling_step_waveform_does_not_clip(self):
        def synthesize_step(*arguments, **options):
            waveform = np.concatenate([np.full(2205, .98, dtype=np.float32), np.full(2205, -.98, dtype=np.float32)])
            buffer = io.BytesIO()
            sf.write(buffer, waveform, 44100, format="WAV", subtype="PCM_16")
            return buffer.getvalue()
        results = synthesize_batch(["Step fixture."], self.storage.name, synthesis_function=synthesize_step,
                                   engine_fingerprint="step-fixture")
        samples, sample_rate = sf.read(results[0]["path"], dtype="float32")
        self.assertEqual(sample_rate, 48000)
        self.assertTrue(np.isfinite(samples).all())
        self.assertLessEqual(float(np.max(np.abs(samples))), .98004)
        self.assertEqual(int(np.count_nonzero((samples >= 32767 / 32768) | (samples <= -1))), 0)

    def test_cli_keeps_engine_logging_out_of_json_stdout(self):
        input_path = Path(self.storage.name) / "input.json"
        input_path.write_text('["hello"]', encoding="utf-8")
        stdout_buffer = io.StringIO()
        stderr_buffer = io.StringIO()
        def synthesize_with_log(*arguments, **options):
            print("engine log")
            return [{"id": "0001", "dur": .1}]
        with patch("sys.argv", ["batch", "--in", str(input_path), "--out", self.storage.name]), \
                patch("sys.stdout", stdout_buffer), patch("sys.stderr", stderr_buffer), \
                patch("viet_voice.batch.synthesize_batch", synthesize_with_log):
            self.assertEqual(main(), 0)
        self.assertEqual(json.loads(stdout_buffer.getvalue()), [{"id": "0001", "dur": .1}])
        self.assertIn("engine log", stderr_buffer.getvalue())

    def test_trim_normalization_and_python_api(self):
        def synthesize_padded(*arguments, **options):
            waveform = np.concatenate([np.zeros(4410, dtype=np.float32), np.full(4410, .1, dtype=np.float32),
                                       np.zeros(8820, dtype=np.float32), np.full(4410, .1, dtype=np.float32), np.zeros(8820, dtype=np.float32)])
            buffer = io.BytesIO()
            sf.write(buffer, waveform, 44100, format="WAV", subtype="PCM_16")
            return buffer.getvalue()
        results = run(["Padded."], self.storage.name, synthesis_function=synthesize_padded, engine_fingerprint="padded", sr=44100)
        samples, rate = sf.read(results[0]["path"], dtype="float32")
        self.assertAlmostEqual(results[0]["dur"], .5, places=3)
        self.assertAlmostEqual(float(np.max(np.abs(samples))), .98, places=4)
        active = np.flatnonzero(np.abs(samples) > .01)
        self.assertLessEqual(active[0] / rate, .05)
        self.assertLessEqual((len(samples) - active[-1] - 1) / rate, .05)
        self.assertGreater(np.count_nonzero(samples == 0) / rate, .25)
        no_processing = run(["Padded."], self.storage.name, synthesis_function=synthesize_padded,
                            engine_fingerprint="padded", sr=44100, trim=False, normalize="none")
        samples, _ = sf.read(no_processing[0]["path"], dtype="float32")
        self.assertFalse(no_processing[0]["cached"])
        self.assertAlmostEqual(no_processing[0]["dur"], .7, places=3)
        self.assertAlmostEqual(float(np.max(np.abs(samples))), .1, places=4)
        self.assertEqual(sf.info(no_processing[0]["path"]).subtype, "PCM_16")

    def test_metadata_committed_before_wave_allows_resume_after_interrupted_pair(self):
        original_replace = __import__("os").replace
        def interrupt_wave_replace(source, destination):
            if str(destination).endswith(".wav"):
                raise RuntimeError("fixture interrupted transaction")
            return original_replace(source, destination)
        with patch("viet_voice.batch.os.replace", interrupt_wave_replace):
            with self.assertRaises(RuntimeError):
                self.run_batch(["Resume."])
        self.assertTrue((Path(self.storage.name) / "0001.viet-voice.json").is_file())
        result = self.run_batch(["Resume."])
        self.assertFalse(result[0]["cached"])
        self.assertTrue(Path(result[0]["path"]).is_file())

    def test_killed_process_releases_lock_and_resumes_completed_sentence(self):
        directory = Path(self.storage.name)
        subprocess_script = directory / "kill_fixture.py"
        ready_path = directory / "second-started"
        subprocess_script.write_text(
            "import io,os,sys,time\nfrom pathlib import Path\n"
            f"sys.path.insert(0, {str(Path(__file__).resolve().parent.parent)!r})\n"
            "import numpy as np\nimport soundfile as sf\nfrom viet_voice.batch import synthesize_batch\n"
            "def fixture(text,*args,**kwargs):\n"
            f"    if text=='second':\n        Path({str(ready_path)!r}).write_text(str(os.getpid()))\n        time.sleep(60)\n"
            "    buffer=io.BytesIO()\n    sf.write(buffer,np.ones(4410,dtype=np.float32)*.1,44100,format='WAV')\n    return buffer.getvalue()\n"
            f"synthesize_batch([{{'id':'first','text':'first'}},{{'id':'second','text':'second'}}],{str(directory)!r},synthesis_function=fixture,engine_fingerprint='kill-fixture')\n",
            encoding="utf-8")
        child = subprocess.Popen([sys.executable, str(subprocess_script)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        try:
            deadline = time.monotonic() + 15
            while not ready_path.exists() and child.poll() is None and time.monotonic() < deadline:
                time.sleep(.05)
            self.assertTrue(ready_path.exists(), "Fixture did not reach second sentence")
            os.kill(int(ready_path.read_text()), signal.SIGTERM)
            child.wait(timeout=10)
            results = synthesize_batch([{"id": "first", "text": "first"}, {"id": "second", "text": "second"}], directory,
                                       synthesis_function=self.synthesize_fixture, engine_fingerprint="kill-fixture")
            self.assertEqual([result["cached"] for result in results], [True, False])
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=10)
            child.stderr.close()

    def test_threads_are_forwarded_and_change_cache(self):
        self.run_batch(["Threads."], threads=2)
        result = self.run_batch(["Threads."], threads=3)
        self.assertFalse(result[0]["cached"])
        self.assertEqual(self.calls[-1][2]["num_threads"], 3)

    def test_low_priority_requests_below_normal_on_windows(self):
        if sys.platform != "win32":
            with patch("viet_voice.batch.os.nice") as change_niceness:
                lower_process_priority()
            change_niceness.assert_called_once_with(5)
            return
        with patch("ctypes.WinDLL") as load_library:
            kernel_library = load_library.return_value
            kernel_library.GetCurrentProcess.return_value = 123
            kernel_library.SetPriorityClass.return_value = True
            lower_process_priority()
            kernel_library.SetPriorityClass.assert_called_once_with(123, 0x00004000)

    def test_cli_lines_stream_each_result_before_batch_completes(self):
        input_path = Path(self.storage.name) / "input.json"
        input_path.write_text('["hello"]', encoding="utf-8")
        stdout_buffer = io.StringIO()
        def synthesize_with_progress(*arguments, **options):
            result = {"id": "0001", "dur": .1, "cached": False, "elapsed_seconds": .2}
            options["progress_callback"](result)
            self.assertIn("0001 0.100s moi 0.200s", stdout_buffer.getvalue())
            return [result]
        with patch("sys.argv", ["batch", "--in", str(input_path), "--out", self.storage.name, "--log-format", "lines"]), \
                patch("sys.stdout", stdout_buffer), patch("sys.stderr", io.StringIO()), \
                patch("viet_voice.batch.synthesize_batch", synthesize_with_progress):
            self.assertEqual(main(), 0)
        self.assertIn("Tong 1 cau", stdout_buffer.getvalue())

    def test_foreign_batch_result_rejected_before_synthesizing(self):
        result_path = Path(self.storage.name) / "batch-result.json"
        result_path.write_text('{"foreign": true}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "không thuộc Viet Voice"):
            self.run_batch(["Do not generate."])
        self.assertEqual(self.calls, [])

    def test_none_normalization_safety_attenuates_overshoot_in_pcm16(self):
        def synthesize_step(*arguments, **options):
            buffer = io.BytesIO()
            sf.write(buffer, np.concatenate([np.full(2205, .98), np.full(2205, -.98)]), 44100, format="WAV", subtype="PCM_16")
            return buffer.getvalue()
        results = run(["Step."], self.storage.name, normalize="none", synthesis_function=synthesize_step, engine_fingerprint="step")
        samples, _ = sf.read(results[0]["path"], dtype="float32")
        self.assertLess(float(np.max(np.abs(samples))), 1)
        self.assertLess(results[0]["processing_result"]["amplitude_gain"], 1)
        self.assertEqual(sf.info(results[0]["path"]).subtype, "PCM_16")

    def test_public_package_ignores_unrelated_backend_namespace(self):
        collision_directory = Path(self.storage.name) / "consumer-project"
        unrelated_backend = collision_directory / "backend"
        unrelated_backend.mkdir(parents=True)
        (unrelated_backend / "__init__.py").write_text('PROJECT_BACKEND = True\n', encoding="utf-8")
        repository_directory = Path(__file__).resolve().parent.parent
        environment = {**os.environ, "PYTHONPATH": str(repository_directory), "PYTHONUTF8": "1"}
        imported = subprocess.run([sys.executable, "-c", "import backend; assert backend.PROJECT_BACKEND; from viet_voice.batch import run; assert callable(run)"],
                                  cwd=collision_directory, env=environment, capture_output=True, text=True, timeout=15)
        self.assertEqual(imported.returncode, 0, imported.stderr)
        command_help = subprocess.run([sys.executable, "-m", "viet_voice.batch", "--help"], cwd=collision_directory,
                                      env=environment, capture_output=True, text=True, encoding="utf-8", timeout=15)
        self.assertEqual(command_help.returncode, 0, command_help.stderr)
        self.assertIn("--sample-rate", command_help.stdout)


if __name__ == "__main__":
    unittest.main()
