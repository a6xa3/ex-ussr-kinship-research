#!/usr/bin/env python3
"""Find leads in the local source catalogue. No network or personal data needed."""

import argparse
import re
import sys
from collections import Counter
from pathlib import Path
from typing import NamedTuple

if __package__:
    from .archive_routes import archive_matches, jurisdiction_matches
    from .research_common import configure_utf8_stdio
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from archive_routes import archive_matches, jurisdiction_matches
    from research_common import configure_utf8_stdio

REFERENCES = Path(__file__).resolve().parents[1] / "references"
REGIONS = {
    "belarus": "Historical Belarus",
    "ukraine": "Historical Ukraine",
    "baltic": "Baltic states",
    "moldova": "Bessarabia and Moldova",
    "caucasus": "South Caucasus",
    "central-asia": "Central Asia",
}
# Not the parish: «приходилось», «приходят», «приходо-расходные книги», «Приходько».
# Ukrainian «приходи» (parishes) stays, so «и» counts only before another letter; so does «бесприходный».
PARISH = r"приход(?!и\w|[яь]|н?о[-‑–—]?расх)"
# Regular expressions: «военн» must not match inside «межвоенный», nor «могил» in «Могилёв».
HINTS = {
    "parish": ("parish", "church book", "метрик", "метрич", PARISH, "параф", "исповед", r"церковн\w+\s+книг(?!о)"),
    "revision": ("revision", "ревиз", "ревіз"),
    # Not «переписка», «переписок», «переписочный», «переписывать», «переписан». Ukrainian «переписами» and
    # «переписувач» (the enumerator) stay.
    "census": ("census", r"перепис(?!о[кч]|[кц]|а[нвлт]|ыва|ува(?!ч))"),
    "civil": ("civil registration", "civil record", "загс", "рацс", "гражданского состояния"),
    "periodicals": ("периодик", "газет", "вестник", "periodical", "newspaper", "епархиальн"),
    "cemetery": ("кладбищ", "захоронен", "некропол", r"могил(?![еёі]в)", "cemetery", "burial", "grave"),
    "military": (r"(?<![а-яё])военн", "войн", "арми", "военноплен", "military", "casualt", "award", "наград"),
    "repression": ("репресс", "депорт", "террор", "реабилит", "спецпосел", "repress", "deport"),
    "probate": ("наследств", "нотари", "судебн", "probate", "inheritance", "mantojum", "сенатские объявления"),
}
YEAR = re.compile(r"(?<!\d)([12]\d{3})(?:\s*[-–—]\s*([12]\d{3})(?!\d)|(?=\s+(?:г\.|год|р\.|рок)))")


class Row(NamedTuple):
    line: int
    grade: str
    label: str
    url: str
    raw: str


def regional_labels(text, region):
    labels = set()
    blocks = re.split(r"(?m)(?=^## )", text)
    for heading in (REGIONS[region] + ":", "Cross-regional routes"):
        block = next((b for b in blocks if b.startswith("## " + heading)), "")
        names = re.findall(r"(?m)^\|[^|\n]+\| *`([^`\n]+)` *\|([^|\n]*)", block)
        if not names:
            raise ValueError(f"missing regional routes for {heading}")
        # A third cell names the regions a shared route serves; "all" or no cell means every region.
        labels.update(name for name, served in names
                      if heading != "Cross-regional routes" or not served.strip()
                      or {region, "all"} & set(re.findall(r"[\w-]+", served)))
    return labels


def catalogue(text):
    for number, line in enumerate(text.splitlines(), 1):
        if not line.startswith("|"):
            continue
        fields = [part.strip() for part in line.split("|", 4)]
        if len(fields) == 5 and set(fields[1].split("/")) <= {"A", "B", "C"}:
            yield Row(number, fields[1], fields[2], fields[3], line)


