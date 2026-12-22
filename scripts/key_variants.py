#!/usr/bin/env python3
"""Offline search-key variants and personal/tax code validation for ex-USSR research."""

import argparse
import datetime
import itertools
import json
import re
import sys
from pathlib import Path

if __package__:
    from .research_common import configure_utf8_stdio, strip_diacritics
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from research_common import configure_utf8_stdio, strip_diacritics

LV_WEIGHTS = (1, 6, 3, 7, 9, 10, 5, 8, 4, 2)
LV_NEW_PREFIXES = {"32", "33", "34", "35", "36", "37", "38", "39"}
LV_CENTURIES = {"0": 1800, "1": 1900, "2": 2000}
EE_LT_W1 = (1, 2, 3, 4, 5, 6, 7, 8, 9, 1)
EE_LT_W2 = (3, 4, 5, 6, 7, 8, 9, 1, 2, 3)
EE_LT_GENDERS = {
    "1": (1800, "M"), "2": (1800, "F"),
    "3": (1900, "M"), "4": (1900, "F"),
    "5": (2000, "M"), "6": (2000, "F"),
}
RU_INN11 = (7, 2, 4, 10, 3, 5, 9, 4, 6, 8)
RU_INN12 = (3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8)
LV_PALATAL = (
    ("snis", "šņa"), ("znis", "žņa"), ("slis", "šļa"), ("zlis", "žļa"), ("lnis", "ļņa"),
    ("cis", "ča"), ("sis", "ša"), ("zis", "ža"), ("tis", "ša"), ("dis", "ža"),
    ("lis", "ļa"), ("nis", "ņa"), ("pis", "pja"), ("bis", "bja"),
    ("mis", "mja"), ("vis", "vja"), ("ris", "ra"),
)
LV_OLD_MAP = (
    ("ie", "ee"), ("Ie", "Ee"), ("ā", "ah"), ("Ā", "Ah"), ("ē", "eh"), ("Ē", "Eh"),
    ("ī", "ih"), ("Ī", "Ih"), ("ū", "uh"), ("Ū", "Uh"), ("š", "sch"), ("Š", "Sch"),
    ("ž", "sch"), ("Ž", "Sch"), ("č", "tsch"), ("Č", "Tsch"), ("v", "w"), ("V", "W"),
    ("ļ", "l"), ("Ļ", "L"), ("ņ", "n"), ("Ņ", "N"), ("ķ", "k"), ("Ķ", "K"), ("ģ", "g"), ("Ģ", "G"),
)
LV_OLD_ZC = str.maketrans("zZcC", "sSzZ")
CYRILLIC_RE = re.compile(r"^[А-ЯЁІЇЄҐЎа-яёіїєґў'-]+$")
LT_MARKERS = ("ė", "ą", "ę", "į", "ų", "ienė", "aitė", "ytė", "utė", "ūtė")
LV_MARKERS = ("ā", "ē", "ī", "ļ", "ņ", "ķ", "ģ")
# Lithuanian-only surname suffixes. Not -onis and -utis (Latvian Ziedonis, Zutis); Latvian Virsaitis is excluded.
LT_SUFFIX_RE = re.compile(r"((?<!virs)aitis|ionis|ūnas|auskas|inskas|evičius|avičius)$")
FEMININE_LAST = frozenset("аяaeė")


def unique_ordered(items):
    seen, out = set(), []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out


def safe_iso_date(year, month, day):
    try:
        return datetime.date(year, month, day).isoformat()
    except ValueError:
        return None


def ascii_digits(text):
    # str.isdigit() alone also accepts '²' and other characters that int() rejects.
    return text.isascii() and text.isdigit()


