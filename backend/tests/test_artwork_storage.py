import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SECRET_KEY", "test-secret")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://test:test@localhost/test")

from routers import media


class ArtworkStorageTests(unittest.TestCase):
    def test_detects_supported_image_signatures(self):
        self.assertEqual(media._detect_artwork_extension(b"\xff\xd8\xffjpeg"), "jpg")
        self.assertEqual(media._detect_artwork_extension(b"\x89PNG\r\n\x1a\nrest"), "png")
        self.assertEqual(media._detect_artwork_extension(b"RIFFxxxxWEBPrest"), "webp")
        self.assertIsNone(media._detect_artwork_extension(b"not an image"))

    def test_store_artwork_writes_to_persistent_data_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            with patch.object(media.settings, "data_dir", root):
                path = media._store_artwork(b"\x89PNG\r\n\x1a\nimage-data", "series-123")

            self.assertTrue(path.startswith("/media/artwork/series-123-"))
            filename = path.rsplit("/", 1)[1]
            stored = root / "artwork" / filename
            self.assertTrue(stored.is_file())
            self.assertEqual(stored.read_bytes(), b"\x89PNG\r\n\x1a\nimage-data")
            self.assertFalse(any(p.name.endswith(".tmp") for p in (root / "artwork").iterdir()))

    def test_rejects_non_image_data(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(media.settings, "data_dir", Path(temp_dir)):
                with self.assertRaises(ValueError):
                    media._store_artwork(b"not an image", "movie-123")


if __name__ == "__main__":
    unittest.main()
