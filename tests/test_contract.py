import os
import pathlib
import subprocess
import tempfile
import unittest

import yaml
from PIL import Image


ROOT = pathlib.Path(__file__).resolve().parents[1]


class DouyinContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = yaml.safe_load((ROOT / "lzc-manifest.yml").read_text())
        cls.package = yaml.safe_load((ROOT / "package.yml").read_text())
        cls.action = yaml.safe_load((ROOT / "lazycat-action.yml").read_text())

    def test_package_and_release_source(self):
        self.assertEqual(self.package["package"], "cloud.lazycat.app.download.douyin")
        self.assertGreaterEqual(tuple(map(int, self.package["version"].split("."))), (5, 1, 13))
        self.assertEqual(self.action["source"]["select"]["strategy"], "release")
        self.assertRegex("v5.1.13", self.action["source"]["select"]["tag_regex"])
        self.assertEqual(
            self.action["images"][0]["source"],
            "docker.io/evil0ctal/douyin_tiktok_download_api:{source_version}",
        )

    def test_stack_has_migration_worker_and_persistence(self):
        services = self.manifest["services"]
        self.assertEqual(set(("douyin", "worker", "downloader", "postgres", "redis")), set(services))
        self.assertIn("/lzcapp/var/douyin/media:/var/lib/dtk/media", services["douyin"]["binds"])
        self.assertIn("/lzcapp/var/douyin/postgres:/home/postgres/pgdata/data", services["postgres"]["binds"])
        self.assertIn("/lzcapp/var/douyin/redis:/data", services["redis"]["binds"])
        self.assertEqual(services["douyin"]["command"], "/lzcapp/pkg/content/start-api.sh")
        self.assertEqual(services["worker"]["command"], "worker")
        self.assertEqual(set(services["douyin"]["depends_on"]), {"postgres", "redis", "downloader"})
        self.assertEqual(services["worker"]["depends_on"], ["douyin"])
        self.assertEqual(services["postgres"]["healthcheck"]["test"][0], "CMD")
        self.assertIn("SELECT 1", services["postgres"]["healthcheck"]["test"])
        self.assertIn("PGPASSWORD={{ .U.postgres_password }}", services["postgres"]["environment"])
        self.assertEqual(services["postgres"]["run_as"], "1000:1000")
        for service in ("douyin", "worker"):
            self.assertEqual(services[service]["run_as"], "10001:10001")
        self.assertEqual({image["service"] for image in self.action["images"]}, set(services))
        self.assertEqual(
            services["redis"]["command"],
            "redis-server --appendonly yes --requirepass '{{ .U.redis_password }}'",
        )

    def test_download_service_is_private_and_writes_to_shared_media(self):
        services = self.manifest["services"]
        downloader = services["downloader"]
        media = "/lzcapp/var/douyin/media:/var/lib/dtk/media"
        shared_token = 'DTK_DOWNLOADER_TOKEN={{ stable_secret "media_downloader" }}'
        for client in ("douyin", "worker"):
            self.assertIn("DTK_DOWNLOADER_URL=http://downloader:9100", services[client]["environment"])
            self.assertIn(shared_token, services[client]["environment"])
            self.assertIn(media, services[client]["binds"])
        self.assertEqual(downloader["binds"], [media])
        self.assertEqual(downloader["run_as"], "10001:10001")
        self.assertEqual(set(downloader["environment"]), {
            shared_token, "DTK_DOWNLOADER_BIND=0.0.0.0:9100", "DTK_DOWNLOADER_ROOT=/var/lib/dtk/media",
        })
        self.assertEqual(downloader["healthcheck"]["test"], ["CMD", "/usr/local/bin/downloader", "healthcheck"])
        self.assertEqual(self.manifest["application"]["routes"], ["/=http://douyin:8000"])
        self.assertTrue(downloader["image"].startswith("registry.lazycat.cloud/"))
        image = next(i for i in self.action["images"] if i["service"] == "downloader")
        self.assertEqual(image["source"], "docker.io/evil0ctal/douyin_tiktok_download_api-downloader:{source_version}")
        self.assertEqual(image["delivery"]["mode"], "lazycat")

    def test_api_starts_only_after_successful_migration(self):
        build = yaml.safe_load((ROOT / "lzc-build.yml").read_text())
        script = ROOT / build["contentdir"] / "start-api.sh"
        with tempfile.TemporaryDirectory() as tmp:
            stub = pathlib.Path(tmp) / "dtk-entrypoint"
            stub.write_text('#!/bin/sh\necho "$1"\nif [ "$1" = migrate ]; then exit "$MIGRATION_RC"; fi\n')
            stub.chmod(0o755)
            for rc, expected in [(0, ["migrate", "api"]), (7, ["migrate"])]:
                with self.subTest(rc=rc):
                    env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"], MIGRATION_RC=str(rc))
                    result = subprocess.run(["sh", script], env=env, capture_output=True, text=True)
                    self.assertEqual(result.returncode, rc)
                    self.assertEqual(result.stdout.splitlines(), expected)

    def test_install_secrets_are_parameterized(self):
        params = {item["id"] for item in yaml.safe_load((ROOT / "lzc-deploy-params.yml").read_text())["params"]}
        self.assertEqual(params, {"secret_key", "postgres_password", "redis_password"})
        app_env = "\n".join(self.manifest["services"]["douyin"]["environment"])
        self.assertIn("DTK_SECRET_KEY={{ .U.secret_key }}", app_env)
        self.assertIn("DTK_DATABASE_URL=postgresql+asyncpg://dtk:{{ .U.postgres_password }}@postgres:5432/dtk", app_env)
        self.assertIn("DTK_REDIS_URL=redis://:{{ .U.redis_password }}@redis:6379/0", app_env)

    def test_icon_is_square_and_public_api_path_is_narrow(self):
        with Image.open(ROOT / "icon.png") as image:
            self.assertEqual(image.size, (512, 512))
        self.assertEqual(self.manifest["application"]["public_path"], ["/api", "/mcp"])


if __name__ == "__main__":
    unittest.main()
