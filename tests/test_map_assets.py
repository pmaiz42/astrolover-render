from hashlib import sha256
from unittest import TestCase
from unittest.mock import patch

from app import app


class MapAssetsTests(TestCase):
    def test_page_loads_immutable_versioned_leaflet_locally(self):
        with app.test_client() as client:
            html = client.get("/").get_data(as_text=True)
            self.assertNotIn("unpkg.com", html)
            self.assertIn('data-tile-url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"', html)
            root = "/static/vendor/leaflet-1.9.4/"
            hashes = {
                "leaflet.js": "db49d009c841f5ca34a888c96511ae936fd9f5533e90d8b2c4d57596f4e5641a",
                "leaflet.css": "a7837102824184820dfa198d1ebcd109ff6d0ff9a2672a074b9a1b4d147d04c6",
                "images/marker-icon.png": "574c3a5cca85f4114085b6841596d62f00d7c892c7b03f28cbfa301deb1dc437",
                "images/marker-icon-2x.png": "00179c4c1ee830d3a108412ae0d294f55776cfeb085c60129a39aa6fc4ae2528",
                "images/marker-shadow.png": "264f5c640339f042dd729062cfc04c17f8ea0f29882b538e3848ed8f10edb4da",
                "images/layers.png": "1dbbe9d028e292f36fcba8f8b3a28d5e8932754fc2215b9ac69e4cdecf5107c6",
                "images/layers-2x.png": "066daca850d8ffbef007af00b06eac0015728dee279c51f3cb6c716df7c42edf",
                "LICENSE": "53e8dc25862014e4324741ca18fbe3611e11d42ef69f59f86ea8c5389647d4cb",
            }
            for name, digest in hashes.items():
                with self.subTest(name=name), client.get(root + name) as response:
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(sha256(response.data).hexdigest(), digest)
                    self.assertEqual(response.headers["Cache-Control"], "public, max-age=31536000, immutable")
                if name.endswith((".css", ".js")):
                    self.assertIn(root + name, html)
            with client.get(root + "leaflet.css") as css:
                tag = css.headers["ETag"]
            with client.get(root + "leaflet.css", headers={"If-None-Match": tag}) as cached:
                self.assertEqual(cached.status_code, 304)
                self.assertIn("immutable", cached.headers["Cache-Control"])
            with client.get("/static/app.js") as javascript:
                self.assertNotIn("immutable", javascript.headers.get("Cache-Control", ""))

    def test_tile_template_can_be_configured_without_changing_application_code(self):
        with app.test_client() as client:
            with patch.dict("os.environ", {"MAP_TILE_URL": "https://maps.example.test/{z}/{x}/{y}.png"}):
                self.assertIn(b"https://maps.example.test/{z}/{x}/{y}.png", client.get("/").data)
            with patch.dict("os.environ", {"MAP_TILE_URL": "http://maps.example.test/{z}/{x}/{y}.png"}):
                self.assertIn(b"https://tile.openstreetmap.org/{z}/{x}/{y}.png", client.get("/").data)
