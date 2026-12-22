#!/usr/bin/env python3
"""Read-only selection of existing case search-log rows for a research question."""

import argparse
import csv
import hashlib
import io
import json
import re
import sys
from pathlib import Path


if __package__:
    from .audit_evidence import split_ids
    from .research_common import bounded_file_bytes, configure_utf8_stdio, strip_diacritics
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from audit_evidence import split_ids
    from research_common import bounded_file_bytes, configure_utf8_stdio, strip_diacritics

MAX_LOG_BYTES = 32 * 1024 * 1024
REQUIRED = {"search_id"}
EXPECTED = {"target_person_ids", "research_goal", "query", "source_or_domain", "filters",
            "result_status", "artifact_ids", "blocker", "next_step"}

CHANNEL_RULES = (
    ("periodicals_gazettes", (
        "periodika", "vestnesis", "digar", "libraria", "svoboda-news", "tert.nla",
        "dspace.nplg", "riigi teataja", "газет", "вестник", "периодик", "известия",
        "епархиальн", "newspapers.com", "digi.kansalliskirjasto", "arcanum",
    )),
    ("state_corporate_courts", (
        "notariat", "нотариат", "egrul", "егрюл", "егрип", "data.gov", "ariregister",
        "ametlikud", "registrucentras", "egr.gov", "sudrf", "правосудие", "reyestr.court",
        "судебн", "declarator", "kremlin.ru", "pravo.gov", "gosuslugi", "госуслуг", "diia.gov",
    )),
    ("cemeteries", (
        "cemety", "smerli", "kalmistud", "haudi", "vplanas", "kapines", "findagrave",
        "find a grave", "billiongraves", "pomnim", "помним", "кладбищ", "захоронен",
        "некропол", "ritual", "zahoron", "hautahaku",
    )),
    ("military_repression_evacuation", (
        "pamyat-naroda", "память народа", "obd-memorial", "обд", "podvignaroda",
        "подвиг народа", "gwar", "moypolk", "бессмертный полк", "1418museum",
        "дорога памяти", "openlist", "открытый список", "bessmertnybarak",
        "бессмертный барак", "poslednyadres", "visz.nlr", "memsearch", "reabit",
        "koreni", "arolsen", "yadvashem", "яд вашем", "evacuation", "эвакуац",
        "lvarhivs", "memoriaal", "kgbveikla", "genocid.lt", "deportari", "iremember",
        "afgan.ru", "ria1914", "staff.nkvd", "partizany", "volksbund", "stsg.de",
    )),
    ("genealogy_trees", (
        "familysearch", "geneteka", "myheritage", "geni.com", "geni ", "ancestry",
        "vgd", "вгд", "familio", "jankaby", "янка", "zhnivo", "жніво", "uaroots",
        "pra.in.ua", "ridni", "jewishgen", "jri-poland", "litvaksig", "radzima",
        "onomastika", "metrikai.lt",
    )),
    ("libraries_authority_patents", (
        "rsl.ru", "ргб", "rusneb", "нэб", "nlr.ru", "рнб", "viaf", "patents.google",
        "books.google", "патент", "авторск", "elibrary", "cyberleninka", "киберленинка", "казнэб", "kazneb",
        "dspace", "ibiblioteka", "kamunikat", "памяць", "archive.org", "internet archive",
        "hathitrust", "europeana", "polona", "elib.nlb",
    )),
    ("directories_phones", (
        "адресн", "адрес-календар", "памятная кни", "памятной кни", "памятную кни", "памятные кни",
        "памятных кни", "телефон", "атс", "абонент",
        "весь петербург", "весь петроград", "весь ленинград", "вся москва", "adressbuch",
    )),
    ("archive_inventories", (
        "yandex.ru/archive", "ya.ru/archive", "поиск по архивам", "архив", "archive",
        "arhiv", "archyvai", "raduraksti", "saaga", "ais.ra.ee", "epaveldas", "eais",
        "sodd", "содд", "ниаб", "нарб", "цдіак", "цдіал", "дако", "дапо", "дасо",
        "гасо", "гаро", "гаво", "цано", "цгам", "цгамо", "цгасо", "ргада", "ргиа", "ргиадв", "rgiadv",
        "гарф", "ргаспи",
        "описи", "опись", "epoisk", "velikie", "szukajwarchiwach", "meklelna",
    )),
)
SEARCH_ENGINE_TOKENS = ("google", "яндекс", "yandex", "bing", "duckduckgo")
SPECIALIZED_SEARCH_TOKENS = ("patents.google", "books.google", "yandex.ru/archive", "ya.ru/archive", "поиск по архивам",
                             "yandex archive", "яндекс архив", "яндекс.архив")
