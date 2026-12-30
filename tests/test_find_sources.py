"""Offline search coverage and evidence boundaries for the local catalogue."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts import find_sources as finder


class FindSourcesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = (finder.REFERENCES / "seed-sources.md").read_text(encoding="utf-8")
        cls.routes = (finder.REFERENCES / "regional-source-routes.md").read_text(encoding="utf-8")
        cls.rows = list(finder.catalogue(cls.catalogue))

    def run_cli(self, *args, status=0):
        with tempfile.TemporaryDirectory() as case:
            cmd = [sys.executable, "-I", str(Path(finder.__file__).resolve()), *args]
            result = subprocess.run(cmd, cwd=case, capture_output=True)
            self.assertEqual(result.returncode, status, result.stderr)
            self.assertFalse(list(Path(case).iterdir()))
            return result.stdout.decode("utf-8").splitlines()

    def test_no_source_is_listed_twice(self):
        # The fork and the original can each add the same row: git then keeps both without a conflict.
        seen = [(row.label, row.url) for row in self.rows]
        self.assertEqual(sorted({pair for pair in seen if seen.count(pair) > 1}), [])

    def test_indexed_and_shared_routes_keep_all_locator_lines(self):
        for region, expected, other in (
            ("belarus", ["Janka", "Zhnivo", "СОДД", "Shappoff"], "UaRoots"),
            ("ukraine", ["Duck Inspector", "UaRoots", "ЦДІАК", "ДАДнО"], "Janka"),
        ):
            with self.subTest(region=region):
                _, *lines = self.run_cli("--region", region, "--record", "parish", "--year", "1888")
                short = "\n".join(lines)
                for label in expected + ["FamilySearch: каталог", "Geneteka", "Яндекс", "AGAD", "Кудинова",
                                         "Каталог сохранившихся переписных листов", "Архивные фонды Первой"]:
                    self.assertIn(label, short)
                self.assertNotIn(other, short)
                ids = {int(line.split(":")[0]) for line in lines}
                labels = finder.regional_labels(self.routes, region)
                self.assertEqual(ids, {r.line for r in self.rows if r.label in labels})
                self.assertEqual(len(lines), len(ids))

    def test_combined_shortlist_and_selected_details(self):
        pair = ("belarus", "ukraine")
        args = ["--region", "belarus", "--region", "ukraine"]
        lines = self.run_cli(*args)[1:]
        labels = set.union(*(finder.regional_labels(self.routes, r) for r in pair))
        self.assertCountEqual([line.split("|")[1].strip() for line in lines], labels)
        numbers = [line.split(":")[0] for line in lines if "Janka" in line or "UaRoots" in line]
        self.assertEqual(len(numbers), 2)
        details = self.run_cli("--lines", *numbers, numbers[0])[1:]
        self.assertEqual(details, [n + ": " + self.catalogue.splitlines()[int(n) - 1] for n in numbers])
        quarantine = next(i for i, line in enumerate(self.catalogue.splitlines(), 1)
                          if line.startswith("| B/Q"))
        for bad in ([str(quarantine)], ["0"], ["--region", "belarus"]):
            self.assertEqual(self.run_cli("--lines", *numbers, *bad, status=2), [])

    def test_extended_regions_and_record_hints_resolve_cleanly(self):
        expectations = (
            ("baltic", "periodicals", ["periodika.lv", "DEA / DIGAR", "Onomastika", "Cemety.lt"]),
            ("moldova", "repression", ["Национальное агентство архивов Молдовы", "Deportari.org"]),
            ("caucasus", "periodicals", ["Ивериели", "tert.nla.am", "Кавказский календарь"]),
            ("central-asia", "repression", ["КазНЭБ", "Узархив"]),
        )
        for region, record, markers in expectations:
            with self.subTest(region=region, record=record):
                lines = self.run_cli("--region", region, "--record", record)[1:]
                joined = "\n".join(lines)
                for marker in markers + ["FamilySearch: каталог", "Яндекс", "Архивные фонды Первой"]:
                    self.assertIn(marker, joined)
                # A shared route appears only for the regions its row in the routes file names.
                for shared in ("Geneteka", "AGAD", "Каталог сохранившихся переписных листов"):
                    self.assertEqual(shared in joined, region == "baltic", shared)
                self.assertNotIn("Кудинова", joined)
                expected_labels = finder.regional_labels(self.routes, region)
                self.assertCountEqual([line.split("|")[1].strip() for line in lines], expected_labels)
        shared_rows = [line.split("|") for line in self.routes.split("## Cross-regional routes")[1].splitlines()
                       if "`" in line]
        self.assertTrue(shared_rows)
        for cells in shared_rows:
            with self.subTest(route=cells[2].strip()):
                served = set(cells[3].replace(",", " ").split())
                self.assertTrue(served and served <= set(finder.REGIONS) | {"all"})

        def hinted(record, text):
            row = next(finder.catalogue("| A | {} | url | note |".format(text)))
            return finder.priority(row, record, None)[0]

        for hint, text in (("periodicals", "Губернские газеты"), ("cemetery", "Братские могилы"),
                           ("military", "Военно-исторический архив"), ("repression", "Списки депортации"),
                           ("probate", "Наследственные дела"), ("census", "Переписные листы"),
                           ("census", "Итоги переписей"), ("census", "Матеріали перепису 1897 р."),
                           ("census", "За переписами 1897 і 1926 рр."), ("census", "Списки переписувачів"),
                           ("parish", "Приходские книги"), ("parish", "Списки приходов"),
                           ("parish", "Приходи Полтавської єпархії"), ("parish", "Церковноприходская школа"),
                           ("parish", "Бесприходное духовенство")):
            with self.subTest(hint=hint):
                self.assertTrue(hinted(hint, text))
                self.assertTrue(self.run_cli("--record", hint, "http")[1:])
        for hint, text in (("military", "Межвоенную прессу и послевоенные списки"),
                           ("cemetery", "Могилёвская губерния, Могилев и Могилів-Подільський"),
                           ("census", "Наводки на переписку и дела переписок; не переписывайте, списки переписаны"),
                           ("census", "Переписочный журнал"), ("census", "Переписувати та переписати"),
                           ("census", "У переписці"), ("parish", "Формы приходилось искать, приходя в архив"),
                           ("parish", "Приходо-расходные книги"), ("parish", "Приходно-расходные книги"),
                           ("parish", "Приходорасходные книги"), ("parish", "Приходо–расходные книги"),
                           ("parish", "Фонд Приходько"), ("parish", "Приходить и приходит")):
            with self.subTest(false_match=text):
                self.assertFalse(hinted(hint, text))
        # The topic vocabulary of --suggest reads the parish the same way.
        self.assertNotIn("приход", finder.concepts("формы приходилось искать, приходо-расходные книги"))
        for text in ("метрики приходов", "приходские списки", "приходи Полтавської єпархії"):
            with self.subTest(topic=text):
                self.assertIn("приход", finder.concepts(text))

    def test_region_cells_scope_shared_routes_only(self):
        routes = ("## Central Asia: x\n| q | `A` | see also Latvia |\n"
                  "## Cross-regional routes\n| q | `B` | central-asia |\n| q | `C` | baltic |\n| q | `D` | all |\n")
        # A third cell in a regional block is a note, not a filter; a hyphenated region name is one token.
        self.assertEqual(finder.regional_labels(routes, "central-asia"), {"A", "B", "D"})

    def test_literal_search_beyond_routes_preserves_full_rows(self):
        lines = self.run_cli("--region", "belarus", "--full", "ниаб", "1781")[1:]
        actual = [line.split(": ", 1)[1] for line in lines]
        self.assertTrue(any("Могилёвская" in line for line in actual))
        self.assertCountEqual(actual, [row.raw for row in self.rows
                                       if "ниаб" in row.raw.casefold() and "1781" in row.raw])
        self.assertEqual(len(self.run_cli("no-such-source[.*]")), 1)

    def test_quarantine_including_mixed_classes_is_never_returned(self):
        text = "| A/B | ok | url | note |\n| B/Q | risk | url | note |\n| Q | risk | url | note |"
        rows = list(finder.catalogue(text))
        self.assertEqual([r.label for r in rows], ["ok"])
        self.assertFalse(finder.search(rows, ["risk"]))
        with self.assertRaises(ValueError):
            finder.search(rows, [], labels={"ok", "risk"})
        with self.assertRaises(ValueError):
            finder.regional_labels(self.routes.split("## Cross-regional")[0], "ukraine")

    def test_year_and_record_hints_only_reorder(self):
        text = """| A | НИАБ, ф. 1781 | url | Verified 1897 г. |
