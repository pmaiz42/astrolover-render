from pathlib import Path
import unittest
import json
import shutil
import subprocess


ROOT = Path(__file__).parents[1]


class InterfacePhotoTests(unittest.TestCase):
    def test_single_solar_source(self):
        css = (ROOT / "static/styles.css").read_text()
        self.assertEqual(css.count("solar-eclipse.jpg"), 1)
        self.assertEqual(css.count("moon-mountains.jpg"), 1)
        self.assertIn("--dashboard-background: #203c4d;", css)

    @unittest.skipUnless(shutil.which("convert"), "ImageMagick requis pour les captures")
    def test_firefox_gap_pixels(self):
        folder = Path("/tmp/astrolover-responsive-surface")
        report = folder / "mesures.json"
        if not report.exists():
            self.skipTest("Exécuter check_firefox_layout.py --desktop-fit")
        for m in json.loads(report.read_text())["measurements"]:
            if not isinstance(m["stage"], int):
                continue
            png = folder / f"open_meteo-court-{m['stage']:02}-ouvert.png"
            pixels = subprocess.check_output(["convert", str(png), "-depth", "8", "rgb:-"])
            w, h = m["innerWidth"], m["innerHeight"]
            points = [(0, 0), (16, 16), (w-16, h-16)]
            footer = m["fixedRects"][".panel-footer"][0]
            points.append((w//2, round(footer[1]+3)))
            points.extend((w//2, y) for y in range(round(m["top"][0][1]), int(footer[1])-1))
            for box in [m["top"][0], m["skyCards"][0]]:
                x, y, width, height = box
                points.extend((round(x+width+6), row) for row in range(round(y), round(y+height)))
            for box in [m["top"][2], m["skyCards"][0], m["weather"], m["map"]]:
                x, y, width, height = box
                points.extend((col, round(y-6)) for col in range(round(x), round(x+width)))
            for x, y in points:
                offset = (y*w+x)*3
                self.assertEqual(pixels[offset:offset+3].hex(), "203c4d", (w, x, y))

    def test_photos_are_named_and_available(self):
        self.assertTrue((ROOT / "static/images/solar-eclipse.jpg").is_file())
        self.assertTrue((ROOT / "static/images/moon-mountains.jpg").is_file())

    def test_forecast_is_permanently_visible(self):
        template = (ROOT / "templates/index.html").read_text(encoding="utf-8")
        self.assertIn('<section class="forecast-section"', template)
        self.assertNotIn("<details class=\"forecast-section\"", template)
        self.assertNotIn("<summary class=\"forecast-toggle\"", template)


if __name__ == "__main__":
    unittest.main()