# result_status is free text in real logs: it is read by its leading word, and what cannot be read is reported.
STATUS_KINDS = (
    ("zero", {"not-found", "not_found", "empty", "0", "none", "no-results", "no_results", "zero",
              "negative", "no-relevant"}),
    ("blocked", {"blocked", "pending", "captcha", "login-required", "unavailable", "source-unavailable",
                 "not-run", "not-loaded"}),
    ("positive", {"found", "hit", "hits", "matched"}),
)
# partial and completed are deliberately in no set: a failed control is logged as partial
# (search-result-validation.md, "Control query"), so such rows are reported, not counted as hits.
FOUND_FORMS = {"found-partial", "found-lead", "found-duplicate"}
NO_BLOCKER = {"", "нет", "no", "none", "-", "—", "–", "n/a", "н/д"}
STATUS_HEAD = re.compile(r"[^\s:;(,]*")
SEPARATORS = r"[\s:;(,—–-]*"
NO_HIT_AFTER = re.compile(SEPARATORS + r"(?:0(?!\d)|none|nothing|no\b|not\b|нет|ничего|ни\b|не\b)")
SELF_CONTROL_AFTER = re.compile(SEPARATORS + r"(?:with[- ]control|с контролем)")
VARIANT_SPLIT = re.compile(r"[;,|/()\[\]\n]+")
RUSSIAN_SUFFIX = re.compile(r"^([А-ЯЁа-яё]{3,})(?:ова|ева|ёва|ов|ев|ёв)$")


def token_in(token, text):
    # Abbreviations of up to four letters match as whole words: «атс» is not a part of «Братский».
    if len(token) <= 4 and token.isalpha():
        return re.search(r"(?<!\w)" + re.escape(token) + r"(?!\w)", text) is not None
    return token in text


def classify_channels(row, field="source_or_domain"):
    # The channel is where the search ran; research_goal only says what was wanted.
    text = (row.get(field) or "").casefold()
    # The Internet Archive is a library, not an archive inventory.
    no_ia = re.sub(r"internet archive|интернет-архив|archive\.org", " ", text)
    matched = [name for name, tokens in CHANNEL_RULES
               if any(token_in(tok, no_ia if name == "archive_inventories" else text) for tok in tokens)]
    if any(tok in text for tok in SEARCH_ENGINE_TOKENS) and not any(tok in text for tok in SPECIALIZED_SEARCH_TOKENS):
        matched.insert(0, "search_engines")
    return matched


def status_head(row):
    status = (row.get("result_status") or "").strip().casefold().replace("not found", "not-found")
    return status, STATUS_HEAD.match(status).group(0)


def status_kind(row):
    """zero, blocked or positive by the leading word of result_status; None when it cannot be read."""
    status, head = status_head(row)
    for kind, names in STATUS_KINDS:
        if kind == "positive":
            # «found: 0» and «found-nothing» are not hits: only a bare positive word or a known found-… form is.
            if (head in names or head in FOUND_FORMS) and not NO_HIT_AFTER.match(status[len(head):]):
                return kind
        elif head in names or any(head.startswith(name + "-") for name in names):
            return kind
    return None


