"""Select archival text from an already scoped, private GEDCOM inventory."""
import re

if __package__:
    from . import archive_routes
    from .gedcom_sources import EVENTS
    from .research_common import fingerprint
else:
    import archive_routes
    from gedcom_sources import EVENTS
    from research_common import fingerprint

FIELDS = {"PAGE", "TITL", "TEXT", "NOTE", "SNOTE", "SOUR", "CALN", "_ARCHIVE", "_FOND", "_OPIS", "_DELO"}
# Require actual locator syntax. A bare year, surname, REFN or DGS number is not a call number.
TRIPLE = re.compile(r"(?<!\w)" + archive_routes.FOND_ID + r"/\d+\w?/\d+\w?\b", re.I)
UNCERTAIN = re.compile(r"\?|\b(?:или|либо|або|ці|возможно|предположительно|альбо|ймовірно|імовірно|магчыма|"
                       r"можливо|чи|помилков\w*|ошибочн\w*|неверн\w*|спростовано|опровергнуто|incorrect|rejected|"
                       r"неразборчиво|нерозбірливо|or|possibly|tentative|unclear|illegible|probably)\b", re.I)
URL = re.compile(r"\b(?:https?|ftp)://\S+", re.I)


# The archives of the other regions count in capitals only: «era» is also a word. Uzbekistan's two are
# written «НАУз» and «ЎзМА». «ЦГА РК», «ЦГИА СПб»: the letters that name the republic or the city stay with
# the code, and only with these two: «РГИА ДВ» is another archive than РГИА.
OTHER = "|".join(sorted(archive_routes.OTHER_ARCHIVES | {"НАУз", "ЎзМА"}, key=len, reverse=True))
ARCHIVE = re.compile(r"\b((?:(?i:да|га|цд|рг|цг|ца|нар|н[иг]а|niab)[^\W\d_]{0,10}|ЦГИ?А\s+[А-ЯЁ]{2}[а-яё]?\b|"
                     + OTHER + r"))[\s,.:;/]*$")
# «EAA.5100.1.378», «ERAF.129SM.1.12345», «LVIA 391-6-110»: these archives write a call number of three parts
# with no «f.»: fond, inventory, file. After a space the parts stand with hyphens, and a date is no call
# number: «LVVA 12.05.2019», «LVA 1941-06-14», «ERA 1920-1940-х годов». «LVIA 1262-1-12» is one: no month 14,
# no year 4011.
# shortcut: a call number that is also a date of 1500–2099 («EAA 1865-2-13») is not read, and a hyphened date
# with a two-digit year («LVA 25-03-49») or a phone number after a code still is; tighten the second
# pattern if a tree shows one.
CODE = r"\b(" + OTHER + ")"
DASH, MONTH, DAY, YEAR = "[–—-]", r"(?:0?[1-9]|1[0-2])", r"(?:0?[1-9]|[12]\d|3[01])", r"(?:1[5-9]|20)\d\d"
DATE = "(?:" + YEAR + DASH + MONTH + DASH + DAY + "|" + DAY + DASH + MONTH + DASH + YEAR + r")(?!\d)"
PLAIN = (re.compile(CODE + r"\.(" + archive_routes.FOND_ID + r"[^\W\d_]?)\.(\w+)\.\d"),
         re.compile(CODE + r"\s+(?!" + DATE + ")(" + archive_routes.FOND_ID + ")" + DASH + r"(\d\w*)" + DASH + r"\d"))


def same(flat, fond, found):
    """The labelled fond repeats the call number of three parts: «EAA.0031.1.5 (EAA, f. 31)»."""
    before = ARCHIVE.search(flat[:fond.start()])
    return (archive_routes.id_key(found[1]) == archive_routes.id_key(fond[1])
            and (not before or before[1] == found[0]))