def priority(row, record, year):
    """Rank textual hints only. Publication dates can differ from record dates."""
    match = any(re.search(word, row.raw.casefold()) for word in HINTS.get(record, ()))
    dated = year is not None and (
        f"({year})" in row.label or
        any(int(first) <= year <= int(last or first) for first, last in YEAR.findall(row.label.casefold()))
    )
    return match, dated


def check_labels(rows, labels):
    if labels and not labels <= {row.label for row in rows}:
        raise ValueError("unresolved route labels. Check regional-source-routes.md and seed-sources.md")


def search(rows, terms, record=None, year=None, labels=None):
    labels = labels or set()
    check_labels(rows, labels)
    if terms:
        # Keep matches outside the curated routes, including successor archives.
        terms = [term.casefold() for term in terms]
        hits = [row for row in rows if all(term in row.raw.casefold() for term in terms)]
    else:
        hits = [row for row in rows if row.label in labels]
    return sorted(hits, key=lambda row: (row.label in labels, priority(row, record, year)), reverse=True)


# Limited subject vocabulary for finding aids, separate from literal search.
STEMS = tuple(tuple(group.split()) for group in (
    "рукопис handwritten",
    "метрик метрич метрыч metryk",
    "лютеран лютэран lutheran luterā",
    "ранен поранен паранен wounded",
    "погибш загибл загінул",
    "еврей єврей яўрэй jewish",
    "перепись переписи переписн перапіс census",
    "прізвищ фамили прозвішч surname",
    "газетир газетір",
    "газет періодик периодик newspaper",
    "сповідальн исповедн исповедальн",
    "опек опік guardianship",
    "підкине підкину підкид подкид foundling",
    "таблиц табліц table",
    "переселен resettl",
    "розшифров расшифров транскрипц transcript",
    "волонтер volunteer",
    "копии копий копія копії копій copies",
    "приход параф parish parafi",
    "ревиз ревіз рэвіз revision",
    "купец купц купеч merchant",
    "эваку еваку evacu",
    "партизан партызан partisan",
    "подполь підпіл",
    "советск радянськ савецк soviet",
    "военноплен військовополон ваеннапалон пленн полонен",
    "лагер табор",
    "шталаг шталаґ stalag",
    "захорон похован пахаван burial grave",
    "медальон медальйон",
    "наград награжд нагород узнагарод award",
    "отряд загін атрад detachment",
    "моряк флот navy naval sailor",
    "картотек",
    "ветеран veteran",
    "репресс репрес рэпрэс repression",
    "георгиев георгіїв",
    "генеалогічн генеалогическ генеалагічн genealogical",
    "потер втрат casualt losses",
))
PLACES = tuple(tuple(group.split()) for group in (
    "беларус белорус білорус belarus",
    "украин україн украін ukrain",
    "росси росій расій russia",
    "ленинград ленінград leningrad",
    "томск томськ tomsk",
    "москв москов moscow",
    "мурман murmansk",
    "саратов saratov",
    "норвег норвез norway norwegian",
    "харьков харків kharkiv kharkov",
    "могилев магілеў могильов mogilev mahilio",
    "минск мінск minsk",
    "гродн гродзен гарадзен grodn hrodn",
    "полтав палтаў poltav",
    "волын волин volyn volhyn",
    "шаргород sharhorod shargorod",
    "киев київ києв kyiv kiev",
    "львів львов lviv lwów lwow",
    "джурин dzhuryn dzhurin",
    "ямпольск ямпільськ yampil",
    "винниц вінниц вінниччин vinnyts",
    "казахстан қазақстан kazakhstan",
    "латви латві latvia latvij",
    "курск курськ kursk",
    "одесс одеса одеси одесі одеськ odesa odessa",
    "подолия подолии поділл подільськ podoli",
    "литва литвы литве литов litwa lithuan",
    "вильнюс вільнюс vilnius wilno wilnie wilna вильно вильна",
    "узбек ўзбек uzbek",
    "ташкент тошкент toshkent tashkent",
    "тульск тула тулы туле тулу tula",
    "днепропетров дніпропетров dnipropetrov",
    "воронеж воронез voronezh",
))
PLACE_KEYS = {group[0] for group in PLACES} | {"рига"}
COUNTRY_HINTS = {"вильнюс": "литва", "ташкент": "узбек"}
# The fork's other regions: countries, capitals, and the governorates and oblasts of 1914.
# The value names the countries whose finding aids such a place also suggests.
# Inflected forms stand where a bare stem is another word: Грузино, Бессарабка, Молдаванка, «ревел».
# The first group that takes a word wins: «казахстан» stays with upstream's group above,
# and «эриванск» comes before «эриван».
REGIONAL_PLACES = {
    "эстон эстлянд eesti estoni estland": "",
    "таллин ревель ревеля ревелю ревеле tallinn reval": "эстон",
    "тарту дерпт tartu dorpat": "эстон",
    "лифлянд ліфлянд livland livoni": "латви эстон",
    "курлянд kurland courland": "латви",
    "ковенск ковенськ ковно каунас kaunas kowno": "литва",
    "виленск віленск віленськ": "литва беларус",
    "lietuv": "литва",
    "молдов молдави молдаві молдавск молдавськ moldov moldavi": "",
    "бессараби бессарабі бессарабск бессарабськ bessarabi basarabi": "молдов украин",
    "кишинев кишинэу chișinău chişinău chisinau kishinev": "молдов",
    "грузия грузии грузию грузией грузинск georgia საქართველო": "",
    "тбилис тифлис tbilis tiflis": "грузия",
    "кутаис kutais": "грузия",
    "армени армян armeni հայաստան": "",
    "эриванск": "армени азербайджан",
    "ереван эриван yerevan erevan erivan": "армени",
    "азербайджан azerbaijan azərbaycan": "",
    "елисаветпол елизаветпол elisavetpol elizavetpol": "азербайджан армени",
    "кавказ закавказ caucas transcaucas": "",
    "казах қазақ kazakh": "казахстан",
    "алмат almat": "казахстан",
    "акмола акмолы акмоле акмолинск akmola akmolinsk": "казахстан",
    "семипалатинск semipalatinsk": "казахстан",
    "тургай turgai turgay": "казахстан",
    "кыргыз kyrgyz": "",
    # Before 1925 «киргизы» and the Киргизская АССР meant the Kazakhs and their land.
    "киргиз kirghiz kirgiz": "кыргыз казахстан",
    "бишкек пишпек bishkek": "кыргыз",
    "таджик тоҷик tajik tadzhik tadjik": "",
    "душанбе сталинабад dushanbe stalinabad": "таджик",
    "туркмен türkmen turkmen": "",
    "ашхабад ашгабат асхабад ashgabat ashkhabad": "туркмен",
    "туркестан turkestan": "",
    "семиреч semirech": "казахстан кыргыз",
    "сырдарь сырдари syrdar": "казахстан узбек",
    "самарканд samarkand": "узбек таджик",
    "ферган fergan": "узбек кыргыз таджик",
    "закасп transcasp": "туркмен казахстан",
    # Places of the rows about Chernihiv, Stavropol, the Kuban, Bryansk and Sverdlovsk. For the first form
    # of four groups concepts() reads the city or region itself: Черниговка and Кубанка are villages,
    # Свердлов and Kubanychbek are names, «Свердловский РВК» stood in Moscow, and another Stavropol stood
    # on the Volga. The other forms are prefixes, as everywhere in this vocabulary.
    "черниговгород черниговск черниговщин чернігівськ чернігівщин": "",
    "ставропольгород": "",
    "кубанькрай кубанск краснодар krasnodar екатеринодар yekaterinodar ekaterinodar": "",
    "брянск bryansk": "",
    "свердловскгород екатеринбург yekaterinburg ekaterinburg": "",
    # A row about the Hungarian army is about another place: it led «Chernihiv military casualty lists».
    # Inflected forms: Венгерово is a village and Венгеров a surname. MNL is the National Archives of Hungary:
    # its rows «MNL: …» name no other word of the group.
    "венгрия венгрии венгрию венгрией венгерск угорщин hungar magyar mnl": "",
}
PLACES += tuple(tuple(group.split()) for group in REGIONAL_PLACES)
PLACE_KEYS |= {group.split()[0] for group in REGIONAL_PLACES} | {"баку"}
COUNTRY_HINTS.update({group.split()[0]: countries for group, countries in REGIONAL_PLACES.items() if countries})
COUNTRY_HINTS["баку"] = "азербайджан"
# The country of the places above that COUNTRY_HINTS does not name. A row whose title names it, or Russia,
# is not about another place; unlike COUNTRY_HINTS, this adds no country to the question.
HOME = {**dict.fromkeys("могилев минск гродн".split(), "беларус"), **dict.fromkeys(
    "харьков полтав волын шаргород киев львів джурин ямпольск винниц одесс подолия днепропетров черниговгород".split(),
    "украин"), "рига": "латви", **dict.fromkeys(
    "ленинград томск москв мурман саратов курск тульск воронеж брянск свердловскгород кубанькрай ставропольгород".split(),
    "росси")}