def validate_latvian_code(raw):
    cleaned = raw.strip()
    compact = cleaned[:6] + cleaned[7:] if len(cleaned) == 12 and cleaned[6] == "-" else cleaned
    if len(compact) != 11 or not ascii_digits(compact):
        return {"scheme": "lv_personas_kods", "input": raw, "valid": False, "error": "expected 11 digits (DDMMYY-XXXXX)"}
    expected = (1101 - sum(w * int(d) for w, d in zip(LV_WEIGHTS, compact[:10]))) % 11
    checksum_ok = expected < 10 and int(compact[10]) == expected
    formatted = compact[:6] + "-" + compact[6:]
    if compact[:2] in LV_NEW_PREFIXES:
        return {
            "scheme": "lv_personas_kods", "format": "post-2017", "normalized": formatted,
            "checksum_valid": checksum_ok, "valid": checksum_ok, "birth_date": None,
            "queries": {"periodika_lv": [formatted], "vestnesis_lv": [formatted]},
        }
    century = LV_CENTURIES.get(compact[6])
    iso = safe_iso_date(century + int(compact[4:6]), int(compact[2:4]), int(compact[:2])) if century is not None else None
    valid = bool(checksum_ok and iso)
    return {
        "scheme": "lv_personas_kods", "format": "pre-2017", "normalized": formatted,
        "checksum_valid": checksum_ok, "date_valid": iso is not None, "valid": valid,
        "birth_date": iso,
        "queries": {"periodika_lv": [compact[:6] + "*", formatted], "vestnesis_lv": [compact[:6], formatted]},
    }


def validate_ee_lt_code(raw):
    compact = raw.strip()
    if len(compact) != 11 or not ascii_digits(compact):
        return {"scheme": "ee_lt_personal_code", "input": raw, "valid": False, "error": "expected 11 digits (GYYMMDDSSSC)"}
    r1 = sum(w * int(d) for w, d in zip(EE_LT_W1, compact[:10])) % 11
    r2 = sum(w * int(d) for w, d in zip(EE_LT_W2, compact[:10])) % 11
    expected = r1 if r1 < 10 else (r2 if r2 < 10 else 0)
    checksum_ok = int(compact[10]) == expected
    if compact[0] == "9":
        return {
            "scheme": "lt_asmens_kodas_special", "normalized": compact,
            "checksum_valid": checksum_ok, "valid": checksum_ok, "birth_date": None, "sex": None,
            "queries": {"full": [compact]},
        }
    meta = EE_LT_GENDERS.get(compact[0])
    iso = safe_iso_date(meta[0] + int(compact[1:3]), int(compact[3:5]), int(compact[5:7])) if meta else None
    return {
        "scheme": "ee_isikukood_or_lt_asmens_kodas", "normalized": compact,
        "checksum_valid": checksum_ok, "date_valid": iso is not None,
        "valid": bool(checksum_ok and iso), "birth_date": iso, "sex": meta[1] if meta else None,
        "queries": {"prefix": [compact[:7], compact[:7] + "*"], "full": [compact]},
    }


def validate_ru_inn12(raw):
    compact = raw.strip()
    if len(compact) != 12 or not ascii_digits(compact):
        return {"scheme": "ru_inn_individual", "input": raw, "valid": False, "error": "expected 12 digits"}
    c11 = (sum(w * int(d) for w, d in zip(RU_INN11, compact[:10])) % 11) % 10
    c12 = (sum(w * int(d) for w, d in zip(RU_INN12, compact[:11])) % 11) % 10
    checksum_ok = int(compact[10]) == c11 and int(compact[11]) == c12
    region_ok = compact[:2] != "00"
    return {
        "scheme": "ru_inn_individual", "normalized": compact,
        "checksum_valid": checksum_ok, "valid": bool(checksum_ok and region_ok),
        "region_code": compact[:2], "ifns_code": compact[:4],
        "note": "First 4 digits identify the tax office (IFNS) of initial assignment; the number does not change when moving.",
    }


def inspect_code(raw, scheme="auto"):
    cleaned = raw.strip()
    if scheme == "lv":
        return {"results": [validate_latvian_code(cleaned)]}
    if scheme in ("ee", "lt"):
        return {"results": [validate_ee_lt_code(cleaned)]}
    if scheme == "ru-inn":
        return {"results": [validate_ru_inn12(cleaned)]}
    if len(cleaned) == 12 and cleaned[6] == "-":
        return {"results": [validate_latvian_code(cleaned)]}
    if len(cleaned) == 12 and ascii_digits(cleaned):
        return {"results": [validate_ru_inn12(cleaned)]}
    if len(cleaned) == 11 and ascii_digits(cleaned):
        return {"results": [validate_latvian_code(cleaned), validate_ee_lt_code(cleaned)]}
    raise ValueError("unsupported code format; expected 11-digit Baltic code (or DDMMYY-XXXXX) or 12-digit Russian INN")


