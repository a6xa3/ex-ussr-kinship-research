"""Unit tests for offline search-key variants and Baltic/Russian personal/tax codes."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from scripts import key_variants as kv

SCRIPT = Path(kv.__file__).resolve()


class KeyVariantsTest(unittest.TestCase):
    def test_latvian_pre_and_post_2017_codes(self):
        # Compute a valid pre-2017 code for 15.04.1952 (century 1 -> '1', serial '105')
        prefix10 = "1504521105"
        chk = (1101 - sum(w * int(d) for w, d in zip(kv.LV_WEIGHTS, prefix10))) % 11
        valid_lv = f"150452-1105{chk}"
        res = kv.validate_latvian_code(valid_lv)
        self.assertTrue(res["valid"])
        self.assertEqual(res["format"], "pre-2017")
        self.assertEqual(res["birth_date"], "1952-04-15")
        self.assertEqual(res["queries"]["periodika_lv"], ["150452*", valid_lv])
        self.assertEqual(res["queries"]["vestnesis_lv"], ["150452", valid_lv])

        bad_chk = f"150452-1105{(chk + 1) % 10}"
        self.assertFalse(kv.validate_latvian_code(bad_chk)["valid"])

        # Impossible calendar date (31 Feb) must fail even if checksum matches
        feb31_p10 = "3102521101"
        feb31_chk = (1101 - sum(w * int(d) for w, d in zip(kv.LV_WEIGHTS, feb31_p10))) % 11
        self.assertLess(feb31_chk, 10)
        feb31 = kv.validate_latvian_code(f"310252-1101{feb31_chk}")
        self.assertEqual((feb31["checksum_valid"], feb31["date_valid"], feb31["valid"]), (True, False, False))

        # Post-2017 format starting with 32..39 carries no birth date
        post_p10 = next(
            f"3200123{n:03d}" for n in range(1000)
            if (1101 - sum(w * int(d) for w, d in zip(kv.LV_WEIGHTS, f"3200123{n:03d}"))) % 11 < 10
        )
        post_chk = (1101 - sum(w * int(d) for w, d in zip(kv.LV_WEIGHTS, post_p10))) % 11
        post = kv.validate_latvian_code(f"{post_p10[:6]}-{post_p10[6:]}{post_chk}")
        self.assertTrue(post["valid"])
        self.assertEqual(post["format"], "post-2017")
        self.assertIsNone(post["birth_date"])

    def test_estonian_and_lithuanian_two_tier_checksum(self):
        # Tier-1 remainder < 10: male born 1975-03-07
        p10 = "3750307012"
        r1 = sum(w * int(d) for w, d in zip(kv.EE_LT_W1, p10)) % 11
        self.assertLess(r1, 10)
        res = kv.validate_ee_lt_code(p10 + str(r1))
        self.assertTrue(res["valid"])
        self.assertEqual(res["birth_date"], "1975-03-07")
        self.assertEqual(res["sex"], "M")
        self.assertEqual(res["queries"]["prefix"], ["3750307", "3750307*"])

        # Find a 10-digit prefix whose tier-1 remainder is 10 to exercise tier-2 fallback
        tier2_p10 = next(
            f"4800101{n:03d}" for n in range(1000)
            if sum(w * int(d) for w, d in zip(kv.EE_LT_W1, f"4800101{n:03d}")) % 11 == 10
        )
        r2 = sum(w * int(d) for w, d in zip(kv.EE_LT_W2, tier2_p10)) % 11
        expected = r2 if r2 < 10 else 0
        res2 = kv.validate_ee_lt_code(tier2_p10 + str(expected))
        self.assertTrue(res2["valid"])
        self.assertEqual(res2["birth_date"], "1980-01-01")
        self.assertEqual(res2["sex"], "F")
        self.assertFalse(kv.validate_ee_lt_code(tier2_p10 + str((expected + 1) % 10))["valid"])

        # Invalid leading digit (7)
        self.assertFalse(kv.validate_ee_lt_code("78001010015")["valid"])

    def test_russian_individual_inn12(self):
        base10 = "7715123456"
        c11 = (sum(w * int(d) for w, d in zip(kv.RU_INN11, base10)) % 11) % 10
        c12 = (sum(w * int(d) for w, d in zip(kv.RU_INN12, base10 + str(c11))) % 11) % 10
        inn = base10 + str(c11) + str(c12)
        res = kv.validate_ru_inn12(inn)
        self.assertTrue(res["valid"])
        self.assertEqual(res["region_code"], "77")
        self.assertEqual(res["ifns_code"], "7715")
        self.assertFalse(kv.validate_ru_inn12(base10 + str(c11) + str((c12 + 1) % 10))["valid"])

    def test_digits_that_int_rejects_are_not_digits(self):
        # str.isdigit() accepts '²'; int() does not. Full-width digits are not a code either.
        for validate, raw in ((kv.validate_latvian_code, "1504521105²"), (kv.validate_ee_lt_code, "3750307012²"),
                              (kv.validate_ru_inn12, "50010073225²"), (kv.validate_latvian_code, "１５０４５２１１０５８")):
            res = validate(raw)
            self.assertFalse(res["valid"], raw)
            self.assertIn("digits", res["error"], raw)
        for raw in ("1504521105²", "50010073225²"):
            with self.assertRaisesRegex(ValueError, "unsupported code format"):
                kv.inspect_code(raw)

    def test_inspect_code_reaches_the_right_validator(self):
        lv_chk = (1101 - sum(w * int(d) for w, d in zip(kv.LV_WEIGHTS, "1504521105"))) % 11
        lv = f"150452-1105{lv_chk}"
        ee = "3750307012" + str(sum(w * int(d) for w, d in zip(kv.EE_LT_W1, "3750307012")) % 11)
        c11 = (sum(w * int(d) for w, d in zip(kv.RU_INN11, "7715123456")) % 11) % 10
        c12 = (sum(w * int(d) for w, d in zip(kv.RU_INN12, "7715123456" + str(c11))) % 11) % 10
        inn = "7715123456" + str(c11) + str(c12)

        def reached(raw, scheme):
            return [(r["scheme"], r["valid"]) for r in kv.inspect_code(raw, scheme)["results"]]

        self.assertEqual(reached(lv, "auto"), [("lv_personas_kods", True)])
        self.assertEqual(reached(f" {lv} ", "lv"), [("lv_personas_kods", True)])
        # Eleven bare digits fit both Baltic layouts, so auto runs both validators and says which one accepts.
        self.assertEqual(reached(ee, "auto"), [("lv_personas_kods", False), ("ee_isikukood_or_lt_asmens_kodas", True)])
        self.assertEqual(reached(lv.replace("-", ""), "auto"),
                         [("lv_personas_kods", True), ("ee_isikukood_or_lt_asmens_kodas", False)])
        for scheme in ("ee", "lt"):
            self.assertEqual(reached(ee, scheme), [("ee_isikukood_or_lt_asmens_kodas", True)])
        self.assertEqual(reached(ee, "lv"), [("lv_personas_kods", False)])
        self.assertEqual(reached(inn, "auto"), [("ru_inn_individual", True)])
        self.assertEqual(reached(inn, "ru-inn"), [("ru_inn_individual", True)])
        # An explicit scheme sends the input to that validator even when the layout belongs to another one.
        self.assertEqual(kv.inspect_code(inn, "lv")["results"][0]["error"], "expected 11 digits (DDMMYY-XXXXX)")
        self.assertEqual(kv.inspect_code(lv, "ru-inn")["results"][0]["error"], "expected 12 digits")
        self.assertEqual(kv.inspect_code(inn, "ee")["results"][0]["scheme"], "ee_lt_personal_code")

    def test_birth_date_to_baltic_prefixes(self):
        both = kv.build_date_code_queries("1948-11-05")
        self.assertEqual(both["latvia_pre_2017"]["periodika_lv"], ["051148*", "051148-1*"])
        self.assertEqual(both["latvia_pre_2017"]["vestnesis_lv"], ["051148"])
        self.assertEqual(both["estonia_lithuania"]["prefixes"], ["3481105", "4481105"])
        female = kv.build_date_code_queries("1895-02-20", sex="F")
        self.assertEqual(female["estonia_lithuania"]["prefixes"], ["2950220"])
        with self.assertRaises(ValueError):
            kv.build_date_code_queries("1750-01-01")

    def test_latvian_lithuanian_and_slavic_name_variants(self):
        lv = kv.build_name_variants("Bērziņš", given="Jānis", father_gen="Pētera")
        self.assertEqual(lv["language_mode"], "lv")
        self.assertIn("Bērziņu", lv["case_forms"])
        self.assertIn("Bērziņa", lv["counterpart_hypotheses"])
        self.assertIn("Berzinu", lv["diacritic_free"])
        self.assertIn("Behrsinsch", lv["interwar_old_orthography"])
        self.assertIn("Jāņa", lv["given_case_forms"])
        self.assertIn("Jāni Pētera d.", lv["latvian_patronymic_queries"])

        lt = kv.build_name_variants("Kazlauskienė")
        self.assertEqual(lt["language_mode"], "lt")
        self.assertIn("Kazlauskienę", lt["case_forms"])
        self.assertIn("Kazlauskas", lt["counterpart_hypotheses"])
        self.assertIn("Kazlauskiene", lt["diacritic_free"])

        ru = kv.build_name_variants("Ковалёв")
        self.assertEqual(ru["language_mode"], "slavic")
        self.assertIn("Ковалёву", ru["case_forms"])
        self.assertIn("Ковалев", ru["counterpart_hypotheses"])
        self.assertIn("Коваль", ru["counterpart_hypotheses"])
        self.assertIn("Ковалів", ru["counterpart_hypotheses"])

        stem = kv.build_name_variants("Ткач")
        self.assertIn("Ткачев", stem["counterpart_hypotheses"])
        self.assertIn("Ткачёв", stem["counterpart_hypotheses"])

    def test_slavic_surnames_in_j_get_real_forms_and_keep_the_letter(self):
        expected = {"Толстой": "Толстого", "Белый": "Белого", "Горький": "Горького", "Рыжий": "Рыжего",
                    "Долгий": "Долгого", "Хороший": "Хорошего", "Куцый": "Куцего",
                    "Гайдай": "Гайдая", "Цой": "Цоя", "Ковальський": "Ковальського",
                    "Кавальскі": "Кавальскага", "Навіцкі": "Навіцкага", "Іваноў": "Іванова",
                    "Козыраў": "Козырава"}
        for surname, genitive in expected.items():
            res = kv.build_name_variants(surname)
            forms = res["case_forms"] + res["counterpart_hypotheses"]
            self.assertIn(genitive, res["case_forms"], surname)
            # Nothing is glued onto the whole word («Толстойа», «Іваноўов»).
            glued = {surname + end for end in ("а", "у", "ов", "ев", "ёв", "ів")}
            self.assertEqual(glued.intersection(forms), set(), surname)
            # й, і and ў are letters: no «Толстои» among the forms without diacritics.
            self.assertEqual(res["diacritic_free"], [], surname)
        self.assertIn("Толстая", kv.build_name_variants("Толстой")["counterpart_hypotheses"])
        for surname, instrumental in {"Крамской": "Крамским", "Сухой": "Сухим", "Большой": "Большим",
                                      "Толстой": "Толстым"}.items():
            self.assertIn(instrumental, kv.build_name_variants(surname)["case_forms"])
        # -ий and -ій cannot tell a noun (Палий) from an adjective (Яровий): both sets are listed.
        ambiguous = {"Яровий": ("Яровия", "Ярового", "Ярова"), "Палий": ("Палия", "Палого", "Палая"),
                     "Завгородний": ("Завгородния", "Завгороднего", "Завгородняя"),
                     "Задорожній": ("Задорожнія", "Задорожнього", "Задорожня")}
        for surname, (noun, adjective, feminine) in ambiguous.items():
            res = kv.build_name_variants(surname)
            self.assertIn(noun, res["case_forms"])
            self.assertIn(adjective, res["case_forms"])
            self.assertIn(feminine, res["counterpart_hypotheses"])
            self.assertIn(kv.AMBIGUOUS_J_NOTE, res["notes"])
        self.assertIn(kv.NOUN_J_NOTE, kv.build_name_variants("Бокий")["notes"])
        self.assertNotIn(kv.NOUN_J_NOTE, kv.build_name_variants("Ковальский")["notes"])
        # No row and no ending to add: -і, -ў, and the frozen genitives in -ых/-их. Дитрих is not one of them.
        for surname in ("Сухі", "Леў", "Черных", "Долгих", "Русских"):
            res = kv.build_name_variants(surname)
            self.assertEqual((res["case_forms"], res["counterpart_hypotheses"]), ([surname], []), surname)
        self.assertIn("Дитриха", kv.build_name_variants("Дитрих")["case_forms"])
        self.assertIn("Ковальська", kv.build_name_variants("Ковальський")["counterpart_hypotheses"])
        self.assertEqual(kv.strip_diacritics("Сергей Ковалёв, Ёлкин, Kovaļovs, Wałęsa, Їжак, Іваноў, 최"),
                         "Сергей Ковалев, Елкин, Kovalovs, Walesa, Їжак, Іваноў, 최")
        # й typed as и + combining breve stays й; a stress mark after a Cyrillic vowel goes.
        self.assertEqual(kv.strip_diacritics("Серге\u0438\u0306 Ива\u0301нов"), "Сергей Иванов")

    def test_lithuanian_softening_and_ius_surnames(self):
        self.assertEqual(kv.build_name_variants("Petraitis", lang="lt")["case_forms"],
                         ["Petraitis", "Petraičio", "Petraičiui", "Petraitį", "Petraityje"])
        self.assertIn("Gaidžio", kv.build_name_variants("Gaidys", lang="lt")["case_forms"])
        ius = kv.build_name_variants("Stankevičius")
        self.assertEqual(ius["case_forms"][1:3], ["Stankevičiaus", "Stankevičiui"])
        self.assertEqual(ius["counterpart_hypotheses"], ["Stankevičienė", "Stankevičiūtė"])
        self.assertIn("Stankevičius", kv.build_name_variants("Stankevičienė")["counterpart_hypotheses"])

    def test_language_is_marked_or_guessed_from_the_ending(self):
        def guess_notes(res):
            return [note for note in res["notes"] if "guessed" in note]

        # A marker letter or a Lithuanian-only suffix decides the language.
        for surname in ("Petraitis", "Čiurlionis", "Kairiūnas", "Kazlauskas", "Žilinskas", "Stankevičius",
                        "Abramavičius", "Kazlauskienė"):
            res = kv.build_name_variants(surname)
            self.assertEqual((res["language_mode"], guess_notes(res)), ("lt", []), surname)
        self.assertIn("Petraičio", kv.build_name_variants("Petraitis")["case_forms"])
        self.assertIn("Čiurlionio", kv.build_name_variants("Čiurlionis")["case_forms"])
        # Latvian surnames that end like the Lithuanian suffixes, and a Latvian letter before -us, stay Latvian.
        for surname in ("Virsaitis", "Ziedonis", "Ronis", "Zutis", "Kubiļus", "Bērziņš"):
            self.assertEqual(kv.build_name_variants(surname)["language_mode"], "lv", surname)
        # A bare ending is a guess: the forms are still built, and one note says how to override it.
        guessed = {"Sabonis": "lv", "Noreika": "lv", "Kowalska": "lv", "Tamme": "lv", "Schulze": "lv",
                   "Ozols": "lv", "Thomas": "lt", "Kraus": "lt", "Gaidys": "lt"}
        for surname, mode in guessed.items():
            res = kv.build_name_variants(surname)
            self.assertEqual(res["language_mode"], mode, surname)
            self.assertGreater(len(res["case_forms"]), 1, surname)
            self.assertEqual(len(guess_notes(res)), 1, surname)
            self.assertIn("--lang lv, lt or other", guess_notes(res)[0])
            self.assertIn(f"'{mode}'", guess_notes(res)[0])
            self.assertEqual(guess_notes(kv.build_name_variants(surname, lang=mode)), [], surname)
        for surname in ("Bērziņš", "Ковалёв", "Schmidt"):
            self.assertEqual(guess_notes(kv.build_name_variants(surname)), [], surname)
        other = kv.build_name_variants("Thomas", given="Hans", lang="other")
        self.assertEqual((other["language_mode"], other["case_forms"], other["counterpart_hypotheses"],
                          other["diacritic_free"], other["given_case_forms"]), ("other", ["Thomas"], [], [], ["Hans"]))

    def test_latvian_cluster_alternation_and_third_declension(self):
        # sn, zn, sl, zl and ln alternate as a pair in the genitive of -is nouns (alksnis, alkšņa).
        clusters = {"Alksnis": ("Alkšņa", "Alksņa"), "Lauznis": ("Laužņa", "Lauzņa"), "Kāpslis": ("Kāpšļa", "Kāpsļa"),
                    "Zizlis": ("Zižļa", "Zizļa"), "Vilnis": ("Viļņa", "Vilņa"), "Rokpelnis": ("Rokpeļņa", "Rokpelņa")}
        for surname, (genitive, half_changed) in clusters.items():
            forms = kv.build_name_variants(surname, lang="lv")["case_forms"]
            self.assertEqual(forms[:2], [surname, genitive])
            self.assertNotIn(half_changed, forms)
        for surname, genitive in {"Lācis": "Lāča", "Balodis": "Baloža", "Zaķis": "Zaķa", "Dzenis": "Dzeņa"}.items():
            self.assertEqual(kv.build_name_variants(surname, lang="lv")["case_forms"][1], genitive)
        self.assertIn("Jāņa", kv.build_name_variants("Bērziņš", given="Jānis")["given_case_forms"])
        # Third declension: the genitive equals the nominative, and no -a or -am is glued onto the u.
        self.assertEqual(kv.build_name_variants("Bērziņš", given="Ingus")["given_case_forms"],
                         ["Ingus", "Ingum", "Ingu", "Ingū"])
        mikus = kv.build_name_variants("Mikus", lang="lv")
        self.assertEqual((mikus["case_forms"], mikus["counterpart_hypotheses"]), (["Mikus", "Mikum", "Miku", "Mikū"], []))
        self.assertEqual(kv.build_name_variants("Kalns", lang="lv")["case_forms"],
                         ["Kalns", "Kalna", "Kalnam", "Kalnu", "Kalnā"])

    def test_latvian_and_language_edge_rules(self):
        # -aus is first declension (Blaua, Blauam), not the third-declension -us of Ingus and Alus.
        blaus = kv.build_name_variants("Blaus", lang="lv")
        self.assertEqual(blaus["case_forms"], ["Blaus", "Blaua", "Blauam", "Blauu", "Blauā"])
        self.assertEqual(blaus["counterpart_hypotheses"], ["Blaua", "Blaue"])
        self.assertEqual(kv.build_name_variants("Alus", lang="lv")["case_forms"], ["Alus", "Alum", "Alu", "Alū"])
        self.assertEqual(kv.latvian_old_orthography("Chomskis"), ["Chomskis"])
        # The Lithuanian suffix counts only at the end of the surname; a marker letter is not a guess.
        self.assertEqual(kv.build_name_variants("Petraitisons")["language_mode"], "lv")
        self.assertFalse([n for n in kv.build_name_variants("Ķirsis")["notes"] if "guessed" in n])

    def test_latvian_old_orthography_consonants(self):
        # Reform order of 30.12.1920: old s, z, tsch stood where z, c, č are written now; ch did not change.
        expected = {"Zariņš": ["Zarinsch", "Sarinsch"], "Ozols": ["Ozols", "Osols"], "Lācis": ["Lahcis", "Lahzis"],
                    "Lāča": ["Lahtscha"], "Čakste": ["Tschakste"], "Zaics": ["Zaics", "Saizs"],
                    "Cielēns": ["Ceelehns", "Zeelehns"], "Dzenis": ["Dzenis", "Dsenis"],
                    "Michelsons": ["Michelsons"], "Kalniņš": ["Kalninsch"]}
        for modern, old in expected.items():
            self.assertEqual(kv.latvian_old_orthography(modern), old, modern)
        for surname in ("Lācis", "Čakste", "Zariņš", "Krūmiņš"):
            old_forms = kv.build_name_variants(surname)["interwar_old_orthography"]
            self.assertEqual([form for form in old_forms if "č" in form.casefold()], [], surname)
        self.assertIn("Sarinam", kv.build_name_variants("Zariņš")["interwar_old_orthography"])
        self.assertIn("Lahtscha", kv.build_name_variants("Lācis")["interwar_old_orthography"])

    def test_double_surnames_are_read_both_ways(self):
        def double_notes(res):
            return [note for note in res["notes"] if note.startswith("Double surname")]

        rk = kv.build_name_variants("Римский-Корсаков")
        self.assertEqual(rk["case_forms"], [
            "Римский-Корсаков", "Римский-Корсакова", "Римский-Корсакову", "Римский-Корсаковым", "Римский-Корсакове",
            "Римского-Корсакова", "Римскому-Корсакову", "Римским-Корсаковым", "Римском-Корсакове"])
        self.assertEqual(rk["counterpart_hypotheses"][0], "Римская-Корсакова")
        self.assertNotIn("Римский-Корсакова", rk["counterpart_hypotheses"])
        self.assertIn("Римский-Корсаковъ", rk["counterpart_hypotheses"])
        self.assertEqual(len(double_notes(rk)), 1)
        self.assertIn("both listed", double_notes(rk)[0])
        # A woman's surname keeps a consonant-ending part unchanged: the stem hypotheses stay.
        self.assertEqual(kv.build_name_variants("Римская-Корсакова")["counterpart_hypotheses"],
                         ["Римский-Корсаков", "Римская-Корсак", "Римская-Корсаків", "Римская-Корсакь"])
        self.assertIn("Ковалев-Петров", kv.build_name_variants("Ковалёв-Петров")["counterpart_hypotheses"])

        lv = kv.build_name_variants("Kalniņa-Bērziņa")
        for form in ("Kalniņa-Bērziņas", "Kalniņas-Bērziņas", "Kalniņai-Bērziņai", "Kalniņā-Bērziņā"):
            self.assertIn(form, lv["case_forms"])
        self.assertIn("Kalniņš-Bērziņš", lv["counterpart_hypotheses"])
        self.assertIn("Kalninas-Behrsinas", lv["interwar_old_orthography"])
        self.assertEqual(kv.build_name_variants("Kalniņš-Bērziņš")["counterpart_hypotheses"], ["Kalniņa-Bērziņa"])
        # No counterpart changes the gender of one part only.
        mixed = {"Римский-Корсаков": "Римский-Корсакова", "Римская-Корсакова": "Римская-Корсаков",
                 "Голенищев-Кутузов": "Голенищев-Кутузова", "Кузьмина-Караваева": "Кузьмина-Караваев",
                 "Kalniņa-Bērziņa": "Kalniņa-Bērziņš", "Kalniņš-Bērziņš": "Kalniņš-Bērziņa",
                 "Толстая-Милославская": "Толстая-Милославский"}
        for surname, form in mixed.items():
            self.assertNotIn(form, kv.build_name_variants(surname)["counterpart_hypotheses"], surname)
        for surname in ("Голенищев-Кутузов", "Кузьмина-Караваева", "Kalniņa-Egle", "Kazlauskienė-Petraitienė"):
            self.assertTrue(kv.build_name_variants(surname)["counterpart_hypotheses"], surname)
        self.assertIn("Кузьмина-Караваів", kv.build_name_variants("Кузьмина-Караваева")["counterpart_hypotheses"])
        # A feminine part with no row of its own (Подгорная) has no known masculine form: nothing is built.
        for surname in ("Иванова-Подгорная", "Милославская-Толстая"):
            self.assertEqual(kv.build_name_variants(surname)["counterpart_hypotheses"], [], surname)
        self.assertIn(kv.FEMININE_NOTE, kv.build_name_variants("Нечуй-Левицкий")["notes"])
        self.assertIn("Liepas-Ozola", kv.build_name_variants("Liepa-Ozols", lang="lv")["case_forms"])

        # The first part of Бонч-Бруевич does not decline: the last-part-only forms stay.
        bonch = kv.build_name_variants("Бонч-Бруевич")
        self.assertEqual(bonch["case_forms"], ["Бонч-Бруевич", "Бонч-Бруевича", "Бонч-Бруевичу",
                                               "Бонча-Бруевича", "Бончу-Бруевичу"])
        self.assertEqual(bonch["counterpart_hypotheses"], ["Бонч-Бруевичев", "Бонч-Бруевичёв", "Бонч-Бруевичів"])
        # A part with no feminine form of its own stays as it is beside one that has it.
        self.assertEqual(kv.build_name_variants("Римский-Корсак")["counterpart_hypotheses"][0], "Римская-Корсак")
        self.assertNotIn("Римская-Корсаков", kv.build_name_variants("Римский-Корсак")["counterpart_hypotheses"])
        self.assertEqual(kv.build_name_variants("Гулак-Артемовский")["counterpart_hypotheses"][0], "Гулак-Артемовская")
        self.assertEqual(kv.build_name_variants("Liepa-Ozols", lang="lv")["counterpart_hypotheses"],
                         ["Liepa-Ozola", "Liepa-Ozole"])
        # Parts that do not line up case by case: only the last part is varied, and the note says so.
        for surname, forms in {"Мамин-Сибиряк": ["Мамин-Сибиряк", "Мамин-Сибиряка", "Мамин-Сибиряку"],
                               "Книппер-Чехова": ["Книппер-Чехова", "Книппер-Чеховой", "Книппер-Чехову"],
                               "Немирович-Данченко": ["Немирович-Данченко"]}.items():
            res = kv.build_name_variants(surname)
            self.assertEqual(res["case_forms"], forms)
            self.assertEqual(len(double_notes(res)), 1, surname)
            self.assertIn("only the last part", double_notes(res)[0])
        self.assertEqual(double_notes(kv.build_name_variants("Smith-Jones", lang="other")), [])

        # A surname without a hyphen, or with an empty part, goes the old way.
        plain = kv.build_name_variants("Корсаков")
        self.assertEqual(plain["case_forms"], ["Корсаков", "Корсакова", "Корсакову", "Корсаковым", "Корсакове"])
        self.assertEqual(plain["counterpart_hypotheses"], ["Корсакова", "Корсаковъ", "Корсак", "Корсаків", "Корсакь"])
        self.assertEqual(len(plain["notes"]), 1)
        self.assertEqual(kv.build_name_variants("Bērziņa", lang="lv")["counterpart_hypotheses"],
                         ["Bērziņs", "Bērziņis", "Bērziņš"])
        self.assertEqual(double_notes(kv.build_name_variants("Иванов-")), [])

    def test_cli_utf8_on_legacy_encoding_and_error_exit(self):
        # No -I here: isolated mode ignores PYTHONIOENCODING, and a UTF-8 locale would then hide a missing reconfigure.
        legacy = dict(os.environ, PYTHONIOENCODING="cp1252")
        proc = subprocess.run([sys.executable, str(SCRIPT), "--surname", "Lācis"], capture_output=True, env=legacy)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout.decode("utf-8"))
        self.assertIn("Lāča", data["case_forms"])
        self.assertIn("Lāce", data["counterpart_hypotheses"])

        other = subprocess.run([sys.executable, str(SCRIPT), "--surname", "Kraus", "--lang", "other"],
                               capture_output=True, env=legacy)
        self.assertEqual(other.returncode, 0, other.stderr)
        self.assertEqual(json.loads(other.stdout.decode("utf-8"))["case_forms"], ["Kraus"])

        ee = "3750307012" + str(sum(w * int(d) for w, d in zip(kv.EE_LT_W1, "3750307012")) % 11)
        for scheme, schemes in (("auto", ["lv_personas_kods", "ee_isikukood_or_lt_asmens_kodas"]),
                                ("ee", ["ee_isikukood_or_lt_asmens_kodas"]), ("lv", ["lv_personas_kods"])):
            run = subprocess.run([sys.executable, str(SCRIPT), "--code", ee, "--scheme", scheme],
                                 capture_output=True, env=legacy)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual([r["scheme"] for r in json.loads(run.stdout.decode("utf-8"))["results"]], schemes)

        bad = subprocess.run([sys.executable, "-I", str(SCRIPT), "--code", "123"], capture_output=True)
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(bad.stdout, b"")
        self.assertNotIn(b"Traceback", bad.stderr)


if __name__ == "__main__":
    unittest.main()