# Places whose records lie together: a town and its governorate, the republics of Turkestan, the republics
# and the northern regions of the Caucasus.
NEAR = {"брянск": "черниговгород",
        **dict.fromkeys("шаргород джурин ямпольск винниц".split(), "подолия"),
        **dict.fromkeys("узбек казахстан кыргыз таджик туркмен".split(), "туркестан"),
        **dict.fromkeys("грузия армени азербайджан кубанькрай ставропольгород".split(), "кавказ")}
# A row about either place of a pair is not about another place for a question about the other.
PAIRS = [*HOME.items(), *NEAR.items(),
         *((place, country) for place, hint in COUNTRY_HINTS.items() for country in hint.split())]
# The last five are keys that stand for a country and are not themselves a value of COUNTRY_HINTS or HOME.
COUNTRIES = (set(" ".join(COUNTRY_HINTS.values()).split()) | set(HOME.values())
             | {"норвег", "венгрия", "lietuv", "казах", "киргиз"})
STEMS += (("депорт", "deport"),)
# "confession lists" are «исповедные ведомости». No wider pairs: in this catalogue «владелец» is the owner
# of a site, «истори…» stands in sixty rows of every kind, and «полк» takes the surname Полковников.
STEMS += (("сповідальн", "confession"),)
# A record type beside a town: «Riga Holocaust» led with the cemeteries of Riga.
STEMS += (("холокост", "голокост", "holocaust", "шоа", "shoah"),)
# The record types and topics the vocabulary knows, with the phrases concepts() reads as one word; any
# other word of a question is a word like any other.
TOPICS = {group[0] for group in STEMS} | {"пмв", "пропавшие", "описи", "памятныекнижки", "спбведомости"}
VOCABULARY = STEMS + PLACES
IGNORE = set("для или как где ищу найти искать про год года книги книг кнігі предка архив архивов "
             "область области області губернии губерния без под году какой the for and records during name unknown".split())
