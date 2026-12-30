"""Shared call-number and jurisdiction hints for the local catalogue."""
import re
from pathlib import Path


def normalize(text):
    return text.casefold().replace("ё", "е").replace("ї", "ї").replace("ѣ", "е").replace("ъ", "")


MINSK = "Национальный исторический архив Беларуси (Минск)"
GRODNO = "НИАБ в г. Гродно"
FOND_ID = r"(?:[^\W\d_]-)?\d+[^\W\d_]?"
FOND = FOND_ID + r"\b(?!\s*[-–—]\s*\w|\s+(?:(?:года|годов|року|років)\b|гг?\.))"
# The Latin «f.» is the fond of Lithuanian, Latvian and Estonian call numbers: «LVIA, f. 641».
LABEL = r"\b(?:ф(?:\.|\b)|f\.|фонд[ауі]?\b|fonds?\b)\s*(?:№\s*)?"
NUMBER = re.compile(LABEL + "(" + FOND + ")", re.I)
SEPARATOR = r"[\s.,:/;]*"
AFTER_CODE = re.compile(SEPARATOR + r"(?:" + LABEL + r")?(" + FOND + ")", re.I)
# A place between the code and the fond: «ДАЖО (Житомир), ф. 1», «ЦДАВО України (м. Київ), ф. 582».
# A bracket that holds a fond is not a place: «ЦДІАК (ф. 127, оп. 1012), 224 арк.».
PLACE = re.compile(r"^\s*(?:України\b\s*)?(?:\((?![^()]*" + LABEL + FOND_ID + r")[^()]+\))?", re.I)
# «LVIA 391-6-110»: fond, inventory and file written with hyphens.
TRIPLE = re.compile(SEPARATOR + FOND_ID + r"[-–—]\d+[-–—]\d")
KYIV = re.compile(r"\b(ЦДІАК)\b[\s.,:;]*(?:України\b)?[\s.,:;]*(?:м\.?\s+Київ\b)?", re.I)
GRODNO_OFFICE = re.compile(r"^\s*[,(-]?\s*(?:(?:в|у|ў)\s+)?(?:г\.\s*)?(?:гродн[оеа]|гарадні|hrodna|grodno)\b", re.I)


INVENTORY = re.compile(r"[\s.,:;]*(?:/|в?оп(?:\.|\b)|опись\b|опис\b|inventory\b)\s*№?\s*(\w+)", re.I)


def id_key(text):
    return text.casefold().lstrip("0") or "0"


def matching_fond(label, fond, inventory):
    for match in NUMBER.finditer(label):
        if match[1].casefold() == fond.casefold():
            other = INVENTORY.match(label[match.end():])
            if not (inventory and other) or id_key(inventory[1]) == id_key(other[1]):
                return True
    return False


SHARED = {
    "ГАСО": {"саратов": "саратов", "свердлов": "свердлов", "екатеринбург": "свердлов", "смоленск": "смоленск"},
    "ГАВО": {"вологд": "вологд", "владимир": "владимир", "волгоград": "волгоград", "воронеж": "воронеж"},
}


def region_names(code, text):
    return {name for stem, name in SHARED.get(code, {}).items() if re.search(r"\b" + stem, text, re.I)}


def regional_hits(code, text, rows):
    """Distinguish repositories with shared initials using explicit regional names."""
    names = region_names(code, text)
    return [row for row in rows if ("архив" in normalize(row.label) or NUMBER.search(row.label))
            and any(name in normalize(row.label) for name in names)]


# Archives whose codes begin unlike the Russian and Ukrainian ones. A reference has to write them
# in capitals: «era» is also a word.
OTHER_ARCHIVES = set("AAN AGAD ANA ANRM AOSPRM ARDA ARDTA CZA EAA EFA ERA ERAF HAA KAA KRVA LCVA LVA LVIA LVVA LYA MNL PDVA "
                     "АОПОРМ ГИААР ГИАНП НАА НАГ НАУЗ ОГАОО ОГАЧО ТЦДНИ ЦИАГ ЎЗМА ՀԱԱ".split())