def read_person_row(register_path, person_id):
    raw = bounded_file_bytes(register_path, MAX_LOG_BYTES, label=str(register_path))
    if raw is None:
        raise FileNotFoundError(f"{register_path}: missing person register")
    if b"\x00" in raw:
        raise ValueError(f"{register_path}: NUL byte in CSV")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if not reader.fieldnames or "person_id" not in reader.fieldnames:
        raise ValueError(f"{register_path}: missing required person_id column")
    target = next((r for r in reader if (r.get("person_id") or "").strip() == person_id), None)
    if target is None:
        raise ValueError(f"{register_path}: person_id {person_id!r} not found")
    return target


def stem_candidates_for_word(word):
    match = RUSSIAN_SUFFIX.match(word.strip(".,-"))
    if not match:
        return ()
    stem = match.group(1)
    return (stem, stem + "ь") if stem[-1:].casefold() in "лнрстдзк" else (stem,)


def load_person_variants(register_path, person_id):
    target = read_person_row(register_path, person_id)
    recorded, seen = [], set()
    for field in ("preferred_label", "names_as_written", "normalized_name_variants"):
        for piece in VARIANT_SPLIT.split(target.get(field) or ""):
            # A date after a name is cut off; a piece that still has a digit is a date or an ID, not a name.
            cleaned = re.sub(r"[\s,]+\d[\d.\s–—-]*$", "", piece.strip(" \t\r\"'«»"))
            key = cleaned.casefold()
            if len(cleaned) >= 2 and not any(ch.isdigit() for ch in cleaned) and key not in seen:
                seen.add(key)
                recorded.append(cleaned)
    derived = []
    for item in recorded:
        candidates = [strip_diacritics(item)]
        for word in item.split():
            candidates.extend(stem_candidates_for_word(word))
        for cand in candidates:
            if cand.casefold() not in seen:
                seen.add(cand.casefold())
                derived.append(cand)
    return recorded, derived


def variant_in_queries(variant, queries_blob):
    pattern = r"(?<![\w])" + re.escape(variant.casefold()) + r"(?![\w])"
    return bool(re.search(pattern, queries_blob))


def row_is_blocked(row):
    kind = status_kind(row)
    blocker = (row.get("blocker") or "").strip().strip(" \t.").casefold()
    return kind == "blocked" or (blocker not in NO_BLOCKER and kind != "positive")


def attempt_key(row):
    # filters are part of the search: the same query with other filters is another attempt.
    return tuple((row.get(field) or "").strip().casefold() for field in ("source_or_domain", "query", "filters"))


def carried_out_set(rows):
    # A blocked attempt is no longer open once the same query on the same source ran to a hit or a zero.
    return {attempt_key(row) for row in rows
            if all(attempt_key(row)[:2]) and status_kind(row) in ("positive", "zero") and not row_is_blocked(row)}


def row_is_uncontrolled_zero(row, controlled_domains):
    # The word «контроль» in a query or note does not make a zero controlled: the control may have failed.
    if status_kind(row) != "zero":
        return False
    status, head = status_head(row)
    if head.endswith("-with-control") or SELF_CONTROL_AFTER.match(status[len(head):]):
        return False
    if "control" in status or "контрол" in status:  # the status reports a control that is not a plain pass
        return True
    domain = (row.get("source_or_domain") or "").strip().casefold()
    return not domain or domain not in controlled_domains


def controlled_domain_set(all_rows):
    out = set()
    for row in all_rows:
        domain = (row.get("source_or_domain") or "").strip().casefold()
        if domain and status_kind(row) == "positive":
            out.add(domain)
    return out


