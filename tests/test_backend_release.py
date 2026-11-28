import hashlib
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from deploy import backend_release as release


def archive(commit, filename="admin_api.py"):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w:gz") as bundle:
        content = b"# api\n"
        member = tarfile.TarInfo(f"pensioen-{commit}/backend/{filename}")
        member.size = len(content)
        bundle.addfile(member, io.BytesIO(content))
    return stream.getvalue()


class BackendReleaseTests(unittest.TestCase):
    def test_rollback_restores_and_rechecks_old_override(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            override = root / "backend.conf"
            prior = b"[Service]\nEnvironment=PENSIOEN_BACKEND_COMMIT=" + b"b" * 40 + b"\n"
            override.write_bytes(prior)
            commit = "a" * 40
            data = archive(commit)
            value = {"commit": commit, "sha256": hashlib.sha256(data).hexdigest()}
            with patch.multiple(release, ROOT=root, OVERRIDE=override,
                                PENDING=root / "previous", FAILED=root / "failed"), \
                 patch.object(release, "fetch", return_value=data), \
                 patch.object(release, "systemctl", return_value=SimpleNamespace(stdout="pensioen-deploy")), \
                 patch.object(release, "restart", side_effect=[RuntimeError("unhealthy"), None]) as restart:
                with self.assertRaisesRegex(RuntimeError, "unhealthy"):
                    release.publish(value)
                self.assertEqual(override.read_bytes(), prior)
                self.assertFalse(release.PENDING.exists())
                self.assertEqual(restart.call_count, 2)
                release.publish(value)
                self.assertEqual(restart.call_count, 2)

    def test_archive_rejects_traversal(self):
        with tempfile.TemporaryDirectory() as directory:
            commit = "a" * 40
            with self.assertRaisesRegex(ValueError, "bestandspad"):
                release.stage_release(archive(commit, "../admin_api.py"), Path(directory), commit)

    def test_valid_archive_is_staged(self):
        with tempfile.TemporaryDirectory() as directory:
            commit = "a" * 40
            release.stage_release(archive(commit), Path(directory), commit)
            self.assertEqual((Path(directory) / "backend/admin_api.py").read_bytes(), b"# api\n")
