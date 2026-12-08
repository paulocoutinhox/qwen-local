import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import downloader, model_store
from app.json_store import write_json
from app.settings import Settings


class ModelStoreTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        root_patch = patch.object(model_store, "ROOT", root)
        root_patch.start()
        self.addCleanup(root_patch.stop)
        runtime_patch = patch("app.project_lock.RUNTIME", root / ".runtime")
        runtime_patch.start()
        self.addCleanup(runtime_patch.stop)
        self.settings = Settings()
        self.directory = model_store.model_dir(self.settings)
        self.directory.mkdir(parents=True)
        self.names = model_store.shard_names(self.settings)
        self.content = b"GGUFtest"
        files = {name: {"size": len(self.content), "sha256": hashlib.sha256(self.content).hexdigest()} for name in self.names}
        self.manifest = {"repo": model_store.REPO, "quant": self.settings.quant, "revision": "a" * 40, "files": files}
        write_json(self.directory / "manifest.json", self.manifest)

    def test_integrity(self):
        for name in self.names:
            (self.directory / name).write_bytes(self.content)

        self.assertEqual(len(model_store.model_files(self.settings, deep=True)), 2)
        (self.directory / self.names[0]).write_bytes(b"GGUFfail")
        with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
            model_store.model_files(self.settings, deep=True)

    def test_reject_unexpected_manifest_paths(self):
        self.manifest["files"]["../escape.gguf"] = self.manifest["files"][self.names[0]]
        write_json(self.directory / "manifest.json", self.manifest)
        with self.assertRaisesRegex(ValueError, "Unexpected shard names"):
            model_store.load_manifest(self.settings)

    def test_reuse_without_network(self):
        for name in self.names:
            (self.directory / name).write_bytes(self.content)

        with patch.object(downloader, "fetch_manifest") as fetch, patch.object(downloader.subprocess, "run") as run:
            downloader.download(self.settings)
            fetch.assert_not_called()
            run.assert_not_called()

    def test_completed_partial_is_promoted(self):
        for name in self.names:
            (self.directory / f"{name}.part").write_bytes(self.content)

        with patch.object(downloader.subprocess, "run") as run:
            downloader.download(self.settings)
            run.assert_not_called()

        self.assertEqual(len(model_store.model_files(self.settings, deep=True)), 2)
        self.assertFalse(list(self.directory.glob("*.part")))

    def test_invalid_partial_is_not_promoted(self):
        for name in self.names:
            (self.directory / f"{name}.part").write_bytes(b"GGUFfail")

        with self.assertRaisesRegex(ValueError, "Invalid download"):
            downloader.download(self.settings)

        self.assertFalse((self.directory / self.names[0]).exists())

    def test_non_gguf_partial_is_not_published_even_with_matching_checksum(self):
        content = b"NOTGtest"
        for name in self.names:
            self.manifest["files"][name] = {"size": len(content), "sha256": hashlib.sha256(content).hexdigest()}
            (self.directory / f"{name}.part").write_bytes(content)

        write_json(self.directory / "manifest.json", self.manifest)
        with self.assertRaisesRegex(ValueError, "Invalid GGUF header"):
            downloader.download(self.settings)

        self.assertFalse((self.directory / self.names[0]).exists())
        self.assertTrue((self.directory / f"{self.names[0]}.part").exists())
