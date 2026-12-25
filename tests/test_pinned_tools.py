"""Check the release image Carvel pins and reject bad downloads."""
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ToolTests(unittest.TestCase):
    def test_pins(self):
        text = (ROOT / 'images/release/Dockerfile').read_text()
        self.assertNotIn('carvel.dev/install.sh', text)
        block = text.split('RUN set -eu; ', 1)[1].split('\n\n', 1)[0].replace('\\\n  ', '')
        for name in 'ytt imgpkg kbld kapp kwt vendir kctrl'.split():
            self.assertRegex(block, rf'install_tool {name} [a-z-]+ [0-9.]+ [0-9a-f]{{64}};')
        carvel = block.split('install_tool() {', 1)[1]
        self.assertLess(carvel.index('sha256sum --check'), carvel.index('install -m'))
        self.assertIn('test "$actual" = "$expected"', carvel)
        with tempfile.TemporaryDirectory() as tmp:
            stub = 'curl() { printf wrong > "$2"; }; install() { touch unexpected; }; tar() { touch unexpected; }; '
            result = subprocess.run(['sh', '-eu', '-c', stub + block.replace('/usr/local/bin', tmp)],
                                    cwd=tmp, text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('FAILED', result.stdout)
            self.assertFalse((Path(tmp) / 'unexpected').exists())