def build_critic(target_entries, all_rows, person=None, register_path=None):
    all_channels = ("search_engines",) + tuple(name for name, _ in CHANNEL_RULES)
    checked, in_source, goal_only, unclassified, blocked, zero_uncontrolled, unread = set(), set(), set(), [], [], [], []
    controlled = controlled_domain_set(all_rows)
    # Only the rows this summary evaluates: another person's run does not close this person's blocked attempt.
    carried_out = carried_out_set([entry["row"] for entry in target_entries])
    for entry in target_entries:
        row = entry["row"]
        sid = row["search_id"].strip()
        domain = (row.get("source_or_domain") or "").strip()
        channels = classify_channels(row)
        is_blocked = row_is_blocked(row)
        in_source.update(channels)
        if not is_blocked:
            checked.update(channels)
        goal_only.update(classify_channels(row, "research_goal"))
        if domain and not channels and domain not in unclassified:
            unclassified.append(domain)
        if is_blocked and attempt_key(row) not in carried_out:
            blocked.append({"search_id": sid, "source_or_domain": domain,
                            "result_status": row.get("result_status", ""),
                            "blocker": row.get("blocker", "")})
        if row_is_uncontrolled_zero(row, controlled):
            zero_uncontrolled.append({"search_id": sid, "source_or_domain": domain,
                                      "query": row.get("query", "")})
        if status_kind(row) is None:
            unread.append({"search_id": sid, "result_status": row.get("result_status", "")})
    summary = {
        "evaluated_rows": len(target_entries),
        "channels_checked": [ch for ch in all_channels if ch in checked],
        "channels_unchecked": [ch for ch in all_channels if ch not in checked],
        "channels_named_in_goal_only": [ch for ch in all_channels if ch in goal_only and ch not in in_source],
        "unclassified_sources": unclassified,
        "zero_without_control": zero_uncontrolled,
        "blocked_or_pending": blocked,
        "statuses_unrecognized": unread,
    }
    if register_path is not None:
        queries_blob = "\n".join((e["row"].get("query") or "") for e in target_entries).casefold()
        recorded, derived = load_person_variants(register_path, person)
        summary["variants_searched"] = [v for v in recorded if variant_in_queries(v, queries_blob)]
        summary["variants_unsearched"] = [v for v in recorded if not variant_in_queries(v, queries_blob)]
        summary["derived_hypotheses_unsearched"] = [v for v in derived if not variant_in_queries(v, queries_blob)]
    return summary


def matches_terms(row, terms, reference_pattern):
    if not terms:
        return None
    if reference_pattern:
        return any(reference_pattern.search(value.casefold()) for value in row.values())
    haystack = "\n".join(row.values()).casefold()
    return any(term in haystack for term in terms)


