"""Locator extraction from GEDCOM fields: call numbers, ambiguity and redaction, offline."""
import unittest

from scripts import citation_leads as leads


def item(value, tag="PAGE", redacted=False, source_line=None, event=None):
    path = [{"tag": "INDI", "line": 1, "xref": "@I1@"}]
    if event:
        path.append({"tag": event, "line": 5})
    if source_line:
        path.append({"tag": "SOUR", "line": source_line})
    path.append({"tag": tag, "line": 10})
    entry = {"kind": "citation", "owner": {"xref": "@I1@", "type": "INDI"}, "path": path, "value": value}
    if redacted:
        entry["redacted"] = True
    return entry


EVENTS = {"5": {"DATE": "1905", "PLAC": "Київ", "TYPE": "BAPM", "NOTE": "not copied"}}
POINTERS = {7: "@S1@"}


class Extract(unittest.TestCase):
    def test_call_number_keeps_the_archive_prefix(self):
        for value, reference in (
            ("ЦДІАК України м. Київ ф. 123 оп. 5", "ЦДІАК ф. 123 оп. 5"),
            ("РГИА 134/3/1789", "РГИА 134/3/1789"),
        ):
            with self.subTest(value=value):
                lead = leads.extract(item(value), {}, {})
                self.assertEqual(lead["reference"], reference)
                self.assertFalse(lead["ambiguous"])

    def test_latin_f_is_a_fond_only_after_an_archive_code(self):
        # «NIAB, f. 136» is a fond; after a call number or in a register «f. 5» is a folio.
        for value, reference in (("ДАЖО, фонд 1, оп. 77, спр. 100, f. 5", "ДАЖО ф. 1 оп. 77"),
                                 ("NIAB, f. 136, op. 13, d. 2, l. 5", "NIAB ф. 136")):
            lead = leads.extract(item(value), {}, {})
            self.assertEqual((lead["reference"], lead["ambiguous"]), (reference, False), value)
        self.assertIsNone(leads.extract(item("Baptism register 1850, f. 12v, entry 7", tag="NOTE"), {}, {}))

    def test_archives_of_the_other_regions_keep_their_call_numbers(self):
        for value, reference in (
                ("LVIA, f. 768, ap. 1, b. 56", "LVIA ф. 768"), ("НАА, ф. 53, оп. 1, д. 12", "НАА ф. 53 оп. 1"),
                ("ЦГА РК. Ф. 44. Оп. 1. Д. 3171", "ЦГА РК ф. 44 оп. 1"), ("ЦГА КР, ф. 54", "ЦГА КР ф. 54"),
                ("ЦГИА СПб. Ф. 19. Оп. 127. Д. 3423", "ЦГИА СПб ф. 19 оп. 127"),
                ("НАУз фонд Р-2284", "НАУз ф. Р-2284"), ("ЎзМА ф. И-125", "ЎзМА ф. И-125"),
                ("EAA, f. 661, n. 1, s. 704", "EAA ф. 661"),
                # Three parts with no «f.» are written as a labelled call number: the row of the fond is found.
                ("RA, EAA.5100.1.378:15", "EAA ф. 5100 оп. 1"), ("ERA.R-2338.3.4", "ERA ф. R-2338 оп. 3"),
                ("LVIA 391-6-110", "LVIA ф. 391 оп. 6"), ("ERAF.129SM.1.12345", "ERAF ф. 129SM оп. 1"),
                # Saaga gives the frame of the page after «?».
                ("Saaga EAA.1295.1.754:163?19,717,1151,427,0", "EAA ф. 1295 оп. 1"),
                # A fond of four digits, or parts too large for a month and a day, are no date.
                ("LVIA 1262-1-12", "LVIA ф. 1262 оп. 1"), ("LVVA 4011-1-57", "LVVA ф. 4011 оп. 1"),
                ("LVVA 77-14-1023", "LVVA ф. 77 оп. 14"),
                # The same call number twice.
                ("EAA, f. 5100, n. 1, s. 378 (EAA.5100.1.378)", "EAA ф. 5100"),
                ("EAA.0031.1.5 (EAA, f. 31)", "EAA ф. 31"),
                ("EAA.1865.2.132 (фонд 1865, опись 2, дело 132)", "EAA ф. 1865 оп. 2")):
            for tag in ("PAGE", "NOTE"):
                lead = leads.extract(item(value, tag=tag), {}, {})
                self.assertEqual((lead["reference"], lead["ambiguous"]), (reference, False), value)
        # Capitals only, a call number of three parts, and one of them. A date is no call number.
        for value in ("the Soviet era, f. 5", "era.5100.1.378", "ERA 1920-1940", "naa 1.2.3",
                      "Ответ LVVA 12.05.2019: сведений нет", "deported, LVA 14.06.1941", "MARIA ANA 12.05.1950",
                      "НАГ 12.05.1950", "LVA 1941-06-14", "LVA 14-06-1941", "LVA 25.03.49", "LVA 14.06.1941г.",
                      "LVA 14.06.1941-25.03.1949", "EAA 3.1.1850", "ERA 1920-1940-х годов", "LVA 1941–06–14",
                      "LVA 14–06–1941", "LVA 14-VI-1941", "LVA 1941-06-14T10:00", "ERA.1920.1940.гг",
                      "MNL 1914-1918-as háború"):
            self.assertIsNone(leads.extract(item(value, tag="NOTE"), {}, {}), value)
        # What upstream reads stays as it was: years after a code make no second call number, and «?» after
        # a call number of another archive is still an uncertain reading.
        for value, expected in (("РГИА ф. 5; документы LVA 1941-1949-х годов", ("РГИА ф. 5", False)),
                                ("РГИА ф. 1290 оп. 11 д. 2345 л. 12:3?4,5,6", ("", True)),
                                ("EAA.5100.1.378; LVIA, f. 5100", ("", True))):
            lead = leads.extract(item(value), {}, {})
            self.assertEqual((lead["reference"], lead["ambiguous"]), expected, value)
        # «РГИА ДВ» is not РГИА: letters after a code are part of it only after ЦГА and ЦГИА.
        self.assertEqual(leads.extract(item("РГИА ДВ. Ф. 702. Оп. 1. Д. 100"), {}, {})["reference"], "")
        lead = leads.extract(item("EAA.5100.1.378; LVIA, f. 391"), {}, {})
        self.assertEqual((lead["reference"], lead["ambiguous"]), ("", True))
        lead = leads.extract(item("EAA.5100.1.378 or EAA.5100.1.379"), {}, {})
        self.assertEqual((lead["reference"], lead["ambiguous"]), ("", True))
        lead = leads.extract(item("EAA.5100.1.378; LVIA 391-6-110"), {}, {})
        self.assertEqual((lead["reference"], lead["ambiguous"]), ("", True))

    def test_date_is_not_a_call_number(self):
        for value in ("12/3/1905", "1905/12/3"):
            with self.subTest(value=value):
                self.assertIsNone(leads.extract(item(value, tag="NOTE"), {}, {}))
                lead = leads.extract(item(value), {}, {})
                self.assertEqual(lead["locator"], value)
                self.assertEqual(lead["reference"], "")

    def test_url_is_removed_from_the_locator(self):
        lead = leads.extract(item("https://example.org/scan ф. 20 оп. 1"), {}, {})
        self.assertNotIn("example.org", lead["locator"])

    def test_no_reference_without_an_archive_prefix(self):
        lead = leads.extract(item("ф. 20 оп. 1"), {}, {})
        self.assertEqual(lead["reference"], "")

    def test_redacted_fields_are_skipped(self):
        self.assertIsNone(leads.extract(item("ф. 20", redacted=True), {}, {}))
        self.assertIsNone(leads.extract(item("ф. 20 [REDACTED"), {}, {}))

    def test_uncertain_or_multiple_call_numbers_are_ambiguous(self):
        for value in ("РГИА ф. 20 или ф. 21", "РГИА ф. 20, ф. 21", "РГИА 134/3/1789?"):
            with self.subTest(value=value):
                lead = leads.extract(item(value), {}, {})
                self.assertTrue(lead["ambiguous"])
                self.assertEqual(lead["reference"], "")

    def test_page_only_reference_keeps_the_original_field(self):
        lead = leads.extract(item("с. 45"), {}, {})
        self.assertEqual(lead["locator"], "с. 45")
        self.assertEqual(lead["origin"]["field"], "PAGE")
        self.assertEqual(lead["reference"], "")

    def test_other_tags_and_notes_without_a_call_number_are_skipped(self):
        self.assertIsNone(leads.extract(item("ф. 20", tag="OCCU"), {}, {}))
        self.assertIsNone(leads.extract(item("заметка", tag="NOTE"), {}, {}))

    def test_event_and_source_are_traced_into_the_origin(self):
        lead = leads.extract(item("ф. 20", source_line=7, event="BAPM"), EVENTS, POINTERS)
        origin = lead["origin"]
        self.assertEqual(origin["event"], "BAPM")
        self.assertEqual(origin["event_line"], 5)
        self.assertEqual(origin["citation_line"], 7)
        self.assertEqual(origin["source"], "@S1@")
        self.assertEqual(origin["event_details"], {"DATE": "1905", "PLAC": "Київ", "TYPE": "BAPM"})
        self.assertEqual(origin["lines"], [1, 5, 7, 10])
        self.assertEqual(lead["place"], "Київ")


class ScopedKeys(unittest.TestCase):
    def test_same_field_in_two_exports_gets_the_same_key(self):
        def key(line, pointer):
            field = item("ф. 20", source_line=line)
            lead = leads.extract(field, {}, {line: pointer})
            leads.scoped_keys([lead], [field])
            return lead["key"]

        original = key(7, "@S1@")
        self.assertEqual(original, key(9, "@S1@"))
        self.assertNotEqual(original, key(7, "@S2@"))

    def test_different_owners_do_not_share_a_key(self):
        a = [{"locator": "ф. 20", "origin": {"owner": "@I1@"}}]
        b = [{"locator": "ф. 20", "origin": {"owner": "@I2@"}}]
        leads.scoped_keys(a, [])
        leads.scoped_keys(b, [])
        self.assertNotEqual(a[0]["key"], b[0]["key"])


if __name__ == "__main__":
    unittest.main()
