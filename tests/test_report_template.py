"""Regression checks for standalone family reports."""

import base64
import hashlib
import re
import unittest
from pathlib import Path


TEMPLATE = (Path(__file__).resolve().parents[1] / "assets" / "report.template.html").read_text(encoding="utf-8")


class ReportTemplateFeatures(unittest.TestCase):
    def test_long_status_cannot_squeeze_years_into_another_column(self):
        # The fork keeps years and status on one line while both fit, so the card is a wrapping flex row.
        for selector, expected in (
            ("person-card", "flex-wrap:wrap"),
            ("person-years", "flex:1110rem"),
            ("person-status", "flex:01auto"),
        ):
            with self.subTest(selector=selector):
                rule = re.search(r"^\." + selector + r"\s*\{([^}]+)\}", TEMPLATE, re.M)
                self.assertIsNotNone(rule)
                declarations = re.sub(r"\s+", "", rule.group(1)).split(";")
                self.assertIn(expected, declarations)
                self.assertIn("min-width:0", declarations)

    def test_report_images_stay_offline(self):
        policy = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)"', TEMPLATE)
        self.assertIsNotNone(policy)
        self.assertIn("img-src file: data:", [rule.strip() for rule in policy.group(1).split(";")])

    def test_content_policy_allows_exactly_this_script(self):
        # A browser hashes the script with LF line ends; an edited script with the old hash never runs.
        script = TEMPLATE.split('<script id="family-explorer">', 1)[1].split("</script>", 1)[0]
        digest = base64.b64encode(hashlib.sha256(script.encode("utf-8")).digest()).decode()
        self.assertTrue(f"script-src 'sha256-{digest}'" in TEMPLATE, digest)

    def test_explorer_reads_the_cards_of_every_tree(self):
        # The fork's line pages have trees of their own; their people join the explorer through data-via.
        self.assertTrue('document.querySelectorAll(".family-tree .person-card[id]")' in TEMPLATE)
        # No other tree is read: a card with an id in a sketch elsewhere would remove the explorer.
        self.assertTrue('.filter(card => figure.contains(card) || card.closest(".line-tree"))' in TEMPLATE)
        self.assertFalse("показывает только древо шапки" in TEMPLATE)

    def test_sidebar_history_labels_and_reset(self):
        for label in ("back", "forward"):
            self.assertRegex(TEMPLATE, rf'data-history-{label}="[^&<>"]+"')
            self.assertIn("labels.history" + label.title(), TEMPLATE)
        close = TEMPLATE.split('drawer.addEventListener("close"', 1)[1].split("});", 1)[0]
        self.assertIn("profileHistory = []", close)
        self.assertIn("setActive(null)", close)
        self.assertIn("profileHistory.slice(0, profileIndex + 1)", TEMPLATE)

    def test_generation_ruler_uses_only_explicit_birth_years(self):
        span = TEMPLATE.split("function yearSpanParts(", 1)[1].split("\n  }", 1)[0]
        self.assertIn("p.born", span)
        self.assertIn('return ["?"]', span)
        self.assertNotRegex(span, r"(?<!\.)\.(?:name|years|died|events)\b")
        self.assertIn("yearSpanParts(allNodes.filter(p => p.level === level))", TEMPLATE)
        self.assertIn("labels.birthYears", TEMPLATE)

    def test_wheel_zoom_releases_page_at_both_limits(self):
        wheel = TEMPLATE.split('viewport.addEventListener("wheel"', 1)[1].split("passive:false", 1)[0]
        self.assertIn("e.preventDefault()", wheel)
        guard = wheel.split("e.preventDefault()", 1)[0]
        for condition in ("zoom <= 1 && e.deltaY > 0", "zoom >= 8 && e.deltaY < 0",
                          "e.ctrlKey", "e.metaKey", "e.shiftKey"):
            with self.subTest(condition=condition):
                self.assertIn("return;", guard.split(condition, 1)[1])