def build_view(paths, person=None, terms=(), separate_cases=False, *, exact_references=False,
               critic=False, person_register=None):
    if person_register is not None and not person:
        raise ValueError("--person-register requires --person")
    terms = list(terms)
    result = {"selection": {"person": person, "terms": terms, "separate_cases": separate_cases},
              "inputs": [], "selected": [], "context": [], "unassigned": [], "related": [],
              "limitations": ["Selections contain only supplied search logs; inspect plans, artifacts, corrections and omitted rows.",
                              "Context and related matches are leads, not established identities or relationships. Review selected-person context and unassigned rows even when filtering by terms.",
                              "Matching IDs in separate cases do not establish that the people are identical.",
                              "A row or status does not establish full source coverage or absence of a record."]}
    if critic:
        result["limitations"].append(
            "Critic channel classification, control detection and variant checks are heuristic Round 3 aids; verify applicability to the place, period and question. Rows under statuses_unrecognized (partial and completed among them) were read as neither a zero, a hit nor a block: read them before relying on zero_without_control. A channel under channels_named_in_goal_only is named in research_goal but in no source_or_domain."
        )
    seen = set()
    seen_paths = set()
    all_rows = []
    person_pattern = re.compile(r"(?<![\w-])" + re.escape(person) + r"(?![\w-])", re.IGNORECASE) if person else None
    folded_terms = [term.casefold() for term in terms]
    reference_pattern = None
    if exact_references and folded_terms:
        result["selection"]["exact_references"] = True
        alternatives = "|".join(map(re.escape, folded_terms))
        # Attached slashes and dashes continue a reference. A final period can end a sentence.
        part = r"[\w/\u2010-\u2014-]"
        reference_pattern = re.compile(rf"(?<!{part})(?<!\d\.)(?:{alternatives})(?!{part}|\.\d)")
    for path in paths:
        resolved = str(Path(path).resolve())
        if resolved in seen_paths:
            raise ValueError(f"{path}: same input path supplied more than once")
        seen_paths.add(resolved)
        raw = bounded_file_bytes(path, MAX_LOG_BYTES, label=str(path))
        if raw is None:
            raise FileNotFoundError(f"{path}: missing search log")
        if b"\x00" in raw:
            raise ValueError(f"{path}: NUL byte in CSV")
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        fields = reader.fieldnames
        if not fields or len(fields) != len(set(fields)) or not REQUIRED.issubset(fields):
            raise ValueError(f"{path}: missing required or duplicate CSV columns")
        stats = {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest(),
                 "missing_columns": sorted(EXPECTED.difference(fields)),
                 "rows": 0, "excluded_other_person": 0, "excluded_terms": 0}
        result["inputs"].append(stats)
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{path}:{reader.line_num}: malformed CSV row")
            stats["rows"] += 1
            search_id = row["search_id"].strip()
            scoped_id = (resolved if separate_cases else None, search_id)
            if not search_id or scoped_id in seen:
                raise ValueError(f"{path}:{reader.line_num}: missing or duplicate search_id {search_id!r}")
            seen.add(scoped_id)
            all_rows.append((str(path), row))
            ids = set(split_ids(row.get("target_person_ids", "")))
            matches_term = matches_terms(row, folded_terms, reference_pattern)
            entry = {"log": str(path), "ending_line": reader.line_num, "row": row,
                     "matches_terms": matches_term}
            if person and not ids:
                result["unassigned"].append(entry)
            elif person and person not in ids:
                non_target = "\n".join(value for key, value in row.items() if key != "target_person_ids")
                mentions_person = bool(person_pattern.search(non_target))
                if mentions_person or matches_term:
                    entry["match_reasons"] = (["person_id_in_text"] if mentions_person else []) + (["term"] if matches_term else [])
                    result["related"].append(entry)
                else:
                    stats["excluded_other_person"] += 1
            elif terms and not matches_term:
                if person:
                    result["context"].append(entry)
                else:
                    stats["excluded_terms"] += 1
            else:
                result["selected"].append(entry)
    if critic:
        target_entries = result["selected"] + result["context"] if person else result["selected"]
        # Independent cases share no IDs, hits or controls: one summary per log.
        logs = [str(path) for path in paths] if separate_cases else [None]
        summaries = [build_critic([e for e in target_entries if log in (None, e["log"])],
                                  [row for row_log, row in all_rows if log in (None, row_log)],
                                  person=person, register_path=person_register) for log in logs]
        result["critic"] = ([dict({"log": log}, **summary) for log, summary in zip(logs, summaries)]
                            if separate_cases else summaries[0])
    return result


def main(argv=None):
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", help="existing search-log CSV files")
    parser.add_argument("--person", help="exact target_person_id")
    filters = parser.add_mutually_exclusive_group()
    filters.add_argument("--term", action="append", default=[], help="literal case-insensitive term; repeat for alternatives")
    filters.add_argument("--exact-reference", action="append", default=[], metavar="REF",
                         help="match a complete archival reference in any field; repeat for alternatives")
    parser.add_argument("--separate-cases", action="store_true", help="each input log is an independent case with its own IDs")
    parser.add_argument("--critic", action="store_true",
                        help="include a Round 3 completeness summary (channels, uncontrolled zeros, blocked routes)")
    parser.add_argument("--person-register", metavar="CSV",
                        help="optional person-register.csv to flag unsearched name variants with --critic --person")
    args = parser.parse_args(argv)
    terms = args.term or args.exact_reference
    if not (args.person or terms or args.critic):
        parser.error("supply --person, --term, --exact-reference or --critic")
    if args.person_register and not (args.person and args.critic):
        parser.error("--person-register requires --person and --critic")
    if (args.person is not None and not args.person.strip()) or any(not t.strip() for t in terms):
        parser.error("person and terms cannot be empty")
    try:
        data = build_view(args.logs, args.person, terms, args.separate_cases,
                          exact_references=bool(args.exact_reference),
                          critic=args.critic, person_register=args.person_register)
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        print(f"coverage_view: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