def extract(item, events, pointers):
    path = item["path"]
    if not path or item["kind"] not in {"citation", "source_context", "note", "archive_text"}:
        return None
    tag = path[-1]["tag"]
    if tag not in FIELDS or item.get("redacted") or "[REDACTED" in item["value"]:
        return None
    value = URL.sub(" ", item["value"]).strip()
    if not value:
        return None
    flat = archive_routes.KYIV.sub(r"\1 ", " ".join(value.split()))
    flat = re.sub(r"\s*/\s*", "/", flat)
    # Saaga gives the frame of the page after the call number: «EAA.1295.1.754:163?19,717,1151,427,0».
    # After any other reference «?» stays an uncertain reading. The run is bounded: a long note stays linear.
    flat = re.sub(r"(\b(?:" + OTHER + r")\.[\w./-]{1,40}:\d+)\?\d+(?:,\d+){2,4}", r"\1", flat)
    # A Latin «f.» is a fond only after an archive code; elsewhere it is a folio: «f. 12v».
    fonds = [m for m in archive_routes.NUMBER.finditer(flat)
             if not m[0].casefold().startswith("f.") or ARCHIVE.search(flat, max(0, m.start() - 64), m.start())]
    fond = fonds[0] if fonds else None
    triple = TRIPLE.search(flat)
    if triple and re.fullmatch(r"(?:\d{1,2}/\d{1,2}/(?:\d{2}|\d{4})|\d{4}/\d{1,2}/\d{1,2})", triple[0]):
        prefix = ARCHIVE.search(flat[:triple.start()])
        if not prefix or not re.fullmatch(r"(?i)(?:н[иг]аб(?:гр)?|niab(?:gr)?|[гд]а[а-яіїє]{1,5}о|цдіак|ргиа)", prefix[1]):
            triple = None
    # Keep page-only references and titles attached to the original source path.
    # Never construct a new call number by concatenating neighboring clauses.
    plain = [found for shape in PLAIN for found in shape.findall(flat)]
    if not (fond or triple or plain or tag in {"PAGE", "TITL", "CALN"} or tag.startswith("_")):
        return None
    event = next((p for p in path if p["tag"] in EVENTS), None)
    origin = {"owner": item["owner"]["xref"], "type": item["owner"]["type"],
              "field": tag, "lines": [p["line"] for p in path]}
    if event:
        origin["event"] = event["tag"]
        origin["event_line"] = event["line"]
    source = next((p for p in path if p["tag"] == "SOUR"), None)
    if source:
        origin["citation_line"] = source["line"]
        if source["line"] in pointers:
            origin["source"] = pointers[source["line"]]
    if event and str(event["line"]) in events:
        origin["event_details"] = {k: v for k, v in events[str(event["line"])].items()
                                   if k in {"DATE", "PLAC", "TYPE"} and isinstance(v, str)}
    mixed = fond and triple and not fond.start() <= triple.start() < fond.end()
    # Two call numbers: also one of three parts beside a labelled fond of another number or archive.
    ambiguous = bool(UNCERTAIN.search(flat) or mixed or len(fonds) > 1 or len(TRIPLE.findall(flat)) > 1
                     or len(plain) > 1 or fond and plain and not same(flat, fond, plain[0]))
    reference = ""
    if not ambiguous and (triple or fond):
        start = (fond or triple).start()
        match = ARCHIVE.search(flat[:start])
        if match and len(match[1]) >= 3:
            # Keep prose and unrelated later references out of the matcher.
            if fond:
                opis = archive_routes.INVENTORY.match(flat[fond.end():])
                reference = match[1] + " ф. " + fond[1] + (" оп. " + opis[1] if opis else "")
            else:
                reference = match[1] + " " + triple[0]
    if not reference and not triple and plain and not ambiguous:
        # Written as a labelled call number, so that the catalogue row of the fond is found. Also when the
        # fond is repeated with no code before it: «EAA.1865.2.132 (фонд 1865, опись 2, дело 132)».
        reference = "{} ф. {} оп. {}".format(*plain[0])
    # A linked family event may belong to a different region from the current question.
    code = reference.partition(" ")[0].upper()
    place = value if archive_routes.region_names(code, value) else origin.get("event_details", {}).get("PLAC", "")
    return {"locator": value, "origin": origin, "ambiguous": ambiguous, "reference": reference,
            "shared": code in archive_routes.SHARED, "place": place}


def scoped_keys(leads, findings):
    """Use line numbers only to group fields within this snapshot.

    Compare the same owner, event occurrence and source use across exports.
    Keep the source identity and locator fields even in older inventories.
    """
    uses, events, identities = {}, {}, {}
    for item in findings:
        source = next((p for p in item["path"] if p["tag"] == "SOUR"), None)
        if source and item["kind"] in {"citation", "url", "file", "reference"}:
            identities.setdefault(source["line"], set()).add((item["path"][-1]["tag"], item["value"]))
    signatures = {line: fingerprint(sorted(values)) for line, values in identities.items()}
    for lead in leads:
        origin = lead["origin"]
        group = (origin["owner"], origin.get("event"), origin.get("event_line"), origin.get("citation_line"))
        uses.setdefault(group, []).append(lead)
    occurrences = {}
    for group, fields in uses.items():
        owner, tag, event_line, citation_line = group
        positions = events.setdefault((owner, tag), {})
        event = positions.setdefault(event_line, len(positions))
        source = fields[0]["origin"].get("source")
        identity = fingerprint([owner, tag, event, source, signatures.get(citation_line)])
        instance = occurrences.get(identity, 0)
        occurrences[identity] = instance + 1
        for lead in fields:
            lead["key"] = fingerprint([identity, instance, lead["locator"]])
