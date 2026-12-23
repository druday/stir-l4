"""The forms of a search term that differ in spelling only (rule R10-2 of the Step 8 builder v10): British and American
spelling, with or without a hyphen (SGLT-2 and SGLT2, co-infection and coinfection), singular or plural. Fixed letter patterns
and two short word lists; no PubMed call. same("fibre[tiab]", "fibers[tiab]") is True.
keys() gives what two forms of one word have in common: the words as PubMed reads them, with a hyphen as a space, and the words
with the hyphen closed. Two forms belong together when they share a key. It is empty for a heading, a composite term and a term in another field. A key is only used to compare
terms, so it need not be a word itself. Irregular plurals (children, women, bacteria) are not covered."""
import re
WORD = [(r"(anal|paral|dial)yses$", r"\1ysis"), (r"^(tum|behavi|col|hum|vap|fav|lab|od|rum|neighb|harb|hon|arm|end?eav)our", r"\1or"), (r"([bt])re(s?)$", r"\1er\2"), (r"([bt])re\*$", r"\1er*"),
        (r"is(e|ed|es|ing|er|ers|ation|ations|ational)$", r"iz\1"), (r"isation\*$", "ization*"), (r"is\*$", "iz*"), (r"ys(e|ed|es|ing)$", r"yz\1"), (r"sulph", "sulf"),
        (r"programme", "program"), (r"^grey", "gray"), (r"(travel|label|model|counsel|signal|level|fuel)l(ed|ing|er|ers)$", r"\1\2")]
FIELDS = "a?erob|academ|acoust|analyt|athlet|biometr|cosmet|diagnost|dynam|econom|electron|ergonom|eth|genet|genom|gymnast|informat|kinet|linguist|logist|mathemat|mechan|metabolom|opt|orthot|phonet|phys|polit|prosthet|proteom|psychometr|robot|statist|therapeut"
KEEP = re.compile(rf"(ss|us|is|({FIELDS})ics)$|^(news|pulses)$")   # the last s is no plural, or the word without it means something else (economics, pulses)

def word(w):
    """One word in American spelling and in the singular. An abbreviation in capitals only loses the small s of its plural (MBIs)."""
    if re.fullmatch(r"[A-Z][A-Z0-9]*[A-Z0-9]s?", w): return w.rstrip("s").lower()
    w = w.lower(); star = w.endswith("*"); n = len(w.rstrip("*"))
    while n >= (4 if star else 6) and re.search(r"[ao]e(?=[a-z])", w): w = re.sub(r"[ao]e(?=[a-z])", "e", w)   # oesophagus, anaemia; not AED, poet
    for a, b in WORD: w = re.sub(a, b, w)
    if star or len(w) < 4: return w
    if len(w) > 4 and re.search(r"ies?$", w): return re.sub(r"ies?$", "y", w)   # biopsies, calorie
    if KEEP.search(w): return w
    if re.search(r"(ss|x|[nt]ch|sh|vir|sin|fet|uter)(?:u?ses|es)$", w) and re.search(r"(sses|xes|[nt]ches|shes|(vir|sin|fet|uter)uses)$", w): return w[:-2]   # abscesses, viruses
    return w[:-1] if w.endswith("s") else w

def keys(term):
    """{(field, words)}: the open form and the closed form (the same when there is nothing to close)."""
    m = re.fullmatch(r"\s*\(?\s*(.*?)\s*\[([a-z:~0-9 /]+)\]\s*\)?\s*", term, re.I)
    if not m: return frozenset()
    t, tag = m.group(1).replace('"', "").strip(), m.group(2).lower().replace(" ", "")
    if tag not in ("tiab", "tw", "ti", "title/abstract") or re.search(r"\b(and|or|not)\b|[()]", t, re.I) or not t: return frozenset()
    form = lambda s: " ".join(word(w) for w in re.sub(r"[-/]", " ", s).split()); out = set()
    for v in {t, re.sub(r"(?<=[a-z]{3}[aeo])ses\b", "sis", t)}:   # metastases is the plural of metastasis; ketosis and ketose stay apart
        closed = " ".join("".join(p) if len(p) > 1 and all(p) and (len(p[-1].rstrip("*")) > 1 or re.search(r"\d", w)) else w for w in v.split() for p in [w.split("-")])   # CAR-T stays open: CART is another word
        out |= {(tag, form(v)), (tag, re.sub(r"(?<=[A-Za-z]{2}) (?=\d)", "", form(closed)))}
    return frozenset(out)