# «era» is an English word in a query and the Estonian code ERA in a label; «pan» is Polish «Mr» and the academy PAN.
IGNORE |= {"сср", "асср", "ssr", "era", "pan"}
# «уезд» names no place, yet few rows have the word, so it would choose the row. «повіт» stays: only Ukrainian rows have it.
IGNORE |= set("уезд уезда уезду уезды уездов уездам уездом уездные уездным уездных uyezd uezd".split())
# Notes of the newer rows are in English, and a word that few rows have chooses the row: «Riga marriage
# records» led with the Krasnodar archive. English words that say little of a record are left out of a query.
# "village" and "returns" stay: they are parts of «village soviet» and «revision returns».
IGNORE |= {"town", "district", "districts", "history", "histories", "historical", "marriage", "marriages"}


def concepts(text):
    text = text.casefold().replace("ё", "е")
    # Keep an explicit fond number as a clue. A bare number might be a year,
    # inventory, file or folio. The same fond number can recur in other archives.
    fond_pattern = (r"\b(?:фонд[ауі]?|ф\.|fonds?)\s*№?\s*((?:[^\W\d_]-)?\d+)\b"
                    r"(?!\s*[-–—]\s*\d|-\w|\s+(?:года|годов|року|років)\b|\s+гг?\.)")
    fonds = re.findall(fond_pattern, text)
    if fonds:
        text = re.sub(fond_pattern, " ", text)
    # Match inventory inflections without counting описание / описання.
    text = re.sub(r"\b(?:опис(?:ь|и|ей|ью|ям|ями|ях|у|ів|ом|ам|ами|ах)?|inventor(?:y|ies))\b", "описи", text)
    text = re.sub(r"\b(?:r[iī]gas?|риг[аеуи]|ригой|рижск\w*)\b", "рига", text)
    # Too short for prefixes: «баку» would take Бакулин, «алма» would take алмаз.
    text = re.sub(r"\b(?:bak[uı]|бакин(?:ск|ц)\w*)\b", "баку", text)
    text = re.sub(r"\b(?:алма[-‐‑–— ]ат(?:[аыеу]|ой|ою|инск\w*)|alma[-‐‑–— ]ata)\b", "алматы", text)
    text = re.sub(r"\b(сыр|syr)[-‐‑–—](?=дар|dar)", r"\1", text)
    text = re.sub(r"\b(?:чернигов(?:[аеу]|ом)?|черніг(?:ів|ов[аіу]|овом)|chernihiv|chernigov)\b", "черниговгород", text)
    text = re.sub(r"\b(?:кубан(?:ь|и|ью)|kuban)\b", "кубанькрай", text)
    # Not the Stavropol of Samara governorate, now Tolyatti. Not «Свердловском»: that is also «в Свердловском районе».
    text = re.sub(r"\b(?:ставропол(?:ь[ея]?|[яею]|ем)(?![\s(‐‑–—-]*(?:на[\s‐‑–—-]*волге|самар|симбирск|волжск))"
                  r"|stavropol(?![\s(-]*(?:on[\s-]*volga|na[\s-]*volge|samara)))\b", "ставропольгород", text)
    text = re.sub(r"\b(?:свердловск[аеу]?|sverdlovsk)\b", "свердловскгород", text)
    # A region by its adjective, and the newspaper's title in any case: the mark is added and the words stay,
    # so what met them before still does.
    text = re.sub(r"\bставропольск\w+\s+(?:кра[йяюе]|краем|губерни\w+)", r"\g<0> ставропольгород", text)
    text = re.sub(r"\bсвердловск\w+\s+обл\w*", r"\g<0> свердловскгород", text)
    text = re.sub(r"\b(?:санкт[-‐‑–— ]?)?петербургск\w+\s+ведомост\w+", r"\g<0> спбведомости", text)
    text = re.sub(r"\bпамятн\w* книж(?:к\w*|ек)\b", "памятныекнижки", text)
    # Distinguish the governorate from the town of Подольск near Moscow.
    text = re.sub(r"\bподольск\w*\s+губерни\w*", "подолия", text)
    text = re.sub(r"\b(?:parish|baptism(?:al)?) (?:registers?|records?|books?)\b", "метрики приход", text)
    # One topic: two would outrank the place asked for.
    text = re.sub(r"\bцерковн\w+\s+книг(?:[аиуе]|ой|ою|ам|ами|ах)?\b", "метрики", text)
    # The same in the English notes of the newer rows: «Digitized church books» of Raduraksti.
    text = re.sub(r"\bchurch (?:registers?|records?|books?)\b", "метрики", text)
    text = re.sub(r"\b(?:пропа(?:л[аи]?|вш\w*) без вести|без вести пропавш\w*|missing in action|зник\w* безвісти)\b",
                  "пропавшие", text)
    text = re.sub(r"\b(?:перв\w* миров\w*|перш\w* світов\w*|world war (?:i|one|1)|wwi|ww1)\b", "пмв", text)
    text = re.sub(r"\b(?:prisoners? of war|pows?|плен[ауе]?)\b", "военнопленные", text)
    text = re.sub(r"\bcamps?\b", "лагеря", text)
    # Match common place forms such as Новомосковского / Новомосковский
    # and Бабайковке / Бабайковка without changing the displayed spelling.
    text = re.sub(r"(?<=\w)(ск|ськ)(?:ий|ій|ого|ому|ом|им|ая|ой|ую|а|ої)\b", r"\1", text)
    text = re.sub(r"(?<=\w)(овк|івк)(?:а|и|е|у|ой|ою)\b", r"\1", text)
    text = re.sub(rf"\b(?!{PARISH})приход\w*", " ", text)
    words = set(re.findall(r"[^\W\d_]{3,}", text))
    topics = {next((group[0] for group in VOCABULARY if word.startswith(group)), word) for word in words}
    return topics | {"fond:" + number for number in fonds}


