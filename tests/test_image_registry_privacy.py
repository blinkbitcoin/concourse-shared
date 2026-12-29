"""Verify shared image-resource fragments fail closed for private repositories."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FRAGMENTS = ROOT / "shared/ci/pipeline-fragments.lib.yml"

BASE_VALUES = """#@data/values
---
gh_repository: sample-service
docker_registry_user: ((docker-creds.username))
docker_registry_password: ((docker-creds.password))
"""


@unittest.skipUnless(shutil.which("ytt") or os.environ.get("GITHUB_ACTIONS") == "true", "requires ytt")
class ImageRegistryPrivacyTests(unittest.TestCase):
    def render(self, resource_expr, extra_values=""):
        pipeline = (
            '#@ load("vendor/pipeline-fragments.lib.yml", '
            '"edge_image_resource", "versioned_image_resource", "latest_image_resource")\n'
            f"resources:\n- #@ {resource_expr}\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            ci = Path(tmp)
            (ci / "vendor").mkdir()
            shutil.copyfile(FRAGMENTS, ci / "vendor/pipeline-fragments.lib.yml")
            (ci / "pipeline.yml").write_text(pipeline)
            (ci / "values.yml").write_text(BASE_VALUES + extra_values)
            return subprocess.run(["ytt", "-f", str(ci), "-o", "json"], capture_output=True, text=True)

    def test_public_repo_allows_public_and_private_targets(self):
        for expr, expected_repo in [
            ("edge_image_resource()", "us.gcr.io/galoy-org/sample-service"),
            ("edge_image_resource(publicRepo=True)", "us.gcr.io/galoy-org/sample-service"),
            ("edge_image_resource(publicRepo=False)", "gcr.io/galoy-org/sample-service"),
            ("versioned_image_resource()", "us.gcr.io/galoy-org/sample-service"),
            ("versioned_image_resource(publicRepo=False)", "gcr.io/galoy-org/sample-service"),
            ("latest_image_resource()", "gcr.io/galoy-org/sample-service"),
            ("latest_image_resource(publicRepo=True)", "us.gcr.io/galoy-org/sample-service"),
        ]:
            with self.subTest(expr=expr):
                res = self.render(expr, "git_charts_uri: git@github.com:blinkbitcoin/charts.git\n")
                self.assertEqual(res.returncode, 0, res.stderr)
                rendered = json.loads(res.stdout)
                self.assertEqual(rendered["resources"][0]["source"]["repository"], expected_repo)

    def test_private_charts_consumer_rejects_public_registry(self):
        extra = "git_charts_uri: git@github.com:example/private-charts.git\n"
        for expr in [
            "edge_image_resource()",
            "edge_image_resource(publicRepo=True)",
            "versioned_image_resource()",
            "versioned_image_resource(publicRepo=True)",
            "latest_image_resource(publicRepo=True)",
        ]:
            with self.subTest(expr=expr):
                res = self.render(expr, extra)
                self.assertNotEqual(res.returncode, 0, f"{expr} must fail closed")
                self.assertIn("private repository cannot publish to public registry", res.stderr)

    def test_mixed_case_private_charts_rejects_public_registry(self):
        res = self.render("edge_image_resource()", "git_charts_uri: https://github.com/example/Private-Charts.git\n")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("private repository cannot publish to public registry", res.stderr)

    def test_private_charts_consumer_allows_private_registry(self):
        extra = "git_charts_uri: git@github.com:example/private-charts.git\n"
        for expr in [
            "edge_image_resource(publicRepo=False)",
            "versioned_image_resource(publicRepo=False)",
            "latest_image_resource()",
            "latest_image_resource(publicRepo=False)",
        ]:
            with self.subTest(expr=expr):
                res = self.render(expr, extra)
                self.assertEqual(res.returncode, 0, res.stderr)
                rendered = json.loads(res.stdout)
                self.assertEqual(rendered["resources"][0]["source"]["repository"], "gcr.io/galoy-org/sample-service")

    def test_private_repo_flag_rejects_public_registry_without_private_charts(self):
        extra = "private_repo: true\ngit_charts_uri: git@github.com:blinkbitcoin/sample-service.git\n"
        for expr in [
            "edge_image_resource()",
            "edge_image_resource(publicRepo=True)",
            "versioned_image_resource()",
            "latest_image_resource(publicRepo=True)",
        ]:
            with self.subTest(expr=expr):
                res = self.render(expr, extra)
                self.assertNotEqual(res.returncode, 0, f"{expr} must fail closed")
                self.assertIn("private repository cannot publish to public registry", res.stderr)

        res = self.render("edge_image_resource(publicRepo=False)", extra)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout)["resources"][0]["source"]["repository"], "gcr.io/galoy-org/sample-service")

    def test_non_boolean_private_repo_fails_closed(self):
        res = self.render("edge_image_resource(publicRepo=False)", 'private_repo: "false"\n')
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("private_repo must be a boolean", res.stderr)

    def test_non_boolean_public_repo_fails_closed(self):
        for expr in [
            'edge_image_resource(publicRepo="false")',
            "edge_image_resource(publicRepo=None)",
            "versioned_image_resource(publicRepo=0)",
            "latest_image_resource(publicRepo=1)",
        ]:
            with self.subTest(expr=expr):
                res = self.render(expr)
                self.assertNotEqual(res.returncode, 0, f"{expr} must fail closed")
                self.assertIn("publicRepo must be a boolean", res.stderr)


if __name__ == "__main__":
    unittest.main()