def same(a, b): return bool(keys(a) & keys(b))

if __name__ == "__main__":   # python3 spelling.py: the pairs that must and must not be the same
    SAME = """fibre fiber; fibres fiber; "randomised trial" "randomized trials"; paediatric* pediatric*; oesophag* esophag*; haemorrhage hemorrhage; tumour* tumor*; oat oats;
              whole-grain "whole grain"; diabetes diabete; coeliac celiac; hospitalisation hospitalizations; disease diseases; centre* center*; organis* organiz*; behaviour behavior;
              leukaemi* leukemi*; "beta blocker" beta-blockers; analyse analyze; sulphonylurea sulfonylurea; programme programs; labelled labeled; foetal fetal; anaemia anemia; litre liter;
              SGLT-2 SGLT2; "SGLT 2" SGLT2; SGLT-2 "SGLT 2"; COVID-19 COVID19; co-infection coinfection; anti-microbial* antimicrobial*; pre-eclampsia preeclampsia; NT-proBNP NTproBNP; x-ray xray;
              "type 2 diabetes" "type-2 diabetes"; "gastro-oesophageal reflux" "gastroesophageal reflux"; "gastro-oesophageal reflux" "gastro-esophageal reflux"; "gastrooesophageal reflux" "gastroesophageal reflux";
              light-headedness lightheadedness; PD-L1 PDL1; MBIs MBI; SSRIs SSRI; ICUs ICU; "hearing aids" "hearing aid"; carcinomas carcinoma; pregnancies pregnancy; calories calorie; biopsies biopsy;
              psychoses psychosis; metastases metastasis; prostheses prosthesis; diagnoses diagnosis; abscesses abscess; illnesses illness; viruses virus; crutches crutch; "meta-analyses" "meta-analysis";
              headaches headache; overdoses overdose; causes cause; abuses abuse; dialyses dialysis; purposes purpose; thromboses thrombosis; oedem* edem*; apnoea apnea; antibiotics antibiotic; clinics clinic; diabetics diabetic; doses dose; bases base"""
    OTHER = """hour hor; virus viru; does de; fibre* fibre; analysis analyse; analyses analyze; "fibre diet" fibre; drug drug*; men man; pulse pulses; CAR-T CART; AED ED; AEDs ED; AIDS aid; SARS SAR; poet pet; goes ges; loess less;
               aerobic aerobics; economic economics; genetic genetics; therapeutic therapeutics; diagnostic diagnostics; news new; basis base; vitamin-D vitamind; "type 2" "type 1"; SGLT-1 SGLT2; IL-6 IL-16; fetal fatal; ketosis ketose; diagnosis diagnose; adiposis adipose; "Mycoplasma pneumonia" "Mycoplasma pneumoniae"; purpose purposis"""
    f = lambda s: [re.findall(r'"[^"]+"|\S+', p) for p in s.split(";")]; bad = [("must be the same", a, b) for a, b in f(SAME) if not same(a + "[tiab]", b + "[tiab]")] + [("must differ", a, b) for a, b in f(OTHER) if same(a + "[tiab]", b + "[tiab]")]
    bad += [("no key", x) for x in ('"Dietary Fiber"[mh]', "(a[tiab] AND b[tiab])", "proBNP(1-76)[tiab]", "[tiab]") if keys(x)] + ([("field", "ti")] if same("fibre[ti]", "fibre[tiab]") else [])
    print("spelling.py:", "all pairs right" if not bad else f"WRONG {bad}"); raise SystemExit(bool(bad))
