"""PDF preflight accepts ordinary report prose and still rejects broken/active HTML."""

from __future__ import annotations

import base64
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.build_pdf import check_html, find_chrome, inspect_html, static_report

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "build_pdf.py"
PROSE = (
    "The hypothesis remains unresolved. The birth date is corroborated by a "
    "single-source extract, while another account is contradicted. "
    "Archive call number A-1234; citation C-0002; IG-family; artifact_id."
)


class PdfPreflight(unittest.TestCase):
    def test_english_prose_and_identifiers_are_allowed(self):
        problems, missing = inspect_html(f"<p>{PROSE}</p>", Path("report.html"))
        self.assertEqual((problems, missing), ([], []))

    def test_unfilled_placeholders_are_rejected(self):
        for source in ("<p><Name></p>", "<p><ФИО></p>", "<p>&lt;" + "x" * 400 + "&gt;</p>",
                       "<title>&lt;Report title&gt;</title>"):
            with self.subTest(source=source[:30]):
                problems, _ = inspect_html(source, Path("report.html"))
                self.assertTrue(problems)

    def test_active_html_and_unavailable_images_are_rejected(self):
        for source in (
            "<script>alert(1)</script>",
            '<a href="javascript:alert(1)">source</a>',
            '<img src="https://example.org/photo.jpg">',
            '<img src="missing-photo.jpg">',
        ):
            with self.subTest(source=source):
                problems, missing = inspect_html(source, Path("report.html"))
                self.assertTrue(problems or missing)

    def test_only_the_bundled_viewer_is_removed_before_printing(self):
        template = (SCRIPT.parent.parent / "assets" / "report.template.html").read_text(encoding="utf-8")
        start = template.index('<script id="family-explorer">')
        viewer = template[start:template.index("</script>", start) + len("</script>")]
        # A stale content policy silently disables the interactive report.
        script = viewer.split(">", 1)[1].split("</script>", 1)[0]
        digest = base64.b64encode(hashlib.sha256(script.encode("utf-8")).digest()).decode("ascii")
        self.assertIn(f"script-src 'sha256-{digest}'", template)
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "report.html"
            prose = f"<p>{PROSE}</p>"
            report.write_text(prose + viewer, encoding="utf-8")
            self.assertEqual(static_report(report), prose)
            self.assertEqual(check_html(report), ([], []))
            for active in (viewer.replace("</script>", "extra()</script>"), viewer + viewer,
                           viewer + "<script>extra()</script>", viewer + '<img src="https://example.org/a">'):
                with self.subTest(suffix=active[-45:]):
                    report.write_text(prose + active, encoding="utf-8")
                    self.assertTrue(any(check_html(report)))

    def test_cli_accepts_report_and_legacy_flag_without_safety_bypass(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / "report.html"
            for extra in ([], ["--allow-service-ids"]):
                report.write_text(f"<p>{PROSE}</p>", encoding="utf-8")
                command = [sys.executable, str(SCRIPT), "--html", str(report), "--check-only", *extra]
                self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
                report.write_text("<script>forbidden()</script>", encoding="utf-8")
                self.assertEqual(subprocess.run(command, capture_output=True).returncode, 1)

    @unittest.skipUnless(find_chrome(None), "headless Chrome/Edge not installed")
    def test_png_dir_renders_pages_including_windows_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            report = root / "report.html"
            out_pdf = root / "report.pdf"
            png_dir = root / "pages"
            report.write_text(f"<!doctype html><html><body><p>{PROSE}</p></body></html>", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--html", str(report), "--out", str(out_pdf), "--png-dir", str(png_dir)],
                capture_output=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(out_pdf.is_file())
            if sys.platform == "win32":
                page1 = png_dir / "page1.png"
                self.assertTrue(page1.is_file(), proc.stdout)
                self.assertTrue(page1.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))


if __name__ == "__main__":
    unittest.main()