read_archive = archive_matches


def archive_matches(catalogue, reference, context="", bare=True):
    """The call-number reader with this vocabulary of places: «ЦГА РК» is not «ЦГА Москвы»."""
    return read_archive(catalogue, reference, context, lambda text: concepts(text) & PLACE_KEYS, bare)


def visible_text(body):
    """Keep link captions without treating shared file names as place names."""
    body = re.sub(r"\]\([^)]*\)", "]", body)
    return re.sub(r"https?://\S+|\S+\.md\b", "", body)


def suggestions(rows, terms, record, year, labels):
    """Rank overlapping topics and places, including leads outside the selected regions."""
    check_labels(rows, labels)
    wanted = concepts(" ".join(terms)) - IGNORE
    # Also look for country-level finding aids. A hit does not establish local coverage.
    wanted.update(country for city, countries in COUNTRY_HINTS.items() if city in wanted
                  for country in countries.split())
    # A call number alone is a question too: «ERA.R-2338.3.4» has no topic word.
    text = " ".join(terms)
    direct = archive_matches(rows, text, bare=False)
    area = jurisdiction_matches(rows, text, year, record)
    if not (wanted or direct or area):
        raise ValueError("supply a topic or place of at least three letters, or a labeled fond number")

    asked = wanted & PLACE_KEYS
    # Beside a place «lists» and «victims» say little of a record: alone they chose the Minsk book and USHMM.
    if asked:
        wanted -= {"list", "lists", "victim", "victims"}
    home = asked | {"росси"} | {side for pair in PAIRS if asked & set(pair) for side in pair}
    # A country alone is broad geography; with its town or governorate it is part of the place asked for.
    local = asked if asked - COUNTRIES else set()
    # The archives of Hungary hold the records of Transcarpathia; beside a town elsewhere in Ukraine a row
    # about Hungary is about another place.
    if not local and asked & {"венгрия", "украин"}:
        home |= {"венгрия", "украин"}
    hits = []
    counts = Counter()
    for row in rows:
        named = concepts(row.label)
        title = wanted & named
        body = visible_text(row.raw.split("|", 4)[-1])
        matched = title | (wanted & concepts(body))
        if matched:
            # A row about another place: its title names one and the row says nothing of the place asked for.
            # «Riga military casualty lists» led with «Книга памяти города Минска». The seat of an archive
            # in brackets, «РГВИА (Москва)», is not the place of its records.
            seat = re.fullmatch(r"[А-ЯЁІЇЄ]+ \([^()]+\)", row.label)
            elsewhere = bool(asked and not seat and named & PLACE_KEYS and not named & home and not matched & asked)
            # Beside a town, three kinds of rows stand before the others with as many words: about the town,
            # titled with its country or governorate, or with a record type of the vocabulary, «списки
            # раненых». A row that has only another word of the question, «полк», comes after them.
            # Of rows with the same record type, those of the first two kinds come first: «Могилев ревизские
            # сказки» led with the archive of Bashkortostan.
            about = bool(local and (matched & local or named & (home - {"росси"})))
            near = about or bool(local and matched & TOPICS)
            hits.append((row, matched, len(title), elsewhere, near, about))
            counts.update(matched)

    def score(hit):
        row, matched, title_hits, elsewhere, near, about = hit
        # Give place names a boost without letting a broad country outweigh
        # a much more specific record type (e.g. lists of wounded soldiers).
        rarity = -min(counts[word] if word in PLACE_KEYS else 2 * counts[word] for word in matched)
        return (not elsewhere, len(matched), near, rarity, about, row.label in labels, title_hits,
                priority(row, record, year))

    topic = [hit[0] for hit in sorted(hits, key=score, reverse=True)]
    return list(dict.fromkeys(direct + list(area) + topic))


