from base64 import b64encode
from hashlib import sha256
import re
import unittest

from gitscape import build


class LocalPreview(unittest.TestCase):
    def test_toolbar_is_local_and_only_bundled_script_is_allowed(self):
        config = dict(user="sample-dev", components=["intro", "banner"],
                      intro='</main><script>unsafe()</script> {{script}}')
        files = build.render(config, {"user": "sample-dev"})
        readme, preview = files["README.md"], files["preview.html"]
        self.assertNotIn("<script", readme)
        self.assertNotIn("预览设置", readme)
        self.assertIn(readme, preview)
        self.assertIn("&lt;script&gt;unsafe()&lt;/script&gt; {{script}}", preview)
        scripts = re.findall(r"<script>(.*?)</script>", preview, re.S)
        self.assertEqual(len(scripts), 1)
        digest = b64encode(sha256(scripts[0].encode()).digest()).decode("ascii")
        self.assertIn(f"script-src 'sha256-{digest}';", preview)
        self.assertIn("default-src 'none'", preview)
        self.assertNotIn("sample-dev", scripts[0])

    def test_minimal_profile_is_readable_without_scripts(self):
        files = build.render(dict(user="sample-dev", components=["intro"]), {"user": "sample-dev"})
        preview = files["preview.html"]
        self.assertIn("<header hidden>", preview)
        self.assertIn("<main>\n" + files["README.md"] + "</main>", preview)
        self.assertNotIn("<picture>", preview)
        self.assertNotIn("{{", preview)