| A | Census 1897 г. | url | other |
| B | Фонд | url | Ревізії |
| B | Ревизии 1780–1782 | url | note |"""
        rows = list(finder.catalogue(text))
        self.assertEqual(finder.search(rows, ["url"], "revision", 1781),
                         [rows[3], rows[2], rows[0], rows[1]])
        self.assertEqual(finder.search(rows, ["url"], year=1897)[0], rows[1])
        self.assertFalse(finder.priority(rows[0], None, 1781)[1])
        self.assertTrue(finder.priority(rows[3], None, 1782)[1])
        self.assertFalse(finder.priority(rows[3], None, 1783)[1])
        publication = rows[0]._replace(label="Справочная книга (1913)")
        self.assertTrue(finder.priority(publication, None, 1913)[1])
        self.assertFalse(finder.priority(publication, None, 1914)[1])

    def test_local_handwriting_route(self):
        for region in ("ukraine", "belarus"):
            labels = finder.regional_labels(self.routes, region)
            for query in ("рукописи фамилия", "рукописные метрики фамилии", "пошук прізвищ у рукописних метриках",
                          "handwritten parish registers surname"):
                with self.subTest(region=region, query=query):
                    hits = finder.suggestions(self.rows, [query], None, None, labels)
                    self.assertTrue(any("deephoard.org" in row.url and row.label in labels
                                        for row in hits[:3]), [r.label for r in hits[:3]])

    def test_suggest_ranks_topics_and_places_without_changing_literal_lookup(self):
        examples = [
            ("Россия метрики Воронеж", None, "tilda.ws/russia_am"),
            ("Россия метрики Тула", None, "tilda.ws/russia_nya"),
            ("WorldCat библиотеки", None, "search.worldcat.org"),
            ("ревизские сказки купцов Москвы", None, "svrt.ru/naydenov/"),
            ("региональные генеалогические общества", None, "r-g-f.ru/contact"),
            ("метрычныя кнігі Магілёў", "belarus", "tilda.ws/belarus"),
            ("метричні книги Дніпропетровська область", "ukraine", "tilda.ws/ukraine"),
            ("Бабайківка парафія", "ukraine", "otkudarodom.ua"),
            ("архив Мурманска", None, "aisdafmo.gov-murman.ru"),
            ("партизани України", "ukraine", "memory-book.ua"),
            ("prisoner of war camps Belarus", "belarus", "Lager%20Belarus_ru.pdf"),
            ("ветеран Бессмертный полк", None, "polkrf.ru"),
            ("награды партизан", "belarus", "nagrady-partizan"),
            ("солдатский медальон", None, "imena-iz-soldatskih-medalonov"),
            ("військовополонені в Норвегії", None, "krigsgraver.no"),
            ("WWI losses", None, "1914.svrt.ru"),
            ("георгиевский кавалер", None, "1914-4.htm"),
            ("из Ленинграда эвакуировали в Томск", None, "tomica.ru/evacuated"),
            ("из Ленинграда эвакуировали в Томск", None, "evacuation.spbarchives.ru"),
            ("Село Бабайковка Новомосковского уезда", "ukraine", "otkudarodom.ua"),
            ("военные моряки описи флота", None, "rgavmf.ru"),
            ("партизанское движение награждение отряда", None, "nagrady-partizan"),
            ("картотека эвакуированных", None, "evacuation.spbarchives.ru"),
            ("эвакуированные Саратов", None, "forum.vgd.ru"),
        ]
        for query, region, expected in examples:
            with self.subTest(query=query, expected=expected):
                labels = finder.regional_labels(self.routes, region) if region else set()
                hits = finder.suggestions(self.rows, [query], None, None, labels)
                self.assertTrue(any(expected in row.url for row in hits[:5]))
        self.assertFalse(finder.search(self.rows, ["из Ленинграда эвакуировали в Томск"]))

    def test_suggestions_for_mixed_languages_and_destinations(self):
        examples = [
            ("метрычныя кнігі Гродзенскай губерні", "niab-grodno.by"),
            ("перапіс насельніцтва Беларусі", "metrics.tilda.ws/perepis1897"),
            ("Lithuanian Jewish records", "litvaksig.org"),
            ("погибшие красноармейцы", "obd-memorial.ru"),
            ("латвийские церковные книги", "raduraksti.arhivi.lv"),
            ("шлюб на Полтавщині", "e-resource.poltava.archives.gov.ua"),
            ("Lutheran baptism registers in Riga", "raduraksti.arhivi.lv"),
            ("про купцов в памятных книжках Томска", "nlr.ru/elibrarypro/memo/RA5888/"),
            ("картки поранених у російській армії", "gwar.mil.ru"),
            ("Evacuation to Tashkent", "evacuation.archive.uz"),
            ("metryki parafii w Wilnie", "epaveldas.lt"),
            ("Купечество в Одессе", "archive.od.gov.ua"),
            ("парафії Поділля", "dahmo.gov.ua"),
            ("Підпілля та партизани", "memory-book.ua"),
            ("ревизии Курской губернии", "archive.rkursk.ru"),
            ("revision lists Minsk", "niab.by"),
            ("Soviet POWs in German captivity", "stsg.de"),
            ("Hungarian POW in Soviet custody", "mnl.gov.hu"),
        ]
        for query, domain in examples:
            with self.subTest(query=query):
                hits = finder.suggestions(self.rows, [query], None, None, set())
                self.assertTrue(any(domain in r.url for r in hits[:3]), hits[:3])
        self.assertFalse(finder.concepts("Подольск") & finder.concepts("Поділля"))
        self.assertEqual(finder.concepts("перапіс"), finder.concepts("census"))
        self.assertFalse(finder.concepts("перапіс") & finder.concepts("переписка"))

    def test_suggestions_know_the_places_of_every_region(self):
        # One row per country, and three places of their own: a hint adds countries, it replaces nothing.
        names = ("Эстония Латвия Литва Беларусь Украина Молдова Грузия Армения Азербайджан Казахстан Кыргызстан "
                 "Таджикистан Туркменистан Узбекистан Ковно Кавказ Туркестан").split()
        rows = list(finder.catalogue("".join(f"| A | {name} | url | |\n" for name in names)))
        places = {
            "Эстония": "Эстонская ССР, Estonia, Estland, Эстляндская губерния, Eesti, Таллинн, Tallinn, Ревель, из Ревеля, "
                       "к Ревелю, в Ревеле, Ревельский уезд, Reval, Тарту, Дерпт, Tartu, Dorpat",
            "Латвия": "Курляндская губерния, Kurland, Courland",
            "Эстония Латвия": "Лифляндская губерния, Ліфляндская губерня, Livland, Livonia",
            "Литва": "Lietuvos",
            "Литва Ковно": "Ковенская губерния, Ковенська губернія, Ковно, Каунас, Kaunas, Kowno",
            "Литва Беларусь": "Виленская губерния, Віленская губерня, Віленська губернія",
            "Молдова": "Молдавская ССР, Молдавська РСР, Молдавия, Молдавія, Moldova, Moldavia, Кишинёв, Кишинэу, "
                       "Kishinev, Chisinau, Chişinău, Chișinău",
            "Молдова Украина": "Бессарабия, Бессарабии, Бессарабию, Бессарабией, Бессарабская губерния, Бессарабія, "
                               "бессарабська, Bessarabia, Basarabia",
            "Грузия": "Грузию, Грузией, Грузинская ССР, საქართველო, Georgia, Тбилиси, Tbilisi, Тифлисская губерния, "
                      "Tiflis, Кутаисская губерния, Kutaisi",
            "Армения": "Армению, Армянская ССР, Հայաստան, Armenian, Ереван, Эривань, Erevan, Yerevan, Erivan",
            "Армения Азербайджан": "Эриванская губерния, Елисаветпольская губерния, Елизаветполь, Elisavetpol, "
                                   "Elizavetpol",
            "Азербайджан": "Azərbaycan, Azerbaijani, Baku, Bakı, Бакинская губерния, бакинцы",
            "Кавказ": "Кавказа, Кавказский край, Caucasus, Закавказье, Transcaucasia",
            "Казахстан": "Казахская ССР, Kazakh SSR, қазақ, Алматы, Almaty, Алма-Ата, из Алма-Аты, в Алма-Ате, "
                         "в Алма-Ату, Алма-Атою, под Алма-Атой, Алма Ата, Алма‑Ата, Алма‐Ата, Алма–Ата, Алма—Ата, "
                         "Alma-Ata, Alma Ata, Alma–Ata, Алма-Атинская область, Акмолинская область, Акмола, из Акмолы, "
                         "Akmola, Akmolinsk, Семипалатинская область, Semipalatinsk, Тургайская область, Тургай, "
                         "Turgai, Turgay",
            "Кыргызстан": "Кыргызская Республика, Kyrgyz, Пишпек, Бишкек, Bishkek",
            "Казахстан Кыргызстан": "Киргизская ССР, киргизы, Kirghizia, Kirgizia, Семиреченская область, Semirechye",
            "Таджикистан": "Таджикская ССР, Тоҷикистон, Tadzhikistan, Tadjikistan, Tajik, Душанбе, Dushanbe, "
                           "Сталинабад, Stalinabad",
            "Туркменистан": "Туркмения, Türkmenistan, Turkmen, Ашхабад, Асхабад, Ашгабат, Ashkhabad, Ashgabat",
            "Туркестан": "Туркестанский край, Turkestan",
            "Казахстан Туркменистан": "Закаспийская область, Transcaspian",
            "Казахстан Узбекистан": "Сыр-Дарьинская область, Сыр‑Дарья, Сыр–Дарья, Сырдарьинская область, "
                                    "Сырдария, Syr-Darya, Syrdarya",
            "Таджикистан Узбекистан": "Самаркандская область, Samarkand",
            "Кыргызстан Таджикистан Узбекистан": "Ферганская область, Fergana",
        }
        for expected, queries in places.items():
            for query in queries.split(", "):
                with self.subTest(place=query):
                    found = {row.label for row in finder.suggestions(rows, [query], None, None, set())}
                    self.assertEqual(found, set(expected.split()))
        keys = {group[0] for group in finder.PLACES}
        self.assertEqual(finder.PLACE_KEYS, keys | {"рига", "баку"})
        for place, hinted in finder.COUNTRY_HINTS.items():
            self.assertTrue(set(hinted.split()) <= keys - set(finder.COUNTRY_HINTS) and place in finder.PLACE_KEYS, place)
        self.assertTrue(finder.concepts("Грузия, Баку и Алма-Ата") >= {"грузия", "баку", "алмат"})
        for other in ("Грузино", "грузили", "Georgiev", "Бессарабка", "Молдаванка", "Кишинцев", "ревел", "revolution",
                      "Тартаковский", "Ковнер", "Виленкин", "Курлов", "Кутаев", "Бакулин", "Bakunin", "Baker", "Baki",
                      "Бакина", "Кабакинский", "Казань", "казаки", "алмаз", "Алма Атаева", "Акмолдаев", "Тургенев",
                      "Turganov", "Семирадский", "Самара", "Фергюсон", "сыр, Дарья", "Сыр Дарья Ивановна", "сыр-бор"):
            self.assertFalse(finder.concepts(other) & finder.PLACE_KEYS, other)
        # The catalogue's own rows for the region lead its routes.
        for query, region, site in (
                ("Эстляндская губерния", "baltic", "ra.ee"), ("Ковенская губерния", "baltic", "epaveldas.lt"),
                ("Бессарабия", "moldova", "arhiva.gov.md"), ("Тифлисская губерния", "caucasus", "archive.gov.ge"),
                ("Бакинская губерния", "caucasus", "milliarxiv.gov.az"), ("Закавказье", "caucasus", "prlib.ru/item/417311"),
                ("Казахская ССР", "central-asia", "cga.kz"), ("Семиреченская область", "central-asia", "archive.kg")):
            with self.subTest(query=query):
                labels = finder.regional_labels(self.routes, region)
                routed = [row.url for row in finder.suggestions(self.rows, [query], None, None, labels)
                          if row.label in labels]
                self.assertTrue(any(site in url for url in routed[:3]), routed[:3])

    def test_topics_in_the_wording_of_the_regional_rows(self):
        rows = list(finder.catalogue("| A | LVA: депортированные 14.06.1941 | url | |\n"
                                     "| A | Saaga | url | сканы церковных книг |\n"
                                     "| A | Департамент полиции | url | церковный староста, церковная книгопечатня, "
                                     "перепись СССР, списки из Молдавской ССР |\n"
                                     "| A | Эстония | url | |\n"))
        self.assertEqual([finder.priority(row, "repression", None)[0] for row in rows], [True, False, False, False])
        self.assertEqual([finder.priority(row, "parish", None)[0] for row in rows], [False, True, False, False])
        for query in ("депортация", "deported"):
            self.assertEqual(finder.suggestions(rows, [query], None, None, set()), rows[:1], query)
        for query in ("метрические книги", "церковные  книги", "церковною книгою", "parish registers"):
            self.assertEqual(finder.suggestions(rows, [query], None, None, set()), rows[1:2], query)
        for query in ("Эстонская ССР", "Эстонская АССР", "Estonian SSR"):
            self.assertEqual(finder.suggestions(rows, [query], None, None, set()), rows[3:], query)
        self.assertEqual(finder.suggestions(rows, ["СССР"], None, None, set()), rows[2:3])
        # «ERA» in the Estonian label is a code. As an English word it says nothing.
        for query in ("Soviet era", "Stalin era Georgia"):
            self.assertFalse([row.label for row in finder.suggestions(self.rows, [query], None, None, set())
                              if "Rahvusarhiiv" in row.label], query)
        # A church-book query for a place without such rows still leads with the place.
        hits = finder.suggestions(self.rows, ["церковные книги Ташкент"], None, None, set())
        self.assertTrue(all("tashkent" in row.raw or "Ташкент" in row.raw for row in hits[:2]),
                        [row.label for row in hits[:2]])

    def test_words_that_name_nothing_do_not_pick_the_row(self):
        def leads(query, labels=frozenset()):
            return [row.label for row in finder.suggestions(self.rows, [query], None, None, set(labels))]

        # «уезд» is no place: with or without it the query is the same query.
        for form in "уезд уезда уезду уезды уездов уездам уездом уездные уездным уездных uyezd uezd".split():
            self.assertEqual(leads(f"Бобруйск {form} метрические книги"), leads("Бобруйск метрические книги"), form)
        for region, query in (("belarus", "Бобруйский уезд ревизские сказки"), ("moldova", "Оргеевский уезд ревизские сказки")):
            labels = finder.regional_labels(self.routes, region)
            self.assertIn(leads(query, labels)[0], labels, query)
        # «повіт» is kept: only Ukrainian rows have the word, so it points to them.
        self.assertNotEqual(leads("Ніжинський повіт метричні книги"), leads("Ніжинський метричні книги"))
        # «PAN» in a label is an academy. As a Polish form of address it says nothing.
        self.assertEqual(leads("pan Kowalski Wilno"), leads("Kowalski Wilno"))

    def test_places_of_the_newer_rows(self):
        rows = list(finder.catalogue("| A | Державний архів Чернігівської області | url | |\n"
                                     "| A | Архив | url | Chernihiv church books |\n"
                                     "| A | Государственный архив Ставропольского края | url | Kuban Cossack Host |\n"
                                     "| A | Государственный архив Краснодарского края | url | Екатеринодар |\n"
                                     "| A | Государственный архив Брянской области | url | |\n"
                                     "| A | Государственный архив Свердловской области | url | |\n"
                                     "| B | Указатели к «Санктпетербургским ведомостям» | url | |\n"
                                     "| A | Сканы «Санктпетербургских ведомостей» | url | |\n"
                                     "| A | Архивы Самарской области | url | Ставрополь-на-Волге, Ставропольский уезд |\n"
                                     "| A | Архивы Москвы | url | Свердловский район, Кубанка |\n"
                                     "| A | Вятские епархиальные ведомости | url | |\n"))

        def found(query):
            return [rows.index(row) for row in finder.suggestions(rows, [query], None, None, set())]

        for queries, expected in ((("Чернигов", "в Чернигове", "Чернігів", "у Чернігові", "Chernihiv", "Chernigov", "Черниговская губерния",
                                    "Черниговщина", "Чернігівщина"), {0, 1}),
                                  (("Ставрополь", "в Ставрополе", "Ставрополье", "Stavropol"), {2}),
                                  (("Кубань", "на Кубани", "Кубанская область", "Kuban", "Краснодар", "Krasnodar", "Екатеринодар",
                                    "Yekaterinodar", "Ekaterinodar"), {2, 3}),
                                  (("Брянск", "Bryansk"), {4}),
                                  (("Екатеринбург", "Свердловск", "в Свердловске", "Yekaterinburg", "Ekaterinburg", "Sverdlovsk"), {5}),
                                  # The other Stavropol, a district of another city and a village keep their own rows.
                                  (("Ставрополь-на-Волге", "Ставрополь на Волге", "Ставрополь Самарской губернии"), {8}),
                                  (("Кубанка",), {9})):
            for query in queries:
                self.assertEqual(set(found(query)), expected, query)
        # A region by its adjective leads with its own row and loses nothing the adjective met before.
        for query, first, others in (("Ставропольский край", 2, {8}), ("Ставропольская губерния", 2, {8}), ("Ставропольского", None, {2, 8}),
                                     ("Свердловская обл.", 5, {9}), ("Свердловской области", 5, {9}), ("Свердловской", None, {5, 9}),
                                     ("в Свердловском районе", None, {5, 9})):
            hits = found(query)
            self.assertEqual(set(hits), others | ({first} if first is not None else set()), query)
            if first is not None:
                self.assertEqual(hits[0], first, query)
        # The newspaper by its title in any case, with or without «Санкт»; no other «ведомости».
        for query in ("Санктпетербургские ведомости", "Санкт-Петербургских ведомостей", "С.-Петербургские ведомости", "Петербургские ведомости"):
            self.assertLessEqual({6, 7}, set(found(query)), query)
            self.assertTrue(all("Санктпетербургск" in row.label
                                for row in finder.suggestions(self.rows, [query], None, None, set())[:2]), query)
        self.assertEqual(found("ведомостей"), [7])
        for other in ("Вятские епархиальные ведомости", "Санкт-Петербургские епархиальные ведомости"):
            self.assertNotIn("спбведомости", finder.concepts(other), other)
        for region in ("Ставропольский край", "Ставропольского края", "Ставропольским краем", "Ставропольская губерния",
                       "Свердловская обл.", "Свердловской области"):
            self.assertTrue(finder.concepts(region) & finder.PLACE_KEYS, region)
        self.assertNotIn("ставропольгород", finder.concepts("Ставропольская Краснодарская епархия"))
        for place in ("Чернигов", "Ставрополь", "Кубань", "Брянск", "Свердловск"):
            self.assertTrue(finder.concepts(place) & finder.PLACE_KEYS, place)
        # A village, a name or an office that begins like one of these places is not the place.
        for word in ("Черниговка", "Чернігівка", "Chernihivka", "Кубанка", "Кубанцев", "Кубанин", "Kubanka", "Kubanov", "Kubanychbek",
                     "Свердлова", "Свердловка", "Свердловский РВК", "в Свердловском районе", "Sverdlovsky", "Ставропольцев", "Stavropolsky",
                     "Ставрополь-на-Волге", "Ставрополь (на Волге)", "Ставрополь Самарской губернии", "Ставропольский уезд",
                     "Ставрополь Симбирской губернии", "Ставрополь Волжский", "Stavropol-on-Volga", "Stavropol-na-Volge",
                     "Stavropol Samara"):
            self.assertFalse(finder.concepts(word) & finder.PLACE_KEYS, word)

    def test_english_words_of_the_newer_notes(self):
        for word in ("confession", "confessional", "исповедные"):
            self.assertEqual(finder.concepts(word), {"сповідальн"}, word)
        # No wider pairs: a surname is not the word it begins like, and a common word is not a record.
        for word in ("Полковников", "Казаченко", "Дворянкин", "владелец", "исторический", "nazwisk", "Polishchuk"):
            self.assertTrue(finder.concepts(word).isdisjoint(group[0] for group in finder.VOCABULARY), word)

        def leads(query):
            return finder.suggestions(self.rows, [query], None, None, set())

        # Words that say little of a record leave the query as it is without them.
        for word in ("town", "district", "districts", "history", "histories", "historical", "marriage", "marriages"):
            self.assertEqual(leads(f"Minsk {word} census"), leads("Minsk census"), word)
        # These two are parts of a record's name and stay.
        for word in ("village", "returns"):
            self.assertNotIn(word, finder.IGNORE)

    def test_ukrainian_routes_by_question_without_provider_names(self):
        labels = finder.regional_labels(self.routes, "ukraine")
        cases = [
            ("переселенці прізвище", "https://koreni.org.ua/"),
            ("пошук прізвища в українських таблицях", "https://koreni.org.ua/"),
            ("Волинь нагородження селян", "442.uagenealogy.com"),
            ("ЦДІАК ф. 442", "442.uagenealogy.com"),
            ("історія села Київщина", "mistok.wiki"),
            ("Podolia Sharhorod", "sharhoroots.koreni.org.ua"),
            ("волонтерські копії справ Україна", "sites.google.com/view/covidscansharing"),
            ("Ukrainian machine transcriptions", "nyshporka.online/supriaha"),
            ("Голубівка Бердичівський повіт", "nyshporka.online/supriaha"),
            ("Голинчинцы", "sharhoroots.koreni.org.ua"),
            ("ф. Р-6478", "https://koreni.org.ua/"),
        ]
        for query, url in cases:
            with self.subTest(query=query):
                hits = finder.suggestions(self.rows, [query], None, None, labels)
                self.assertTrue(any(url in row.url and row.label in labels for row in hits[:5]),
                                [row.label for row in hits[:5]])

    def test_household_case_and_press_routes(self):
        labels = finder.regional_labels(self.routes, "ukraine")
        for query, site in [
            ("Джурин Ямпольский уезд Подолия ревизские сказки", "davio.gov.ua"),
            ("Подолия исповедные росписи", "davio.gov.ua"),
            ("Киевская губерния подкидыши опека", "archium.cdiak.archives.gov.ua"),
            ("Kyiv guardianship", "ck.archives.gov.ua"),
            ("другий шлюб зникнення першої дружини", "archium.cdiak.archives.gov.ua"),
            ("киевские газеты 1906", "commons.wikimedia.org"),
            ("газети Києва 1906", "commons.wikimedia.org"),
            ("Рада Київ 1906", "Category:Rada,_1906"),
            ("Львів періодика", "libraria.ua"),
            ("Поділля Ямпільський повіт ревізькі казки", "ДАХмО/226/79"),
            ("Kyiv newspapers", "libraria.ua"),
        ]:
            with self.subTest(query=query):
                hits = finder.suggestions(self.rows, [query], None, None, labels)
                self.assertTrue(any(site in row.url and row.label in labels for row in hits[:3]),
                                [row.label for row in hits[:3]])

    def test_press_search_preserves_gazetteers_and_separates_guardianship(self):
        labels = finder.regional_labels(self.routes, "ukraine")
        for word in ("газетир", "газетир містечок"):
            hits = finder.suggestions(self.rows, [word], None, None, labels)
            self.assertIn("jewishgen.org", hits[0].url)
        self.assertFalse(finder.concepts("газетир") & finder.concepts("газеты"))
        self.assertFalse(finder.concepts("Guardian newspaper") & finder.concepts("опіка"))
        self.assertEqual(finder.concepts("Києва"), finder.concepts("Київ"))

    def test_explicit_fond_numbers_are_not_dates_or_global_ids(self):
        rows = list(finder.catalogue(
            "| A | Перший фонд 1924 | url | Опис 1 |\n"
            "| A | Інший | url | Ф. № 1924 |\n"
            "| B | Series | url | 1924 г., фонд 19240 |\n"
            "| B | Даты | url | Описание фонда 1924–1925 годов |\n"
            "| B | Дати | url | Матеріали фонду 1924 року |\n"
            "| B | Справи | url | Ф. 1924-а |\n"
            "| A | Other | url | [ref](fonds-1924.md) |\n"
        ))
        for term in ("ф.1924", "фонду 1924", "fond 1924"):
            self.assertEqual(finder.suggestions(rows, [term], None, None, set()), rows[:2])
        self.assertEqual(finder.suggestions(rows, ["Інший fond 1924"], None, None, set()), rows[1::-1])
        self.assertEqual(finder.search(rows, ["1924"]), rows)
        with self.assertRaises(ValueError):
            finder.suggestions(rows, ["1924"], None, None, set())

    def test_keep_fond_prefix_and_original_script(self):
        self.assertEqual(finder.concepts("ф. Р-5372"), finder.concepts("фонду № р-5372"))
        for other in ("ф. 5372", "ф. И-5372", "ф. P-5372"):
            self.assertFalse(finder.concepts("ф. Р-5372") & finder.concepts(other))

    def test_inventory_inflections_are_not_descriptions(self):
        for word in ("опис", "опись", "описей", "описів", "описами", "inventories"):
            self.assertEqual(finder.concepts(word), finder.concepts("описи"))
        self.assertFalse(finder.concepts("описание описання") & finder.concepts("опис"))

    def test_specific_records_can_outrank_broad_geography(self):
        rows = list(finder.catalogue(
            "| A | Birth records | url | Россия |\n"
            "| A | Parish books | url | Россия |\n"
            "| B | Census | url | Россия |\n"
            "| B | Casualties | url | Списки раненых |\n"
        ))
        hits = finder.suggestions(rows, ["wounded soldiers Russia"], None, None, set())
        self.assertEqual(hits[0], rows[-1])

    def test_missing_in_action_is_a_phrase_and_not_a_conflict(self):
        for term in ("зник безвісти", "пропал без вести", "без вести пропавшие", "missing in action"):
            hits = finder.suggestions(self.rows, [term], None, None, set())
            urls = [row.url for row in hits[:5]]
            for site in ("obd-memorial.ru", "pamyat-naroda.ru", "1914.svrt.ru"):
                self.assertTrue(any(site in url for url in urls), (term, urls))
        hits = finder.suggestions(self.rows, ["пропала без вести в Первую мировую"], None, None, set())
        self.assertIn("1914.svrt.ru", hits[0].url)

    def test_suggestions_match_captions_but_not_shared_reference_paths(self):
        rows = list(finder.catalogue(
            "| B | Some region | url | See [route](regions-uzbekistan.md) and `other-uzbekistan.md` |\n"
            "| A | Index | url | [Узбекистан](regions.md) |\n"
        ))
        self.assertEqual(finder.suggestions(rows, ["Uzbekistan"], None, None, set()), rows[1:])
        self.assertEqual(finder.search(rows, ["uzbekistan"]), rows[:1])

    def test_suggestions_distinguish_partial_matches_and_expand_original_rows(self):
        args = ["--suggest", "пленные", "Норвегия", "--limit", "2"]
        header, *hits = self.run_cli(*args)
        self.assertIn("partial matches", header)
        self.assertEqual(len(hits), 2)
        self.assertIn("krigsgraver.no", hits[0])
        ids = [line.split(":")[0] for line in hits]
        self.assertEqual(self.run_cli(*args, "--full")[1:], self.run_cli("--lines", *ids)[1:])
        self.assertEqual(len(self.run_cli("--suggest", "unmatchedtopichere")), 1)

    def test_suggestions_ignore_urls_and_quarantine(self):
        text = ("| B | Index | https://example.org/stalag | See https://example.org/stalag |\n"
                "| B/Q | Stalag | link | note |\n| Q | POW | link | note |\n"
                "| A | Шталаг | link | note |\n| B | Power | link | note |")
        rows = list(finder.catalogue(text))
        hits = finder.suggestions(rows, ["stalag POW POW"], None, None, set())
        self.assertEqual([r.label for r in hits], ["Шталаг"])
        with self.assertRaises(ValueError):
            finder.suggestions(rows, ["stalag"], None, None, {"Stalag"})

    def test_bad_arguments_do_not_dump_the_catalogue(self):
        for args in ([], [" "], ["--region", "unknown"], ["Janka", "--year", "18"],
                     ["Janka", "--limit", "2"], ["--suggest", "parish", "--limit", "0"],
                     ["--suggest", "--lines", "16"], ["--suggest", "1941"], ["--suggest", "--region", "ukraine"]):
            with self.subTest(args=args):
                self.assertEqual(self.run_cli(*args, status=2), [])


if __name__ == "__main__":
    unittest.main()