def lookup(args):
    rows = list(catalogue((REFERENCES / "seed-sources.md").read_text(encoding="utf-8")))
    if args.lines:
        if args.terms or args.region or args.year or args.record or args.suggest:
            raise ValueError("use --lines alone with line numbers from the current shortlist")
        by_line = {r.line: r for r in rows}
        if not set(args.lines) <= by_line.keys():
            raise ValueError("unavailable line. Refresh the shortlist and check labels")
        return "Selected rows", [by_line[n] for n in dict.fromkeys(args.lines)]
    labels = set()
    if args.region:
        routes = (REFERENCES / "regional-source-routes.md").read_text(encoding="utf-8")
        for region in args.region:
            labels.update(regional_labels(routes, region))
    if args.suggest:
        hits = suggestions(rows, args.terms, args.record, args.year, labels)
        limit = args.limit or 10
        shown = hits[:limit]
        direct = archive_matches(shown, " ".join(args.terms), bare=False)
        areas = jurisdiction_matches(shown, " ".join(args.terms), args.year, args.record)
        hints = [f"{row.line} archive" if row in direct else f"{row.line} {areas[row][0]}"
                 for row in shown if row in direct or row in areas]
        note = ". Check jurisdiction leads " + ", ".join(hints) if hints else ""
        return f"Topic suggestions (partial matches, {len(hits)} candidates before limit){note}", shown
    scope = "Catalogue text" if args.terms else ", ".join(args.region) + " + shared routes only"
    return scope, search(rows, args.terms, args.record, args.year, labels)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suggest", action="store_true", help="rank partial topic/place matches with selected word variants")
    parser.add_argument("--limit", type=int, help="maximum suggestions to show (default 10)")
    parser.add_argument("terms", nargs="*", help="by default, literal substrings required in the same row, ignoring case")
    parser.add_argument("--region", choices=REGIONS, action="append",
                        help="repeat to combine regional and shared routes, or prioritize them in text searches")
    parser.add_argument("--record", choices=HINTS, help="rank keyword matches first")
    parser.add_argument("--year", type=int, help="prefer years in parentheses, years with a local suffix or a containing range in the title")
    parser.add_argument("--lines", type=int, nargs="+", help="read full rows by current shortlist line numbers")
    parser.add_argument("--full", action="store_true", help="include full catalogue rows with caveats and links")
    args = parser.parse_args()
    if args.limit is not None and (not args.suggest or args.limit < 1):
        parser.error("--limit requires --suggest and a positive number")
    if not (args.lines or args.region or args.terms) or any(not term.strip() for term in args.terms):
        parser.error("supply line numbers, a region or nonempty search terms")
    if args.year is not None and not 1000 <= args.year <= 2999:
        parser.error("expected a four-digit year from 1000 to 2999")
    try:
        scope, hits = lookup(args)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"{scope}: {len(hits)} leads (Q excluded). Check dates and jurisdiction. "
          "Check full rows, verification notes and actual coverage. A miss cannot establish absence.")
    for row in hits:
        value = row.raw if args.full or args.lines else f"{row.grade} | {row.label} | {row.url}"
        print(f"{row.line}: {value}")


if __name__ == "__main__":
    configure_utf8_stdio()
    main()