def named(code, tail, rows, places):
    """«ЦГА РК» is not «ЦГА Москвы». Where a label names its repository after the acronym, a reference
    that gives a known place or an abbreviation before its fond or first number has to share it."""
    # shortcut: reads the 120 characters after the code, to a whole word, so a long text stays linear;
    # raise it if a reference ever puts more words than that between the code and its fond.
    near = re.match(r"(?s).{0,120}(?!\w)", tail)[0]
    lead = re.split(r"\d|\b(?:фонд\w*|fonds?|оп|опис\w*|дел[оа])\b", near, flags=re.I)[0]
    known = places(lead) if places else set()
    short = {word.casefold() for word in re.findall(r"[^\W\d_]{2,}", lead)
             if sum(c.isupper() for c in word) > 1} - {code.casefold()}
    if not (known or short):
        return rows
    kept = []
    for row in rows:
        found = re.search(r"\b" + re.escape(code) + r"\b", row.label, re.I)
        if found and re.match(r"\s+[А-ЯЁІЇЄҐ]", row.label[found.end():]) and not (
                known and known & places(row.label)
                or short & set(re.findall(r"[^\W\d_]+", row.label.casefold()))):
            continue
        kept.append(row)
    return kept


def archive_matches(catalogue, reference, context="", places=None, bare=True):
    """Match archive codes at word boundaries, never a fond number alone.

    places(text) returns the places a text names; find_sources passes its vocabulary.
    bare=False is for free text: «ERA», «LVA», «НАГ» are codes there only before a call number."""
    if not reference:
        return []
    reference = KYIV.sub(r"\1 ", reference)
    codes = {}
    for row in catalogue:
        for code in re.findall(r"\b[^\W\d_]{3,12}\b", row.label):
            if sum(c.isupper() for c in code) >= 2:
                codes.setdefault(code.upper(), []).append(row)
    result = []
    for match in re.finditer(r"\b[^\W\d_]{3,12}\b", reference):
        code = match[0].upper()
        code = {"НГАБ": "НИАБ", "NIAB": "НИАБ", "ДАЧГО": "ДАЧО"}.get(code, code)
        if code in {"НИАБГР", "НГАБГР", "NIABGR"}:
            result.extend(r for r in catalogue if r.label == GRODNO)
            continue
        tail = reference[match.end():]
        number = AFTER_CODE.match(tail)
        hits = codes.get(code, [])
        if code == "НИАБ" and GRODNO_OFFICE.match(tail):
            result.extend(r for r in hits if r.label == GRODNO)
            continue
        if code != "НИАБ" and not code.startswith(("ДА", "ЦД", "ЦГ", "ГА", "РГ", "ЦА", "НАР")) and not (
                code in OTHER_ARCHIVES and sum(c.isupper() for c in match[0]) > 1
                and (bare or number or AFTER_CODE.match(PLACE.sub("", tail)) or TRIPLE.match(tail))):
            continue
        hits = named(code, tail, hits, places)
        if code in SHARED:
            candidates = regional_hits(code, reference, hits) or regional_hits(code, context, hits)
            if candidates:
                hits = candidates
                tail = re.sub(r"^\s*\([^()]+\)", "", tail, count=1)
                number = AFTER_CODE.match(tail)
            else:
                hits = [r for r in hits if NUMBER.search(r.label)]
        elif not number:
            tail = PLACE.sub("", tail)
            number = AFTER_CODE.match(tail)
        if number:
            inventory = INVENTORY.match(tail[number.end():])
            result.extend(r for r in hits if matching_fond(r.label, number[1], inventory))
        if code == "НИАБ":
            result.extend(r for r in catalogue if r.label == MINSK)
        else:
            result.extend(r for r in hits if not NUMBER.search(r.label))
    return list(dict.fromkeys(result))


def jurisdiction_matches(rows, text, year, record):
    """Use dated, documented hints. More specific districts take precedence within a province."""
    if not text:
        return {}
    tokens = re.findall(r"[^\W\d_]+", normalize(text))
    table = Path(__file__).resolve().parents[1] / "references" / "jurisdictions.tsv"
    selected = {}
    for line in table.read_text(encoding="utf-8").splitlines()[1:]:
        area, level, first, last, kinds, places, destinations, source = line.split("\t")
        if year is not None and not int(first) <= year <= int(last):
            continue
        if record and record not in kinds.split():
            continue
        # Match adjacent name/unit pairs. Могилівський повіт Подільської губернії
        # must not join the name of the district to the governorate qualifier.
        groups = [tuple(group.split("|")) for group in places.split()]
        if not any(all(tokens[i + j].startswith(group) for j, group in enumerate(groups))
                   for i in range(len(tokens) - len(groups) + 1)):
            continue
        selected.setdefault(area, []).append((int(level), destinations, source))
    matches = {}
    for area, candidates in selected.items():
        best = max(item[0] for item in candidates)
        for level, destination, source in candidates:
            if level == best:
                for row in rows:
                    if row.label.startswith(destination):
                        matches.setdefault(row, (area, source))
    return matches
