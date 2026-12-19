import os
import socket
import subprocess
import sys
import unittest

from backend.launch import resolve_port


class LauncherTests(unittest.TestCase):
    def test_port_default_and_boundaries(self):
        self.assertEqual(resolve_port(None), 8765)
        self.assertEqual(resolve_port(" 8766 "), 8766)
        self.assertEqual(resolve_port("1"), 1)
        self.assertEqual(resolve_port("65535"), 65535)
        for invalid_port in ("", "0", "65536", "1.5", "-1", "abc", "８７６５"):
            with self.subTest(port=invalid_port), self.assertRaises(ValueError):
                resolve_port(invalid_port)

    def test_occupied_port_exits_without_opening_another_app(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            port = listener.getsockname()[1]
            result = subprocess.run(
                [sys.executable, "-m", "backend.launch"],
                env={**os.environ, "VIET_VOICE_PORT": str(port), "PYTHONUTF8": "1"},
                capture_output=True, text=True, encoding="utf-8", timeout=15,
            )
        self.assertEqual(result.returncode, 2)
        self.assertIn("VIET_VOICE_PORT", result.stderr)


if __name__ == "__main__":
    unittest.main()
