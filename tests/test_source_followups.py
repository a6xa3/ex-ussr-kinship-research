"""Local examples use fictitious people and real catalogue labels, no network."""
import contextlib
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import source_followups as sf


class Followups(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.case = Path(tmp.name)
        self.write("person-register", [dict(person_id="P-1", preferred_label="One", source_artifact_ids="A-1")])
        self.write("artifact-register", [
            dict(artifact_id="A-1", archival_reference="ДАЖО ф. 1", person_ids="P-1",
                 source_url_or_path="https://example.org/a;b ; scan.jpg"),
            dict(artifact_id="A-10", person_ids="P-10", source_url_or_path="other.jpg")])
        self.write("search-log", [])
        self.base = ["--case-dir", str(self.case), "--person", "P-1", "--year", "1833",
                     "--place", "Житомирський повіт", "--region", "ukraine"]
        self.marriage = ["--event", "marriage", "--artifact", "A-1", "--age", "24"]

    def write(self, name, rows, fields=None):
        file = name + ".csv"
        if not fields:
            with (Path(sf.__file__).parents[1] / "assets" / file).open(encoding="utf-8-sig") as src:
                fields = next(csv.reader(src))
        with (self.case / file).open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def invoke(self, *args, code=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(sf.main(self.base + list(args)), code, err.getvalue())
        if code:
            self.assertEqual(out.getvalue(), "")
        else:
            return json.loads(out.getvalue())

    def test_archival_origins_and_reused_index(self):
        path = self.case / "lead.ged"
        ref = "ЦДІАК ф. 224 оп. 1 спр. 312"
        path.write_text("0 HEAD\n1 SOUR Test\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n"
                        "0 @I1@ INDI\n1 FAMS @F1@\n1 BIRT\n2 DATE 1792\n2 PLAC Джурин\n2 SOUR @S1@\n"
                        f"3 PAGE {ref}\n3 DATA\n4 TEXT {ref}\n3 NOTE {ref}\n"
                        "0 @I2@ INDI\n1 NOTE НИАБ ф. 12345\n"
                        "0 @F1@ FAM\n1 HUSB @I1@\n1 MARB\n2 DATE 1810\n2 SOUR @S1@\n"
                        f"0 @S1@ SOUR\n1 TITL {ref}\n0 TRLR\n", encoding="utf-8")
        args = ["--xref", "@I1@"]
        direct = self.invoke("--gedcom", str(path), *args)
        self.assertNotIn("12345", json.dumps(direct["archival_citations"]))
        birth, banns = direct["archival_citations"]
        self.assertEqual(len(birth["from"]), 4)
        self.assertTrue(all(o["source"] == "@S1@" for o in birth["from"]))
        self.assertEqual(birth["from"][0]["event_details"], {"DATE": "1792", "PLAC": "Джурин"})
        self.assertEqual(banns["from"][0]["owner"], "@F1@")
        self.assertEqual(banns["from"][0]["event"], "MARB")
        self.assertNotEqual(birth["marker"], banns["marker"])
        self.assertEqual(direct["routes"][0]["reason"], "gedcom")
        self.assertIn("224", direct["routes"][0]["label"])
        data = sf.gedcom_sources.inventory(path, ["@I1@"], [])
        saved = self.case / "index.json"
        saved.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(direct, self.invoke("--inventory", str(saved), *args))
        del data["selection"]["event_details"]
        saved.write_text(json.dumps(data), encoding="utf-8")
        self.write("search-log", [dict(search_id="S-1", target_person_ids="P-1",
                                       result_status="blocked", filters=birth["marker"])])
        old = self.invoke("--inventory", str(saved), *args)["archival_citations"]
        self.assertEqual([x["state"] for x in old], ["blocked", "no-linked-check"])

    def test_citations_of_the_other_regions_reach_their_archives(self):
        path = self.case / "baltic.ged"
        path.write_text("0 HEAD\n1 SOUR Test\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n0 @I1@ INDI\n"
                        "1 NOTE LVIA, f. 768, ap. 1, b. 56\n1 NOTE RA, EAA.5100.1.378:15\n"
                        "1 NOTE ЦГА РК. Ф. 44. Оп. 1. Д. 3171\n1 NOTE LVIA 641-1-5\n"
                        "1 NOTE ERAF.129SM.1.12345\n1 NOTE Ответ LVVA 12.05.2019: сведений нет\n0 TRLR\n",
                        encoding="utf-8")
        data = self.invoke("--gedcom", str(path), "--xref", "@I1@")
        # The date in the last note is no call number.
        self.assertEqual([bool(hit["archive_lines"]) for hit in data["archival_citations"]], [True] * 5)
        found = " ".join(route["url"] for route in data["routes"] if route["reason"] == "gedcom")
        # The fourth note reaches the row of its fond, «LVIA: Vilnius passport records (f. 641)».
        for site in ("eais.archyvai.lt", "ra.ee", "cga.kz", "virtualios-parodos.archyvai.lt"):
            self.assertIn(site, found)
        self.assertNotIn("arhivi.lv", found)

    def test_archive_ambiguity_and_numeric_dates(self):
        path = self.case / "notes.ged"
        path.write_text("0 HEAD\n1 SOUR Test\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n0 @I1@ INDI\n"
                        "1 NOTE дата 12/08/99\n1 NOTE НИАБ 2151/2/9\n"
                        "1 NOTE ЦДІАК: ф. 224 оп. 2 спр. 229\n"
                        "1 NOTE ймовірно ЦДІАК ф. 224\n1 NOTE НИАБ 2151/2/9 альбо ЦДІАК ф. 224\n"
                        "1 NOTE [tentative: НИАБ ф. 2151]\n0 TRLR\n", encoding="utf-8")
        data = self.invoke("--gedcom", str(path), "--xref", "@I1@")
        hits = data["archival_citations"]
        self.assertEqual(len(hits), 5)
        self.assertIn("2151/2/9", hits[0]["locator"])
        self.assertTrue(all(h["ambiguous"] and not h["archive_lines"] for h in hits[2:]))
        self.assertFalse(any("ф." in r["label"] or "фонд" in r["label"]
                             for r in data["routes"] if r["reason"] == "gedcom"))

    def test_marker_tracks_source_identity_across_reexports(self):
        path = self.case / "reexport.ged"

        def marker(xref="S1", number="2749", link="scan1", extra=""):
            path.write_text("0 HEAD\n1 SOUR Test\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n"
                            f"0 @I2@ INDI\n{extra}0 @I1@ INDI\n1 CENS\n2 SOUR @{xref}@\n3 PAGE арк. 17\n"
                            f"0 @{xref}@ SOUR\n1 TITL ДАХмО ф. 226 оп. 79 спр. {number}\n"
                            f"1 NOTE https://example.org/{link}\n0 TRLR\n", encoding="utf-8")
            data = self.invoke("--gedcom", str(path), "--xref", "@I1@")
            return next(c["marker"] for c in data["archival_citations"] if c["locator"] == "арк. 17")

        original = marker()
        self.assertEqual(original, marker(extra="1 NOTE unrelated line\n"))
        self.assertNotEqual(original, marker(xref="S2"))
        self.assertNotEqual(original, marker(number="2747"))
        self.assertNotEqual(original, marker(link="scan2"))

    def test_citation_variants_and_rejected_readings(self):
        path = self.case / "variants.ged"
        path.write_text("0 HEAD\n1 SOUR Test\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n0 @I1@ INDI\n"
                        "1 NOTE дахмо ф 226 оп 79 спр 2746\n1 NOTE ДАХмО 226 / 79 / 2747\n"
                        "1 NOTE ЦДІАК ф. 51 оп 30 спр. 19313\n1 NOTE ДАТА 12/08/99\n"
                        "1 NOTE помилкове посилання ЦДІАК ф. 51 оп 3\n"
                        "1 NOTE можливо ДАХмО ф. 226\n1 NOTE ДАХмО ф. 226 спр. 1 чи 2\n0 TRLR\n",
                        encoding="utf-8")
        data = self.invoke("--gedcom", str(path), "--xref", "@I1@")
        hits = data["archival_citations"]
        self.assertEqual(len(hits), 6)
        self.assertTrue(hits[0]["archive_lines"])
        self.assertEqual(hits[0]["archive_lines"], hits[1]["archive_lines"])
        self.assertFalse(any("ф. 51" in r["label"] for r in data["routes"] if r["reason"] == "gedcom"))
        self.assertTrue(all(h["ambiguous"] and not h["archive_lines"] for h in hits[3:]))

    def test_shared_archive_initials_with_place_context(self):
        for place, expected in (("Саратовская область", "Саратовской"), ("Екатеринбург", "Свердловской")):
            scope = {"place": place, "year": 1880, "record": "parish"}
            routes = list(sf.routes(scope, ["belarus"], place, [], set(), "ГАСО ф. 48", {}))
            selected = [r["label"] for r in routes if r["reason"] == "archive"]
            self.assertEqual(len(selected), 1)
            self.assertIn(expected, selected[0])

    def test_shared_archive_uses_its_own_citation_or_event_place(self):
        path = self.case / "places.ged"
        for suffix, expected in (("", "Саратовской"), (" Екатеринбург", "Свердловской")):
            with self.subTest(suffix=suffix):
                path.write_text("0 HEAD\n1 SOUR Test\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n"
                                "0 @I1@ INDI\n1 FAMS @F1@\n0 @F1@ FAM\n1 HUSB @I1@\n"
                                "1 MARR\n2 PLAC Саратов\n2 SOUR @S1@\n"
                                f"3 PAGE ГАСО ф. 48 оп. 6 д. 1{suffix}\n"
                                "0 @S1@ SOUR\n0 TRLR\n", encoding="utf-8")
                data = self.invoke("--gedcom", str(path), "--xref", "@I1@", "--place", "Смоленск")
                citation, = data["archival_citations"]
                self.assertTrue(citation["verify_repository"])
                route, = [r for r in data["routes"] if r["line"] in citation["archive_lines"]]
                self.assertIn(expected, route["label"])

    def test_slash_between_archive_and_fond_is_not_an_inventory(self):
        for ref, fond, inventory in (("ЦДІАК/224/1/443", "224", "1"),
                                     ("ДАХмО / 226 / 79 / 2697а", "226", "79")):
            self.write("artifact-register", [dict(artifact_id="A-1", person_ids="P-1",
                                                   archival_reference=ref)])
            route = self.invoke(*self.marriage)["routes"][0]
            self.assertEqual(route["reason"], "archive")
            self.assertIn("ф. " + fond, route["label"])
            self.assertIn("оп. " + inventory, route["label"])
        self.write("artifact-register", [dict(artifact_id="A-1", person_ids="P-1",
                                               archival_reference="ЦДІАК/224/2/443")])
        routes = self.invoke(*self.marriage)["routes"]
        self.assertFalse(any("ф. 224, оп. 1" in r["label"] for r in routes if r["reason"] == "archive"))

    def test_scoped_family_link_with_multiple_contexts_and_inventory_reuse(self):
        path = self.case / "one.ged"
        path.write_text("0 HEAD\n1 SOUR Test\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n"
                        "0 @I1@ INDI\n1 FAMS @F1@\n1 NOTE https://example.org/a;b\n"
                        "0 @I2@ INDI\n1 NOTE https://other.example/private\n"
                        "0 @F1@ FAM\n1 HUSB @I1@\n1 MARR\n2 SOUR @S1@\n"
                        "0 @S1@ SOUR\n1 NOTE https://example.org/a;b\n0 TRLR\n", encoding="utf-8")
        saved = self.case / "inventory.json"
        saved.write_text(json.dumps(sf.gedcom_sources.inventory(path, ["@I1@"], [])), encoding="utf-8")
        before = {p: p.read_bytes() for p in self.case.iterdir()}
        direct = self.invoke("--gedcom", str(path), "--xref", "@I1@")
        cached = self.invoke("--inventory", str(saved), "--xref", "@I1@")
        self.assertEqual(direct, cached)
        self.assertEqual([x["locator"] for x in direct["citations"]], ["https://example.org/a;b", "scan.jpg"])
        origins = direct["citations"][0]["from"]
        self.assertEqual([x.get("owner") for x in origins], ["@I1@", "@F1@", None])
        self.invoke("--inventory", str(saved), "--xref", "@I2@", code=1)
        self.assertEqual(before, {p: p.read_bytes() for p in self.case.iterdir()})

    def test_separate_locator_columns_and_literal_paths(self):
        item = dict(artifact_id="A-1", person_ids="P-1", source_url="https://example.org",
                    local_path="photo; copy.jpg")
        self.write("artifact-register", [item], list(item))
        self.assertEqual([x["locator"] for x in self.invoke()["citations"]],
                         ["https://example.org", "photo; copy.jpg"])

    def test_untrusted_locators_never_probe_the_filesystem(self):
        with patch.object(Path, "is_file", side_effect=AssertionError("unexpected path probe")), \
             patch.object(Path, "stat", side_effect=AssertionError("unexpected stat")), \
             patch.object(Path, "open", side_effect=AssertionError("unexpected open")):
            for value in ("one; two.jpg", "../outside; copy.jpg", r"\\server.invalid\share\one; two.jpg"):
                self.assertEqual(list(sf.locators({"source_url_or_path": value})), [value])

    def test_revisit_scope_without_cross_person_or_domain_completion(self):
        token = self.invoke()["citations"][0]["marker"]
        rows = [dict(search_id="S1", target_person_ids="P-10", filters=token, result_status="found"),
                dict(search_id="S2", filters=token, result_status="not-found"),
                dict(search_id="S3", target_person_ids="P-1", source_or_domain="www.example.org",
                     filters=token + "x", result_status="not-found")]
        self.write("search-log", rows)
        result = self.invoke()
        self.assertEqual(result["unassigned"], ["S2"])
        self.assertEqual(result["citations"][0]["context"], ["S3"])
        self.assertEqual(result["citations"][0]["attempts"], [])
        rows.append(dict(search_id="S4", target_person_ids="P-1", filters=json.dumps({"followup": token}),
                         result_status="found", artifact_ids="A-10"))
        self.write("search-log", rows)
        self.assertEqual(self.invoke()["citations"][0]["state"], "review-attempt")
        rows[-1]["artifact_ids"] = "A-1"
        self.write("search-log", rows)
        self.assertEqual(self.invoke()["citations"][0]["state"], "inspect-find")
        self.assertEqual(self.invoke("--topic", "revision")["citations"][0]["attempts"], [])
        rows.append(dict(search_id="S5", target_person_ids="P-1", filters=token, result_status="blocked"))
        self.write("search-log", rows)
        self.assertEqual(self.invoke()["citations"][0]["state"], "review-history")

    def test_structured_markers_and_blockers(self):
        token = "followup=abc"
        self.assertFalse(sf.logged(json.dumps({"note": "old " + token + " ignored"}), token))
        self.assertTrue(sf.logged(json.dumps({"followups": [token]}), token))
        self.assertTrue(sf.logged("language=ru; " + token, token))
        key = self.invoke()["routes"][0]["marker"]
        self.write("search-log", [dict(search_id="S1", target_person_ids="P-1", filters=key,
                                       result_status="not-found", blocker="login")])
        row = self.invoke()["routes"][0]
        self.assertEqual((row["state"], row["attempts"]), ("blocked", ["S1"]))

    def test_parent_window_is_conditional_on_the_subjects_age(self):
        result = self.invoke(*self.marriage)
        steps = {step["key"]: step for step in result["questions"]}
        self.assertEqual(steps["birth"]["after_review"], ["identity"])
        self.assertIn("1808–1809", steps["birth"]["action"])
        self.assertNotIn("1808", str(self.invoke(*self.marriage[:-2])["questions"]))
        self.assertEqual(self.invoke()["questions"], [])
        for event, key in [("death", "succession"), ("birth", "parents"), ("household", "previous")]:
            result = self.invoke("--event", event, "--artifact", "A-1")
            seen = set()
            for step in result["questions"]:
                self.assertTrue(set(step["after_review"]) <= seen)
                self.assertNotIn(step["key"], seen)
                seen.add(step["key"])
            self.assertIn(key, seen)
        self.invoke("--event", "death", "--artifact", "A-10", code=1)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            sf.main(self.base + self.marriage + ["--age", "-1"])

    def test_archive_acronyms_and_cross_region_deduplication(self):
        result = self.invoke(*self.marriage, "--region", "belarus")
        self.assertIn("ДАЖО", result["routes"][0]["label"])
        self.assertEqual(result["routes"][0]["grade"], "B")
        tokens = [r["marker"] for r in result["routes"]]
        self.assertEqual(len(set(tokens)), len(tokens))
        self.assertTrue(any("Janka" in r["label"] for r in result["routes"]))
        catalogue = list(sf.find_sources.catalogue((sf.find_sources.REFERENCES / "seed-sources.md")
                                                    .read_text(encoding="utf-8")))
        self.assertFalse(sf.archive_matches(catalogue, "Фонд 1 оп. 1"))
        for ref in ("НГАБ 2567", "НИАБ, ф. 2567"):
            self.assertIn("2567", sf.archive_matches(catalogue, ref)[0].label)

    def test_every_address_of_a_catalogue_cell_counts(self):
        self.assertEqual(sf.addresses("https://a.example/x ; API `HTTPS://b.example/api?q=<n>`, [c](http://c.example)"),
                         ["https://a.example/x", "HTTPS://b.example/api?q=<n>", "http://c.example"])
        self.assertEqual(sf.addresses("see https://a.example/x. Also https://b.example/y, and (https://c.example/z); "
                                      "https://d.example/x;y"),
                         ["https://a.example/x", "https://b.example/y", "https://c.example/z", "https://d.example/x;y"])
        self.assertEqual(sf.addresses("no address"), ["no address"])
        # A root or language page stands for the host. A deeper address is one collection of a portal.
        self.assertEqual(sf.entry_hosts("https://deep.example/books ; https://www.lang.example/ru ; "
                                        "http://root.example ; https://slash.example/ ; https://uk.example/uk/ ; "
                                        "https://two.example/az/x ; https://section.example/db/ ; no.example ; "
                                        "https://en.example/en/ ; https://fi.example/fi ; https://upper.example/RU ; "
                                        "https://three.example/rus"),
                         {"lang.example", "root.example", "slash.example", "uk.example", "en.example", "fi.example"})
        log = [dict(search_id="S" + str(n), target_person_ids="P-1", source_or_domain=source)
               for n, source in enumerate(("cemety.lt", "kapines.vilnius.lt", "other.example"), 1)]
        self.write("search-log", log)
        for cited, reason in (("https://cemety.lt/public/deceaseds/1", "cited-host"),
                              ("https://kapines.vilnius.lt/kapines/3", "regional")):
            self.write("artifact-register", [dict(artifact_id="A-1", person_ids="P-1", source_url_or_path=cited)])
            routes = self.invoke("--region", "baltic", "--record", "census")["routes"]
            row = next(r for r in routes if "kapines.vilnius.lt" in r["url"])
            self.assertEqual((row["reason"], row["context"]), (reason, ["S1", "S2"]))
        self.write("artifact-register", [dict(artifact_id="A-1", person_ids="P-1",
                                              source_url_or_path="https://milliarxiv.gov.az/az/fondlar")])
        routes = self.invoke("--region", "caucasus", "--record", "census")["routes"]
        self.assertEqual([r["url"] for r in routes if r["reason"] == "cited-host"], ["https://milliarxiv.gov.az/az"])

    def test_shared_acronym_needs_the_repository_the_reference_names(self):
        catalogue = list(sf.find_sources.catalogue((sf.find_sources.REFERENCES / "seed-sources.md")
                                                    .read_text(encoding="utf-8")))

        def labels(reference):
            return [row.label for row in sf.archive_matches(catalogue, reference)]

        shared = labels("ЦГА")
        self.assertGreater(len(shared), 2)
        # Neither a place the vocabulary knows nor an abbreviation: the reference stays as ambiguous as it is.
        # The same for whatever follows the first number or a word for the fond, inventory or file.
        for reference in ("ЦГА ф. 5", "ЦГА, Фонд 5", "ЦГА ФОНД 5", "ЦГА FOND 5", "ЦГА. Ф. 5. Оп. 1. Д. 2", "ЦГА Оп. 1 Д. 2",
                          "ЦГА ОП. 1 Д. 2", "ЦГА опись 3, дело 12", "ЦГА ОПИСЬ РК", "ЦГА ДЕЛО РК", "ЦГА метрические книги",
                          "ЦГА Метрические книги", "ЦГА Коллекция карт 5", "цга рк ф. 44", "ЦГА Республики Мордовия",
                          "ЦГА ф. 5 (Алматы)", "ЦГА ф. 44, РК", "ЦГА ф. 5 РК"):
            self.assertEqual(labels(reference), shared, reference)
        for reference in ("ЦГА АР ф. 1", "ЦГА МО", "ЦГА РФ ф. 1", "ЦГИА Украины, ф. 127"):
            self.assertEqual(labels(reference), [], reference)
        for place, references in (
                ("Москвы", ("ЦГА Москвы, ф. 203", "ЦГА Москва ф. 203", "ЦГА г. Москвы", "ЦГА города Москвы ф. 203",
                            "ЦГА Москвы, ЦХД до 1917 г., ф. 203", "ЦГА Москвы, Россия, ф. 203")),
                ("Мордовия", ("ЦГА РМ ф. 5",)),
                ("Казахстан", ("ЦГА РК ф. 44", "ЦГА Казахстана", "ЦГА Республики Казахстан ф. 44",
                               "ЦГА Республики Казахстан (ЦГА РК) ф. 44", "ЦГА РК (бывш. ЦГА КазССР). Ф. 44")),
                ("Узбекистан", ("ЦГА РУз ф. 1", "ЦГА Республики Узбекистан")),
                ("Кыргызской", ("ЦГА КР",)),
                ("Петербурга", ("ЦГА СПб ф. 1", "ЦГА ИПД СПб. Ф. 24. Оп. 2", "ЦГИА СПб. Ф. 19. Оп. 125",
                                "ЦГИА Санкт-Петербурга ф. 19", "ЦГИА Метрические книги", "цгиа ф. 19",
                                "ЦГИА СПб (бывш. ЛГИА), ф. 19",
                                # «СПб» stands at the end of what is read after the code: the word is not cut.
                                "ЦГИА документы о переселенцах и их семьях а также о прибывших позднее жителях "
                                "соседних волостей и сёл нашего края и округ СПб, ф. 44"))):
            for reference in references:
                found = labels(reference)
                self.assertTrue(len(found) == 1 and place in found[0], (reference, found))
        # A label that names no repository in Cyrillic after its acronym takes any reference to it.
        for named, bare in (("РГАДА Украины", "РГАДА"), ("ЦДІАК РК", "ЦДІАК"), ("MNL OL Казахстан", "MNL")):
            self.assertTrue(labels(bare) and labels(named) == labels(bare), named)
        self.write("artifact-register", [dict(artifact_id="A-1", person_ids="P-1",
                                              archival_reference="ЦГА РК ф. 44")])
        routes = self.invoke("--region", "central-asia", "--record", "census",
                             "--artifact", "A-1", "--event", "household")["routes"]
        self.assertEqual(routes[0]["url"], "https://cga.kz/")
        self.assertEqual([r["url"] for r in routes if r["reason"] == "archive"], ["https://cga.kz/"])

    def test_central_archives_of_the_other_regions_answer_to_their_call_numbers(self):
        catalogue = list(sf.find_sources.catalogue((sf.find_sources.REFERENCES / "seed-sources.md")
                                                    .read_text(encoding="utf-8")))

        def urls(reference):
            return [row.url for row in sf.archive_matches(catalogue, reference)]

        for url, references in (
                ("https://arhiva.gov.md", ("НАРМ. Ф. 211. Оп. 2. Д. 91", "НАРМ ф. 134", "ANRM, F. 211, inv. 6, d. 36",
                                           "АОПОРМ. Ф. 51. Оп. 73", "AOSPRM. F. 51. In. 29")),
                ("https://eais.archyvai.lt/repo-ext", (
                    "LVIA, f. 768, ap. 1, b. 56", "LVIA 391-6-110", "LVIA F. 391, ap. 1, d. 607",
                    "LCVA, f. R-858, ap. 2", "LYA. Ф. К-1. Оп. 10", "KRVA, f. I-76, ap. 1", "KAA, f. 50, ap. 2, b. 199")),
                ("https://www.ra.ee/dgs/explorer.php", (
                    "EAA.5100.1.378", "RA, EAA.5100.1.378", "RA,EAA.5100.1.378", "LV, EAA.1.2", "EAA, f. 661, n. 1, s. 704",
                    "ERA.R-2338.3.4", "ERAF, f. 4, n. 1, s. 160", "RA, EFA.203.1718")),
                ("https://archive.gov.ge/", ("НАГ. Ф. 3. Оп. 2. Д. 120", "ЦИАГ. Ф. 13. Оп. 11", "ЦГИАГ. Ф. 4. Оп. 8",
                                             "ЦАНИГ. Ф. 612. Оп. 1")),
                ("https://armarchive.am/", ("НАА. Ф. 113. Оп. 3. Д. 105", "ՀԱԱ, ֆ. 200, ց. 1", "HAA, ф. 131")),
                ("https://milliarxiv.gov.az/az", ("ГИААР. Ф. 524. Оп. 1", "ГААР, ф. 970, оп. 1", "ARDTA, fond 24, siy.1",
                                                  "ARDA, f. 894, siy. 2")),
                ("https://cga.kz/", ("ЦГА РК. Ф. 44. Оп. 1. Д. 3171",)),
                ("https://archive.kg/", ("ЦГА КР. Ф. 688. Оп. 1. Д. 15", "ЦГА ОПД КР. Ф. 56. Оп. 5",
                                         "ЦГА КФФД КР, № 2761", "ЦГА Кыргызской Республики ф. 21")),
                ("https://www.archive.gov.tm/ru", ("ЦГАТ. Ф. 1. Оп. 2. Д. 7366",)),
                ("https://gov.uz/ru/archive", ("ЦГА РУз. Ф. Р-2822. Оп. 1", "ЦГА УзССР. Ф. Р-344. Оп. 4",
                                               "НАУз фонд Р-2284", "ЎзМА. И-125-жамғарма"))):
            for reference in references:
                self.assertEqual(urls(reference), [url], reference)
        # Letters that several archives used stay unlinked: «ЦГА РТ» was Tatarstan and Tuva as well as
        # Tajikistan, «ЛГИА» was Vilnius, Riga and Leningrad. «ГИА» alone names no archive.
        # A code is read wherever it stands, yet a word is not a code: «era» and «pan» in small letters,
        # and capitals that name no archive.
        for reference in ("ЦГА РТ. Ф. 1691. Оп. 1", "ЦГА ИПД РТ. Ф. 15. Оп. 6", "ЛГИА. Ф. 605. Оп. 13",
                          "ГИА Чувашской Республики. Ф. 15", "RA ф. 5", "RAEAA.1.2", "the Soviet era, pan Kowalski",
                          "lvia f. 391", "ЗАГС СССР, ВГД и НЭБ", "PDF"):
            self.assertEqual(urls(reference), [], reference)
        # The Moldovan archive's own code, and every other listed code, is read.
        self.assertIn("https://arhiva.gov.md", urls("ANA, ф. 211, оп. 1, д. 12"))
        for code in sf.citation_leads.archive_routes.OTHER_ARCHIVES:
            self.assertTrue(urls(code), code)
        # In free text a word in capitals is a code only before a number: «ERA» is a word, «НАГ» a surname.
        for text in ("Soviet ERA newspapers of Estonia", "Riga, LVA parish registers 1880",
                     "НАГ ПЕТР ИВАНОВИЧ ревизская сказка Полтава"):
            self.assertEqual(sf.find_sources.archive_matches(catalogue, text, bare=False), [], text)
        for text in ("LVVA (Riga), f. 235", "LVIA 391-6-110 ревизские сказки"):
            self.assertTrue(sf.find_sources.archive_matches(catalogue, text, bare=False), text)
        estonia = "https://www.ra.ee/dgs/explorer.php"
        self.assertNotEqual(sf.find_sources.suggestions(catalogue, ["Soviet ERA newspapers of Estonia"], None, None,
                                                        set())[0].url, estonia)
        self.write("artifact-register", [dict(artifact_id="A-1", person_ids="P-1", archival_reference="")])
        routes = self.invoke("--region", "baltic", "--place", "Tallinn", "--topic", "Soviet ERA newspapers")["routes"]
        self.assertEqual([r["url"] for r in routes if r["reason"] == "archive"], [])
        # A place in brackets or «України» between the code and the fond does not hide the fond.
        for reference, label in (("ДАЖО (Житомир), ф. 1", "ДАЖО (Житомир), ф. 1"),
                                 ("ЦДАВО України, ф. 582", "ЦДАВО, ф. 582"),
                                 ("ЦДАВО України (м. Київ), ф. 582", "ЦДАВО, ф. 582")):
            found = [row.label for row in sf.archive_matches(catalogue, reference)]
            self.assertTrue(len(found) == 1 and found[0].startswith(label), (reference, found))
        # A bracket that holds the fond is not a place: the number of leaves after it is not the fond.
        leaves = [row.label for row in sf.archive_matches(catalogue, "ЦДІАК (ф. 127, оп. 1012), 224 арк.")]
        self.assertTrue(leaves and not [label for label in leaves if "ф. 224" in label], leaves)
        # A label with a Latin «f.» is the row of that fond alone.
        passports = next(row.url for row in catalogue if row.label.startswith("LVIA: Vilnius passport records"))
        self.assertEqual(urls("LVIA, f. 641, ap. 2, b. 15"), [passports, "https://eais.archyvai.lt/repo-ext"])
        # The suggestions read the same call numbers.
        for query, url in (("ЦГА РК ф. 44", "https://cga.kz/"), ("LVIA, f. 768", "https://eais.archyvai.lt/repo-ext"),
                           ("EAA.5100.1.378 метрические книги", "https://www.ra.ee/dgs/explorer.php"),
                           ("ERA.R-2338.3.4", "https://www.ra.ee/dgs/explorer.php")):
            self.assertEqual(sf.find_sources.suggestions(catalogue, [query], None, None, set())[0].url, url, query)

    def test_continued_urls_keep_physical_lines_and_logical_owner(self):
        path = self.case / "split.ged"
        path.write_text("0 HEAD\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n"
                        "0 @I1@ INDI\n1 NOTE https://first.example\n"
                        "2 CONT https://archive.example/inventory/\n2 CONC sample/\n"
                        "2 CONT https://second.example\n0 TRLR\n", encoding="utf-8")
        rows = self.invoke("--gedcom", str(path), "--xref", "@I1@")["citations"]
        self.assertNotIn("url_lines", rows[0]["from"][0])
        self.assertEqual(rows[1]["locator"], "https://archive.example/inventory/sample/")
        self.assertEqual(rows[1]["from"][0], {"owner": "@I1@", "lines": [5, 6], "url_lines": [7, 8]})
        self.assertEqual(rows[2]["from"][0]["url_lines"], [9])

    def test_inventory_hosts_before_unrelated_fonds_for_minsk(self):
        self.write("artifact-register", [
            dict(artifact_id="A-1", person_ids="P-1", archival_reference="НИАБ ф. 999999",
                 source_url_or_path="https://inv.velikie.org/synthetic/ ; "
                                    "https://fond-vopis-sprava.com/synthetic/")])
        routes = self.invoke("--region", "belarus", "--record", "revision",
                             "--artifact", "A-1", "--event", "household")["routes"]
        self.assertIn("Минск", routes[0]["label"])
        self.assertEqual([r["reason"] for r in routes[:3]], ["archive", "cited-host", "cited-host"])
        self.assertEqual({sf.host(r["url"]) for r in routes[1:3]}, {"inv.velikie.org", "fond-vopis-sprava.com"})
        self.assertFalse(any("1781" in r["label"] for r in routes))

    def test_conflicting_local_refn_never_imports_another_persons_urls(self):
        self.write("person-register", [dict(person_id=i) for i in ("P-1", "P-10")])
        path = self.case / "other.ged"
        path.write_text("0 HEAD\n1 GEDC\n2 VERS 5.5.1\n1 CHAR UTF-8\n"
                        "0 @I10@ INDI\n1 REFN P-10\n1 NOTE https://wrong.example/\n0 TRLR\n", encoding="utf-8")
        self.invoke("--gedcom", str(path), "--xref", "@I10@", code=1)
        data = sf.gedcom_sources.inventory(path, ["@I10@"], [])
        cached = self.case / "person.json"
        cached.write_text(json.dumps(data), encoding="utf-8")
        args = ["--inventory", str(cached), "--xref", "@I10@"]
        self.invoke(*args, code=1)
        del data["selection"]["case_refn_hints"]
        cached.write_text(json.dumps(data), encoding="utf-8")
        self.assertIn("legacy_inventory_check_xref_manually", str(self.invoke(*args)["diagnostics"]))
        original = path.read_text(encoding="utf-8")
        for suffix in ("\n2 TYPE case", "\n2 TYPE CASE"):
            path.write_text(original.replace("P-10", "P-10" + suffix), encoding="utf-8")
            self.invoke("--gedcom", str(path), "--xref", "@I10@", code=1)
        for ref in ("", "1 REFN", "1 REFN P-10\n2 TYPE unrelated", "1 REFN P-11"):
            path.write_text(original.replace("1 REFN P-10", ref), encoding="utf-8")
            result = self.invoke("--gedcom", str(path), "--xref", "@I10@")
            self.assertIn("unverified_case_mapping_check_xref_manually", str(result["diagnostics"]))
