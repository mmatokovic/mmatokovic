from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from PIL import Image

from capture import SIZE, materially_changed


def webp(color, size=SIZE):
    data = BytesIO()
    Image.new("RGB", size, color).save(data, format="WEBP")
    return data.getvalue()


class PreviewChangeTest(TestCase):
    def test_initial_preview_is_changed(self):
        with TemporaryDirectory() as directory:
            self.assertTrue(materially_changed(Path(directory) / "preview.webp", webp("white")))

    def test_unchanged_preview_is_retained(self):
        with TemporaryDirectory() as directory:
            preview = Path(directory) / "preview.webp"
            preview.write_bytes(webp("white"))
            self.assertFalse(materially_changed(preview, webp("white")))
            self.assertFalse(materially_changed(preview, webp((254, 254, 254))))

    def test_material_change_replaces_preview(self):
        with TemporaryDirectory() as directory:
            preview = Path(directory) / "preview.webp"
            preview.write_bytes(webp("white"))
            self.assertTrue(materially_changed(preview, webp("black")))
            self.assertTrue(materially_changed(preview, webp("white", (480, 300))))
