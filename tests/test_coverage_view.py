"""Check selection and boundaries on a realistic interrupted research log."""
import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts import coverage_view

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "coverage_view.py"
FIELDS = ["search_id", "target_person_ids", "research_goal", "query", "source_or_domain", "filters",
          "result_status", "artifact_ids", "blocker", "next_step", "extra"]


class CoverageViewTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "search-log.csv"

    def write(self, rows):
        with self.path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)

    def run_view(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), str(self.path), *args],
                              capture_output=True, text=True, encoding="utf-8")

    def test_partial_catalog_blocked_and_unassigned_stay_distinct(self):
        self.write([
            {"search_id": "S-1", "target_person_ids": "P-1; P-2", "source_or_domain": "archive catalog",
             "query": "1888", "result_status": "found", "next_step": "find scans"},
            {"search_id": "S-2", "target_person_ids": "P-1", "source_or_domain": "transcription",
             "query": "1888", "filters": "surname only; incomplete index", "result_status": "not-found"},
            {"search_id": "S-3", "target_person_ids": "P-1", "source_or_domain": "alternate copy",
             "result_status": "blocked", "blocker": "login", "extra": "1888 page not read"},
            {"search_id": "S-4", "source_or_domain": "notes", "query": "1888", "next_step": "identify target"},
            {"search_id": "S-5", "target_person_ids": "P-10", "query": "1888"},
        ])
        before = self.path.read_bytes()
        run = self.run_view("--person", "P-1")
        self.assertEqual(run.returncode, 0, run.stderr)
        view = json.loads(run.stdout)
        self.assertEqual([x["row"]["search_id"] for x in view["selected"]], ["S-1", "S-2", "S-3"])
        self.assertEqual(view["selected"][1]["row"]["filters"], "surname only; incomplete index")
        self.assertEqual(view["selected"][2]["row"]["extra"], "1888 page not read")
        self.assertEqual(view["unassigned"][0]["row"]["search_id"], "S-4")
        self.assertEqual(view["inputs"][0]["excluded_other_person"], 1)
        self.assertEqual(self.path.read_bytes(), before)
        narrowed = json.loads(self.run_view("--person", "P-1", "--term", "alternate", "--term", "notes").stdout)
        self.assertEqual([x["row"]["search_id"] for x in narrowed["selected"]], ["S-3"])
        self.assertEqual(narrowed["unassigned"][0]["row"]["search_id"], "S-4")
        self.assertEqual([x["row"]["search_id"] for x in narrowed["context"]], ["S-1", "S-2"])

    def test_short_old_log_preserves_missing_columns_and_unknown_targets(self):
        with self.path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["search_id", "target_person_ids", "query", "result_status"])
            writer.writeheader()
            writer.writerow({"search_id": "S-1", "target_person_ids": "P-1", "query": "old index", "result_status": "not-found"})
        run = self.run_view("--person", "P-1")
        self.assertEqual(run.returncode, 0, run.stderr)
        view = json.loads(run.stdout)
        self.assertIn("filters", view["inputs"][0]["missing_columns"])
        self.assertNotIn("filters", view["selected"][0]["row"])
        self.path.write_text("search_id,query\nS-1,old record\n", encoding="utf-8")
        view = json.loads(self.run_view("--person", "P-1").stdout)
        self.assertIn("target_person_ids", view["inputs"][0]["missing_columns"])
        self.assertEqual(view["selected"], [])
        self.assertEqual(view["unassigned"][0]["row"]["search_id"], "S-1")

    def test_time_filter_retains_corrections_and_other_person_mentions(self):
        self.write([
            {"search_id": "S-1", "target_person_ids": "P-1", "query": "catalog 1887–1889"},
            {"search_id": "S-2", "target_person_ids": "P-1", "query": "1888 indexed names"},
            {"search_id": "S-3", "target_person_ids": "P-1", "query": "correction to S-2"},
            {"search_id": "S-4", "target_person_ids": "P-2", "query": "P-1 is named as parent"},
            {"search_id": "S-5", "target_person_ids": "P-2", "query": "P-10 and other family"},
            {"search_id": "S-6", "target_person_ids": "P-3", "query": "1888 alternate parish"},
            {"search_id": "S-7", "query": "untargeted correction"},
        ])
        view = json.loads(self.run_view("--person", "P-1", "--term", "1888").stdout)
        self.assertEqual([x["row"]["search_id"] for x in view["selected"]], ["S-2"])
        self.assertEqual([x["row"]["search_id"] for x in view["context"]], ["S-1", "S-3"])
        self.assertEqual([x["row"]["search_id"] for x in view["related"]], ["S-4", "S-6"])
        self.assertEqual(view["related"][0]["match_reasons"], ["person_id_in_text"])
        self.assertEqual(view["related"][1]["match_reasons"], ["term"])
        self.assertEqual([x["row"]["search_id"] for x in view["unassigned"]], ["S-7"])
        self.assertEqual(view["inputs"][0]["excluded_other_person"], 1)

    def test_separate_cases_allow_duplicate_ids_but_not_duplicate_within_a_log(self):
        self.write([{"search_id": "S-1", "target_person_ids": "P-1", "query": "case one"}])
        second = Path(self.temp.name) / "other.csv"
        with second.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerow({"search_id": "S-1", "target_person_ids": "P-1", "query": "case two"})
        args = [sys.executable, str(SCRIPT), str(self.path), str(second), "--person", "P-1"]
        self.assertNotEqual(subprocess.run(args, capture_output=True).returncode, 0)
        run = subprocess.run(args + ["--separate-cases"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        view = json.loads(run.stdout)
        self.assertEqual([x["row"]["query"] for x in view["selected"]], ["case one", "case two"])
        self.assertNotEqual(view["selected"][0]["log"], view["selected"][1]["log"])
        self.write([{"search_id": "S-1"}, {"search_id": "S-1"}])
        self.assertNotEqual(self.run_view("--person", "P-1", "--separate-cases").returncode, 0)

    def test_rejects_malformed_and_duplicate_rows_without_partial_output(self):
        self.write([{"search_id": "S-1"}, {"search_id": "S-1"}])
        run = self.run_view("--person", "P-1")
        self.assertNotEqual(run.returncode, 0)
        self.assertEqual(run.stdout, "")
        self.assertIn("duplicate", run.stderr)
        self.path.write_text(",".join(FIELDS) + "\nshort,row\n", encoding="utf-8")
        self.assertNotEqual(self.run_view("--term", "row").returncode, 0)

    def test_multiple_logs_unicode_multiline_and_search_alternatives(self):
        self.write([{"search_id": "S-1", "target_person_ids": "P-1", "query": "Коваленко\nЛевчук"}])
        second = Path(self.temp.name) / "second.csv"
        with second.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerow({"search_id": "S-2", "target_person_ids": "P-1, P-2", "query": "Ясное"})
        run = subprocess.run([sys.executable, str(SCRIPT), str(self.path), str(second),
                              "--person", "P-1", "--term", "левчук", "--term", "ясное"],
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        view = json.loads(run.stdout)
        self.assertEqual([x["row"]["search_id"] for x in view["selected"]], ["S-1", "S-2"])
        self.assertEqual(view["selected"][0]["ending_line"], 3)
        self.assertEqual(len(view["inputs"]), 2)

    def test_exact_reference_distinguishes_longer_call_numbers(self):
        self.write([
            {"search_id": "S-1", "source_or_domain": "Archive (Ф.12/3/1)."},
            {"search_id": "S-2", "query": "Ф.12/3/10, Ф.12/3/1а, Ф.12/3/1/2"},
            {"search_id": "S-3", "query": "АФ.12/3/1, Ф.12/3/1.2, Ф.12/3/1-2, Ф.12/3/1‑а, Ф.12/3/1–2"},
            {"search_id": "S-4", "query": "ф.12/3/1, reverse"},
            {"search_id": "S-5", "query": "ФX12/3/1"},
        ])
        broad = json.loads(self.run_view("--term", "Ф.12/3/1").stdout)
        self.assertEqual([x["row"]["search_id"] for x in broad["selected"]], ["S-1", "S-2", "S-3", "S-4"])
        run = self.run_view("--exact-reference", "Ф.12/3/1")
        self.assertEqual(run.returncode, 0, run.stderr)
        view = json.loads(run.stdout)
        self.assertTrue(view["selection"]["exact_references"])
        self.assertEqual([x["row"]["search_id"] for x in view["selected"]], ["S-1", "S-4"])
        self.assertEqual(view["inputs"][0]["excluded_terms"], 3)

    def test_exact_reference_keeps_person_context_and_alternate_citations(self):
        self.write([
            {"search_id": "S-1", "target_person_ids": "P-1", "query": "F-7/1/12"},
            {"search_id": "S-2", "target_person_ids": "P-1", "query": "F-7/1/1"},
            {"search_id": "S-3", "target_person_ids": "P-2", "filters": "Ф-7/1/1"},
            {"search_id": "S-4", "query": "F-7/1/1a"},
        ])
        run = self.run_view("--person", "P-1", "--exact-reference", "F-7/1/1", "--exact-reference", "Ф-7/1/1")
        self.assertEqual(run.returncode, 0, run.stderr)
        view = json.loads(run.stdout)
        self.assertEqual([x["row"]["search_id"] for x in view["selected"]], ["S-2"])
        self.assertEqual([x["row"]["search_id"] for x in view["context"]], ["S-1"])
        self.assertEqual([x["row"]["search_id"] for x in view["related"]], ["S-3"])
        self.assertFalse(view["unassigned"][0]["matches_terms"])

    def test_legacy_pipe_encodes_json_as_utf8(self):
        self.write([{"search_id": "S-1", "query": "Київ 1887–1889"}])
        run = subprocess.run([sys.executable, str(SCRIPT), str(self.path), "--term", "1887"],
                             capture_output=True, env=dict(os.environ, PYTHONIOENCODING="cp1252"))
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout.decode("utf-8"))["selected"][0]["row"]["query"], "Київ 1887–1889")

    def test_malformed_header_or_empty_selection_rejected(self):
        self.path.write_text("search_id,search_id\n1,2\n", encoding="utf-8")
        run = self.run_view("--person", "P-1")
        self.assertNotEqual(run.returncode, 0)
        self.assertEqual(run.stdout, "")
        self.write([{"search_id": "S-1"}])
        self.assertNotEqual(self.run_view().returncode, 0)
        self.assertNotEqual(self.run_view("--term", " ").returncode, 0)
        self.assertNotEqual(self.run_view("--exact-reference", " ").returncode, 0)
        self.assertNotEqual(self.run_view("--term", "x", "--exact-reference", "y").returncode, 0)
        self.path.write_bytes(self.path.read_bytes() + b"\x00")
        self.assertNotEqual(self.run_view("--person", "P-1").returncode, 0)

    def test_id_separator_rules_match_case_registers(self):
        self.write([{"search_id": "S-1", "target_person_ids": "P-1|P-2"},
                    {"search_id": "S-2", "target_person_ids": "P-1; P-2"}])
        view = json.loads(self.run_view("--person", "P-1").stdout)
        self.assertEqual([x["row"]["search_id"] for x in view["selected"]], ["S-2"])

    def test_resumption_fixture_keeps_actual_scopes_and_unassigned(self):
        fixture = SCRIPT.parent.parent / "evals" / "behavior" / "coverage-resumption" / "case" / "search-log.csv"
        run = subprocess.run([sys.executable, str(SCRIPT), str(fixture), "--person", "P-1"],
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        view = json.loads(run.stdout)
        rows = {item["row"]["search_id"]: item["row"] for item in view["selected"]}
        self.assertEqual(set(rows), {"S-1", "S-2", "S-3", "S-4"})
        self.assertEqual(rows["S-1"]["source_or_domain"], "archive catalog")
        self.assertIn("incompleteness unknown", rows["S-2"]["filters"])
        self.assertIn("frame 25 missing", rows["S-3"]["filters"])
        self.assertEqual(rows["S-4"]["result_status"], "blocked")
        self.assertEqual([x["row"]["search_id"] for x in view["unassigned"]], ["S-5"])

    def test_critic_summarizes_channels_controls_blockers_and_variants(self):
        self.write([
            {"search_id": "S-1", "target_person_ids": "P-1", "source_or_domain": "periodika.lv",
             "query": "Ковалёв Иван", "result_status": "not-found"},
            {"search_id": "S-2", "target_person_ids": "P-2", "source_or_domain": "periodika.lv",
             "query": "контрольный запрос Ozols", "result_status": "found", "artifact_ids": "A-1"},
            {"search_id": "S-3", "target_person_ids": "P-1", "source_or_domain": "cemety.lv",
             "query": "Ковалёв", "result_status": "not-found"},
            {"search_id": "S-4", "target_person_ids": "P-1", "source_or_domain": "pamyat-naroda.ru",
             "query": "Ковалёв", "result_status": "blocked", "blocker": "captcha"},
            {"search_id": "S-5", "target_person_ids": "P-1", "source_or_domain": "yandex.ru/archive",
             "query": "Ковалёв", "result_status": "found"},
            {"search_id": "S-6", "target_person_ids": "P-1", "source_or_domain": "custom-local-museum.example",
             "query": "Ковалёв", "result_status": "found"},
        ])
        reg = Path(self.temp.name) / "person-register.csv"
        with reg.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=[
                "person_id", "preferred_label", "names_as_written", "normalized_name_variants"
            ])
            writer.writeheader()
            writer.writerow({
                "person_id": "P-1",
                "preferred_label": "Ковалёв Иван (1890–1942)",
                "names_as_written": "Kovaļovs Ivans [A-0003]",
                "normalized_name_variants": "Ковалёв; Kovaļovs",
            })
        run = self.run_view("--person", "P-1", "--critic", "--person-register", str(reg))
        self.assertEqual(run.returncode, 0, run.stderr)
        critic = json.loads(run.stdout)["critic"]
        self.assertEqual(critic["evaluated_rows"], 5)
        self.assertIn("periodicals_gazettes", critic["channels_checked"])
        self.assertIn("cemeteries", critic["channels_checked"])
        # The only row on pamyat-naroda.ru is blocked: the attempt does not make the channel checked.
        self.assertNotIn("military_repression_evacuation", critic["channels_checked"])
        self.assertIn("military_repression_evacuation", critic["channels_unchecked"])
        self.assertIn("archive_inventories", critic["channels_checked"])
        self.assertNotIn("search_engines", critic["channels_checked"])
        self.assertIn("search_engines", critic["channels_unchecked"])
        self.assertIn("state_corporate_courts", critic["channels_unchecked"])
        self.assertEqual(critic["unclassified_sources"], ["custom-local-museum.example"])
        # S-1 on periodika.lv is backed by positive control S-2 on the same domain; S-3 on cemety.lv is not.
        self.assertEqual([x["search_id"] for x in critic["zero_without_control"]], ["S-3"])
        self.assertEqual([x["search_id"] for x in critic["blocked_or_pending"]], ["S-4"])
        self.assertIn("Ковалёв Иван", critic["variants_searched"])
        # The dates and the artifact ID in the register cells are not name variants.
        self.assertEqual(critic["variants_unsearched"], ["Kovaļovs Ivans", "Kovaļovs"])
        self.assertIn("Ковал", critic["derived_hypotheses_unsearched"])
        self.assertIn("Коваль", critic["derived_hypotheses_unsearched"])
        self.assertIn("Ковалев Иван", critic["derived_hypotheses_unsearched"])

    def test_critic_does_not_hide_zeros_or_invent_channels(self):
        self.write([
            # A failed control and a partial row on the same source are not positive controls.
            {"search_id": "S-1", "target_person_ids": "P-1", "source_or_domain": "cemety.lv",
             "query": "Сергей Майоров", "result_status": "not-found", "artifact_ids": "A-8"},
            {"search_id": "S-2", "target_person_ids": "P-1", "source_or_domain": "cemety.lv",
             "query": "контрольный запрос: Ozols", "result_status": "Not found ", "next_step": "контроль не прошёл"},
            {"search_id": "S-3", "target_person_ids": "P-1", "source_or_domain": "cemety.lv",
             "query": "Майоров", "result_status": "partial", "artifact_ids": "A-9"},
            # Free-text statuses are read by the leading word, or reported as unread.
            {"search_id": "S-4", "target_person_ids": "P-1", "source_or_domain": "periodika.lv",
             "query": "Майоров", "result_status": "0 относящихся"},
            {"search_id": "S-5", "target_person_ids": "P-1", "source_or_domain": "periodika.lv",
             "query": "Майоров", "result_status": "negative-with-control: Ozols найден"},
            {"search_id": "S-6", "target_person_ids": "P-1", "source_or_domain": "Братский городской музей",
             "research_goal": "газеты, кладбище, мать — крестьянка, адресные книги", "query": "Майоров",
             "result_status": "60 записей"},
            {"search_id": "S-7", "target_person_ids": "P-1", "source_or_domain": "web.archive.org",
             "query": "Майоров", "result_status": "source-unavailable"},
            {"search_id": "S-8", "target_person_ids": "P-1", "source_or_domain": "Яндекс Архив",
             "query": "Майоров", "result_status": "found: 2 записи"},
        ])
        reg = Path(self.temp.name) / "person-register.csv"
        reg.write_text("person_id,preferred_label\nP-1,Сергей Майоров\n", encoding="utf-8")
        run = self.run_view("--person", "P-1", "--critic", "--person-register", str(reg))
        self.assertEqual(run.returncode, 0, run.stderr)
        critic = json.loads(run.stdout)["critic"]
        self.assertEqual([x["search_id"] for x in critic["zero_without_control"]], ["S-1", "S-2", "S-4"])
        self.assertEqual(critic["statuses_unrecognized"], [{"search_id": "S-3", "result_status": "partial"},
                                                           {"search_id": "S-6", "result_status": "60 записей"}])
        self.assertEqual([x["search_id"] for x in critic["blocked_or_pending"]], ["S-7"])
        # Channels come from the source, not from words in the goal; «атс» is not found inside «Братский».
        # web.archive.org (S-7) was unavailable, so its channel is not checked.
        self.assertEqual(critic["channels_checked"], ["periodicals_gazettes", "cemeteries", "archive_inventories"])
        self.assertIn("libraries_authority_patents", critic["channels_unchecked"])
        self.assertEqual(critic["unclassified_sources"], ["Братский городской музей"])
        self.assertEqual(critic["channels_named_in_goal_only"], ["directories_phones"])
        self.assertIn("directories_phones", critic["channels_unchecked"])
        self.assertEqual(critic["derived_hypotheses_unsearched"], ["Майор", "Майорь"])

    def test_critic_reads_statuses_controls_and_sources_narrowly(self):
        kinds = {
            "found": "positive", "found: 2 записи": "positive", "Found-partial": "positive", "hits: 14": "positive",
            # A positive word followed by a zero, or glued to an unknown word, is not a hit.
            "found: 0": None, "found 0 записей": None, "found-nothing": None, "Found: ничего по семье": None,
            "hits: 0": None, "hit-limit": None, "matched: none": None,
            "not-found-in-scope": "zero", "Not found ": "zero", "0 относящихся": "zero",
            "negative-with-control": "zero", "no-relevant": "zero",
            "source-unavailable": "blocked", "not-run: нет доступа": "blocked", "blocked: нужен вход": "blocked",
            "partial: полоса не дочитана": None, "completed: 0 results": None, "60 записей": None, "": None,
        }
        for status, kind in kinds.items():
            self.assertEqual(coverage_view.status_kind({"result_status": status}), kind, status)

        hit_on_source = {"periodika.lv"}
        uncontrolled = {
            "not-found": False,  # a hit on the same source is the control
            "0 с контролем": False, "negative-with-control: Ozols найден": False,
            # The status itself says the control is missing, pending or failed: a hit elsewhere does not cover it.
            "0 — недействительно: контроль тоже 0": True, "not-found; повторить с контролем": True,
            "not-found (control failed)": True, "not-found-without-control": True,
        }
        for status, expected in uncontrolled.items():
            row = {"result_status": status, "source_or_domain": "periodika.lv"}
            self.assertEqual(coverage_view.row_is_uncontrolled_zero(row, hit_on_source), expected, status)
        self.assertTrue(coverage_view.row_is_uncontrolled_zero(
            {"result_status": "not-found", "source_or_domain": "cemety.lv"}, hit_on_source))
        # «found: 0» on a source controls nothing there.
        self.assertEqual(coverage_view.controlled_domain_set([
            {"result_status": "found: 0", "source_or_domain": "a.example"},
            {"result_status": "completed", "source_or_domain": "b.example", "artifact_ids": "A-1"},
            {"result_status": "found", "source_or_domain": "C.example "},
        ]), {"c.example"})

        channels = {
            "web.archive.org": ["libraries_authority_patents"],
            "Internet Archive (archive.org)": ["libraries_authority_patents"],
            "Яндекс.Архив": ["archive_inventories"], "Yandex Archive": ["archive_inventories"],
            "yandex.ru": ["search_engines"],
            "Памятная книга Гродненской губернии на 1915 год": ["directories_phones"],
            "Памятную книжку Виленской губ. 1890": ["directories_phones"],
            "справочник АТС": ["directories_phones"],
            "Памятники истории и культуры": [], "ДК Полянка": [], "Братский городской музей": [], "Госгарфонд": [],
            "РГИАДВ": ["archive_inventories"], "ЦГАМО": ["archive_inventories"], "ЦГАСО": ["archive_inventories"],
            "КазНЭБ": ["libraries_authority_patents"], "ГАРФ. Ф. Р-9479": ["archive_inventories"],
        }
        for source, expected in channels.items():
            self.assertEqual(coverage_view.classify_channels({"source_or_domain": source}), expected, source)

    def test_critic_lists_only_open_blocks(self):
        blocked = {
            ("found", "нет"): False, ("not-found", "-"): False, ("not-found", "N/A"): False, ("partial", "none"): False,
            ("found", "captcha after page 2"): False,  # the search ran to a hit
            ("not-found", "captcha after page 2"): True, ("partial", "login"): True,
            ("blocked", ""): True, ("pending", "нет"): True,
        }
        for (status, blocker), expected in blocked.items():
            row = {"result_status": status, "blocker": blocker}
            self.assertEqual(coverage_view.row_is_blocked(row), expected, (status, blocker))

        self.write([
            {"search_id": "S-1", "source_or_domain": "periodika.lv", "query": "Ozols", "result_status": "found",
             "blocker": "нет"},
            # S-2 was carried out later as S-3: same source and query, whatever the case and spacing.
            {"search_id": "S-2", "source_or_domain": "cemety.lv", "query": "Ozols", "result_status": "blocked",
             "blocker": "captcha"},
            {"search_id": "S-3", "source_or_domain": " Cemety.lv", "query": "ozols ", "result_status": "not-found"},
            # Another query, a rerun that was itself cut short and an unread rerun carry nothing out.
            {"search_id": "S-4", "source_or_domain": "cemety.lv", "query": "Ozola", "result_status": "blocked"},
            {"search_id": "S-5", "source_or_domain": "geni.com", "query": "Ozols", "result_status": "pending"},
            {"search_id": "S-6", "source_or_domain": "geni.com", "query": "Ozols", "result_status": "not-found",
             "blocker": "login after page 1"},
            {"search_id": "S-7", "source_or_domain": "rusneb.ru", "query": "Ozols", "result_status": "blocked"},
            {"search_id": "S-8", "source_or_domain": "rusneb.ru", "query": "Ozols", "result_status": "partial"},
        ])
        run = self.run_view("--critic")
        self.assertEqual(run.returncode, 0, run.stderr)
        critic = json.loads(run.stdout)["critic"]
        self.assertEqual([x["search_id"] for x in critic["blocked_or_pending"]], ["S-4", "S-5", "S-6", "S-7"])
        self.assertEqual(critic["channels_checked"],
                         ["periodicals_gazettes", "cemeteries", "libraries_authority_patents"])
        self.assertIn("genealogy_trees", critic["channels_unchecked"])

    def test_critic_block_rules_at_the_edges(self):
        for status, blocker in (("not-found", "нет"), ("not-found", "Нет."), ("partial", "no"), ("not-found", "—"),
                                ("not-found", "н/д"), ("not-found", "\u00a0"), ("not-found", " \n ")):
            row = {"result_status": status, "blocker": blocker}
            self.assertFalse(coverage_view.row_is_blocked(row), (status, blocker))

        self.write([
            # Blocked on a source of the channel: the channel is unchecked, but it is not "named in the goal only".
            {"search_id": "S-1", "target_person_ids": "P-1", "source_or_domain": "cemety.lv",
             "research_goal": "могила на кладбище", "query": "Ozols", "result_status": "blocked", "blocker": "captcha"},
            # A hit carries out the blocked attempt S-2; S-4 ran with other filters and S-6 for another person.
            {"search_id": "S-2", "target_person_ids": "P-1", "source_or_domain": "periodika.lv", "query": "Ozols",
             "filters": "1920-1930", "result_status": "blocked"},
            {"search_id": "S-3", "target_person_ids": "P-1", "source_or_domain": "periodika.lv", "query": "Ozols",
             "filters": "1920-1930", "result_status": "found"},
            {"search_id": "S-4", "target_person_ids": "P-1", "source_or_domain": "periodika.lv", "query": "Ozols",
             "filters": "1931-1940", "result_status": "blocked"},
            {"search_id": "S-5", "target_person_ids": "P-1", "source_or_domain": "geni.com", "query": "Kalns",
             "result_status": "blocked"},
            {"search_id": "S-6", "target_person_ids": "P-2", "source_or_domain": "geni.com", "query": "Kalns",
             "result_status": "not-found"},
            # An empty query identifies no attempt.
            {"search_id": "S-7", "target_person_ids": "P-1", "source_or_domain": "rusneb.ru", "query": "",
             "result_status": "blocked"},
            {"search_id": "S-8", "target_person_ids": "P-1", "source_or_domain": "rusneb.ru", "query": "",
             "result_status": "not-found"},
        ])
        reg = Path(self.temp.name) / "person-register.csv"
        reg.write_text("person_id,preferred_label,names_as_written\n"
                       "P-1,Ozols Jānis 1890–1942,Озолс Янис [A-0003]; Kalns 2-й\n", encoding="utf-8")
        run = self.run_view("--person", "P-1", "--critic", "--person-register", str(reg))
        self.assertEqual(run.returncode, 0, run.stderr)
        critic = json.loads(run.stdout)["critic"]
        self.assertEqual([x["search_id"] for x in critic["blocked_or_pending"]], ["S-1", "S-4", "S-5", "S-7"])
        self.assertEqual(critic["channels_named_in_goal_only"], [])
        self.assertIn("cemeteries", critic["channels_unchecked"])
        # A date after the name is cut off; a piece with a digit inside is not a name.
        self.assertEqual(critic["variants_searched"] + critic["variants_unsearched"], ["Ozols Jānis", "Озолс Янис"])

    def test_critic_keeps_separate_cases_apart(self):
        self.write([{"search_id": "S-1", "target_person_ids": "P-0001", "source_or_domain": "periodika.lv",
                     "query": "Ozols", "result_status": "not-found"}])
        second = Path(self.temp.name) / "other.csv"
        with second.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows([
                {"search_id": "S-2", "target_person_ids": "P-0001", "source_or_domain": "periodika.lv",
                 "query": "Kalns", "result_status": "found"},
                {"search_id": "S-3", "target_person_ids": "P-0001", "source_or_domain": "cemety.lv",
                 "query": "Kalns", "result_status": "not-found"},
            ])
        args = [sys.executable, str(SCRIPT), str(self.path), str(second), "--person", "P-0001", "--critic"]
        run = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        merged = json.loads(run.stdout)["critic"]
        self.assertEqual(merged["evaluated_rows"], 3)
        self.assertEqual([x["search_id"] for x in merged["zero_without_control"]], ["S-3"])
        run = subprocess.run(args + ["--separate-cases"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        first_case, second_case = json.loads(run.stdout)["critic"]
        self.assertEqual([first_case["log"], second_case["log"]], [str(self.path), str(second)])
        self.assertEqual(set(first_case) - {"log"}, set(merged))
        self.assertEqual([first_case["evaluated_rows"], second_case["evaluated_rows"]], [1, 2])
        # A hit in the other case is no control for this one.
        self.assertEqual([x["search_id"] for x in first_case["zero_without_control"]], ["S-1"])
        self.assertEqual(first_case["channels_checked"], ["periodicals_gazettes"])
        self.assertEqual(second_case["channels_checked"], ["periodicals_gazettes", "cemeteries"])

    def test_critic_works_standalone_and_validates_person_register_flags(self):
        self.write([{"search_id": "S-1", "source_or_domain": "google.com", "query": "test", "result_status": "found"}])
        standalone = self.run_view("--critic")
        self.assertEqual(standalone.returncode, 0, standalone.stderr)
        self.assertIn("search_engines", json.loads(standalone.stdout)["critic"]["channels_checked"])
        reg = Path(self.temp.name) / "person-register.csv"
        reg.write_text("person_id,preferred_label\nP-1,Иванов\n", encoding="utf-8")
        self.assertNotEqual(self.run_view("--person-register", str(reg), "--critic").returncode, 0)
        self.assertNotEqual(self.run_view("--person", "P-1", "--person-register", str(reg)).returncode, 0)
        self.assertNotEqual(self.run_view("--person", "P-99", "--critic", "--person-register", str(reg)).returncode, 0)


if __name__ == "__main__":
    unittest.main()