def build_date_code_queries(iso_date, sex=None):
    try:
        dt = datetime.date.fromisoformat(iso_date.strip())
    except ValueError as exc:
        raise ValueError(f"invalid ISO date {iso_date!r}: expected YYYY-MM-DD") from exc
    if not 1800 <= dt.year <= 2099:
        raise ValueError("Baltic personal-code date prefixes apply to years 1800..2099")
    lv_century = str((dt.year // 100) - 18)
    yy = dt.year % 100
    ddmmyy = f"{dt.day:02d}{dt.month:02d}{yy:02d}"
    yymmdd = f"{yy:02d}{dt.month:02d}{dt.day:02d}"
    base_g = ((dt.year // 100) - 18) * 2 + 1
    g_codes = [base_g] if sex == "M" else ([base_g + 1] if sex == "F" else [base_g, base_g + 1])
    ee_lt = [f"{g}{yymmdd}" for g in g_codes]
    return {
        "birth_date": dt.isoformat(),
        "sex": sex,
        "latvia_pre_2017": {
            "periodika_lv": [ddmmyy + "*", f"{ddmmyy}-{lv_century}*"],
            "vestnesis_lv": [ddmmyy],
        },
        "estonia_lithuania": {
            "prefixes": ee_lt,
            "wildcards": [p + "*" for p in ee_lt],
        },
        "limitations": [
            "Date prefixes match unrelated people born on the same day; verify identity by name, place and family.",
            "Latvian codes issued from 1 July 2017 (32..39) contain no birth date.",
        ],
    }


def latvian_old_orthography(word):
    # Old print had s for modern z and z for modern c (reform order of 30.12.1920); ch was ch in both.
    full = word.translate(LV_OLD_ZC).replace("zh", "ch").replace("Zh", "Ch")
    forms = []
    for out in (word, full):
        for modern, old in LV_OLD_MAP:
            out = out.replace(modern, old)
        forms.append(out)
    return unique_ordered(forms)


def latvian_word_forms(word):
    low = word.casefold()
    cases, counterparts, notes = [word], [], []
    if low.endswith("is") and len(word) > 3:
        stem = word[:-2]
        gen = next((word[:-len(suf)] + rep for suf, rep in LV_PALATAL if low.endswith(suf)), stem + "a")
        cases.extend([gen, stem + "a", stem + "im", stem + "i", stem + "ī"])
        counterparts.append(stem + "e")
        notes.append("Verify -is genitive consonant alternation against an actual record or dictionary.")
    # Third declension (Ingus): the genitive equals the nominative. Blaus and Landaus are first declension.
    elif low.endswith("us") and not low.endswith("aus") and len(word) > 3:
        stem = word[:-2]
        cases.extend([stem + "um", stem + "u", stem + "ū"])
    elif low.endswith("š") and len(word) > 2:
        stem = word[:-1]
        cases.extend([stem + "a", stem + "am", stem + "u", stem + "ā"])
        counterparts.append(stem + "a")
    elif low.endswith("s") and len(word) > 2:
        stem = word[:-1]
        cases.extend([stem + "a", stem + "am", stem + "u", stem + "ā"])
        counterparts.extend([stem + "a", stem + "e"])
    elif low.endswith("a") and len(word) > 2:
        stem = word[:-1]
        cases.extend([stem + "as", stem + "ai", stem + "u", stem + "ā"])
        counterparts.extend([stem + "s", stem + "is", stem + "š"])
        notes.append("Latvian -a may be feminine or a common-gender masculine surname; keep both families distinct.")
    elif low.endswith("e") and len(word) > 2:
        stem = word[:-1]
        cases.extend([stem + "es", stem + "ei", stem + "i", stem + "ē"])
        counterparts.extend([stem + "is", stem + "s"])
        notes.append("Latvian -e may derive from masculine -is, -s, or common-gender -e; check pre-1918 Russian '-э' as well.")
    return unique_ordered(cases), unique_ordered(counterparts), notes


def lithuanian_word_forms(word):
    low = word.casefold()
    cases, counterparts = [word], []
    for suffix, endings, opp in (
        ("ienė", ("ienės", "ienei", "ienę", "ienėje"), ("as", "is", "ys", "us", "ius")),
        ("aitė", ("aitės", "aitei", "aitę", "aitėje"), ("as",)),
        ("ytė", ("ytės", "ytei", "ytę", "ytėje"), ("is", "ys")),
        ("utė", ("utės", "utei", "utę", "utėje"), ("us",)),
        ("ūtė", ("ūtės", "ūtei", "ūtę", "ūtėje"), ("us",)),
        ("ius", ("iaus", "iui", "ių", "iuje"), ("ienė", "iūtė")),
        ("as", ("o", "ui", "ą", "e"), ("ienė", "aitė")),
        ("is", ("io", "iui", "į", "yje"), ("ienė", "ytė")),
        ("ys", ("io", "iui", "į", "yje"), ("ienė", "ytė")),
        ("us", ("aus", "ui", "ų", "uje"), ("ienė", "utė")),
    ):
        if low.endswith(suffix) and len(word) > len(suffix) + 1:
            stem = word[:-len(suffix)]
            # t and d soften to č and dž before -io and -iui: Petraitis, Petraičio.
            soft = stem[:-1] + {"t": "č", "d": "dž"}.get(stem[-1], stem[-1]) if suffix in ("is", "ys") else stem
            cases.extend((soft if end in ("io", "iui") else stem) + end for end in endings)
            counterparts.extend(stem + end for end in opp)
            break
    return unique_ordered(cases), unique_ordered(counterparts)


def slavic_stem_hypotheses(stem):
    hyps = [stem, stem + "ів"]
    if stem[-1:].casefold() in "лнрстдзк":
        hyps.append(stem + "ь")
    return hyps


SLAVIC_PATTERNS = (
    (("ова", "ева", "ёва"), 5, -1, ("ой", "у"), ("",), True),
    (("ина", "ына"), 5, -1, ("ой", "у"), ("",), False),
    (("ов", "ев", "ёв"), 4, None, ("а", "у", "ым", "е"), ("а", "ъ"), True),
    (("ин", "ын"), 4, None, ("а", "у", "ым", "е"), ("а", "ъ"), False),
    (("ский", "цкий"), 6, -2, ("ого", "ому", "им", "ом"), ("ая", "их", "ій"), False),
    (("ская", "цкая"), 6, -2, ("ой", "ую"), ("ий", "их"), False),
    # Adjectival, Ukrainian and Belarusian endings: without a row, -й, -і and -ў got noun endings glued on.
    (("ський", "цький"), 7, -2, ("ого", "ому", "им"), ("а",), False),
    (("скі", "цкі"), 6, -1, ("ага", "аму", "ім"), ("ая",), False),
    (("оў", "аў", "еў", "ёў"), 4, -1, ("ва", "ву", "вым"), ("ва",), False),
    (("кий", "гий", "хий", "кой", "гой", "хой", "жой", "шой"), 5, -2, ("ого", "ому", "им", "ом"), ("ая",), False),
    (("жий", "ший", "щий", "чий"), 5, -2, ("его", "ему", "им", "ем"), ("ая",), False),
    (("цый",), 5, -2, ("его", "ему", "ым", "ем"), ("ая",), False),
    (("ой", "ый"), 5, -2, ("ого", "ому", "ым", "ом"), ("ая",), False),
)
FEMININE_NOTE = "Feminine bearers of consonant-ending surnames remain uninflected in Russian and Ukrainian."
NOUN_J_NOTE = "A noun surname in -й (Бокий, Герой) takes -я, -ю instead of the adjectival endings."
AMBIGUOUS_J_NOTE = "A surname in -ий/-ій declines as a noun (Палия) or as an adjective (Ярового): both sets are listed."


def bare_consonant_forms(word, low):
    if low.endswith(("а", "я", "о", "е", "и", "ы", "у", "ю", "і", "ў")):
        return [], [], []
    # -ых, and -их where ы cannot follow the consonant (Долгих): frozen genitives. Дитрих and Рерих decline.
    if low.endswith(("ых", "ких", "гих", "хих", "жих", "ших", "щих", "чих")):
        return [], [], ["Surnames in -ых/-их of adjectival origin do not decline."]
    if low.endswith("й"):  # noun surnames (Гайдай, Палий): -я, -ю; no -ов counterpart
        cases, counterparts, notes = [word[:-1] + "я", word[:-1] + "ю"], [], [FEMININE_NOTE]
        if low.endswith(("ий", "ій")) and len(word) >= 5:  # the ending cannot tell Палий from Яровий
            base = word[:-2]
            if low.endswith("ій"):
                cases += [base + "ього", base + "ьому", base + "ім"]
                counterparts.append(base + "я")
            else:
                cases += [base + "ого", base + "ому", base + "им"]
                counterparts += [base + "а", base + "ая"]
                if low.endswith("ний"):
                    cases += [base + "его", base + "ему"]
                    counterparts.append(base + "яя")
            notes.append(AMBIGUOUS_J_NOTE)
        return cases, counterparts, notes
    base = word[:-1] if low.endswith("ь") else word
    join = "е" if low.endswith(("ь", "ж", "ч", "ш", "щ", "ц")) else "о"
    cases = [base + ("я" if low.endswith("ь") else "а"), base + ("ю" if low.endswith("ь") else "у")]
    counterparts = [base + join + "в", base + "ёв", base + "ів"]
    return cases, counterparts, [FEMININE_NOTE]


def slavic_word_forms(word):
    low = word.casefold()
    cases, counterparts, notes = [word], [], []
    for suffixes, min_len, trim, case_ends, opp_ends, add_stem in SLAVIC_PATTERNS:
        if low.endswith(suffixes) and len(word) >= min_len:
            base = word[:trim] if trim is not None else word
            cases.extend(base + end for end in case_ends)
            counterparts.extend(base + end for end in opp_ends)
            if add_stem:
                raw_stem = word[:-3] if trim == -1 else word[:-2]
                counterparts.extend(slavic_stem_hypotheses(raw_stem))
            if suffixes[0] in ("кий", "жий", "цый", "ой"):
                notes.append(NOUN_J_NOTE)
            break
    else:
        if low.endswith("ів") and len(word) > 4:
            stem = word[:-2]
            counterparts.extend([stem, stem + "ь", stem + "ов", stem + "ев", stem + "ёв"])
        else:
            extra_c, extra_o, notes = bare_consonant_forms(word, low)
            cases.extend(extra_c)
            counterparts.extend(extra_o)
    if "ё" in word or "Ё" in word:
        counterparts.append(word.replace("ё", "е").replace("Ё", "Е"))
    return unique_ordered(cases), unique_ordered(counterparts), notes


def marked_lang(low):
    if any(m in low for m in LV_MARKERS):
        return "lv"
    if any(m in low for m in LT_MARKERS) or LT_SUFFIX_RE.search(low):
        return "lt"
    return None


def detect_lang(word):
    if CYRILLIC_RE.match(word):
        return "slavic"
    low = word.casefold()
    marked = marked_lang(low)
    if marked:
        return marked
    # A bare ending is only a guess: Thomas, Kraus, Kowalska and Schulze end the same way.
    if low.endswith(("as", "ys", "us")):
        return "lt"
    if low.endswith(("s", "š", "is", "a", "e")):
        return "lv"
    return "other"


def given_forms_for_mode(given, mode):
    if mode == "lv":
        return latvian_word_forms(given)[0]
    if mode == "lt":
        return lithuanian_word_forms(given)[0]
    return [given]


def latvian_patronymics(g_cases, father_gen):
    fg = father_gen.strip()
    return unique_ordered(
        [f"{g} {fg}" for g in g_cases]
        + [f"{g} {fg} d." for g in g_cases]
        + [f"{g} {fg} m." for g in g_cases]
    )


def dispatch_surname_forms(surname, mode):
    if mode == "lv":
        cases, counterparts, notes = latvian_word_forms(surname)
        old_forms = unique_ordered(o for c in cases for o in latvian_old_orthography(c))
        return cases, counterparts, notes, old_forms
    if mode == "lt":
        cases, counterparts = lithuanian_word_forms(surname)
        return cases, counterparts, [], []
    if mode == "slavic":
        cases, counterparts, notes = slavic_word_forms(surname)
        return cases, counterparts, notes, []
    return [surname], [], [], []


def is_feminine(form):
    return form[-1:].casefold() in FEMININE_LAST


def double_surname_forms(surname, mode):
    cases, counterparts, notes, old_forms = dispatch_surname_forms(surname, mode)
    parts = surname.split("-")
    per_part = [dispatch_surname_forms(part, mode) for part in parts]
    notes = unique_ordered(notes + [note for part in per_part for note in part[2]])
    # Equal counts line the cases up, but not a masculine Slavic part with a feminine one (Книппер-Чехова).
    if len({(len(part[0]), mode == "slavic" and is_feminine(name)) for name, part in zip(parts, per_part)}) == 1:
        both = unique_ordered(cases + ["-".join(forms) for forms in zip(*(part[0] for part in per_part))])
        if both != cases:
            # The first part of Бонч-Бруевич does not decline, that of Римский-Корсаков does.
            cases = both
            notes.append("Double surname: forms with every part declined and with only the last part declined are both listed.")
    else:
        notes.append("Double surname: the parts decline differently, so only the last part is varied here; run each part separately.")
    # A Slavic row lists the other gender first and stems after it; every Baltic counterpart is the other gender.
    first = 1 if mode == "slavic" else None
    flips = [[c for c in part[1][:first] if is_feminine(c) != is_feminine(name)] for name, part in zip(parts, per_part)]
    gendered = [i for i, found in enumerate(flips) if found]
    # -ая with no row (Подгорная): its masculine form is unknown, so no other-gender surname is built.
    adjectival = [i for i, (name, found) in enumerate(zip(parts, flips))
                  if mode == "slavic" and not found and name.casefold().endswith(("ая", "яя"))]
    built = []
    if gendered and not adjectival:
        # A part with no other-gender form (Бонч, Корсак) stays as it is; the others change together.
        pools = [found or [name] for name, found in zip(parts, flips)]
        built = ["-".join(combo) for combo in itertools.product(*pools)]
    # A form that changes the gender of some parts only is dropped; stem hypotheses of the last part pass.
    last_flips = {"-".join(parts[:-1] + [flip]) for flip in flips[-1]}
    one_gender = [c for c in built + counterparts
                  if len({is_feminine(c.split("-")[i]) for i in gendered + adjectival}) < 2]
    counterparts = unique_ordered(c for c in built + counterparts
                                  if c in one_gender or (c not in built and c not in last_flips))
    if old_forms:
        old_forms = unique_ordered(o for c in cases for o in latvian_old_orthography(c))
    return cases, counterparts, notes, old_forms


def build_name_variants(surname, given=None, father_gen=None, lang="auto"):
    surname = surname.strip()
    if not surname:
        raise ValueError("surname cannot be empty")
    mode = detect_lang(surname) if lang == "auto" else ("slavic" if lang in ("ru", "uk", "be", "slavic") else lang)
    forms = double_surname_forms if "-" in surname and all(surname.split("-")) else dispatch_surname_forms
    cases, counterparts, notes, old_forms = forms(surname, mode)
    if lang == "auto" and mode in ("lv", "lt") and not marked_lang(surname.casefold()):
        notes = notes + [f"Language '{mode}' was guessed from the ending alone; --lang lv, lt or other overrides it."]
    plain = unique_ordered(s for c in cases + counterparts for s in [strip_diacritics(c)] if s != c and s not in cases)
    result = {
        "surname": surname,
        "language_mode": mode,
        "case_forms": cases,
        "diacritic_free": plain,
        "counterpart_hypotheses": counterparts,
    }
    if old_forms and old_forms != cases:
        result["interwar_old_orthography"] = old_forms
    if given:
        g_cases = given_forms_for_mode(given.strip(), mode)
        result["given_case_forms"] = g_cases
        if father_gen and mode == "lv":
            result["latvian_patronymic_queries"] = latvian_patronymics(g_cases, father_gen)
    result["notes"] = notes + [
        "All generated forms are search-query hypotheses; verify identity and family links in primary records."
    ]
    return result


def main(argv=None):
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--surname", help="build case, diacritic-free and stem/gender search variants for a surname")
    group.add_argument("--code", help="validate and decode a Latvian, Estonian, Lithuanian personal code or 12-digit Russian INN")
    group.add_argument("--birth-date", metavar="YYYY-MM-DD", help="build Baltic personal-code search prefixes from a documentary birth date")
    parser.add_argument("--given", help="optional given name (used with --surname)")
    parser.add_argument("--father-genitive", help="optional father's name in genitive for Latvian patronymic queries")
    parser.add_argument("--lang", choices=("auto", "slavic", "ru", "uk", "be", "lv", "lt", "other"), default="auto")
    parser.add_argument("--scheme", choices=("auto", "lv", "ee", "lt", "ru-inn"), default="auto")
    parser.add_argument("--sex", choices=("M", "F"), help="optional sex filter for --birth-date")
    args = parser.parse_args(argv)
    try:
        if args.surname is not None:
            payload = build_name_variants(args.surname, args.given, args.father_genitive, args.lang)
        elif args.code is not None:
            payload = inspect_code(args.code, args.scheme)
        else:
            payload = build_date_code_queries(args.birth_date, args.sex)
    except ValueError as exc:
        print(f"key_variants: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
