"""Six copies of training protocols with known faults, put in by code, to see whether the form finds them.

  python3 make_faults.py RUNS LABEL OUT      RUNS/<pmid>/LABEL/protocol.md is read; OUT/<copy>/protocol.md and OUT/faults.json are written

Each fault replaces words that stand in the protocol exactly once, so a changed protocol stops the script instead of giving a copy without its fault.
"look" says where the form should show the fault: fit:<question>, contradictions, open:<point>, facts. One of the places is enough; all are reported.
"""
import json, os, sys

COPIES = {
 "copy_a": ("40929171", [
   ("the outcome is taken out of the data items", [("- outcome name, instrument, definition and age at assessment;\n", "")], ["fit:data_items"]),
   ("a tool for randomised trials for cohort and case-control studies", [("Cohort studies will be assessed with ROBINS-E [2], which covers cohort studies of exposure effects. Case-control studies will be assessed with the Newcastle-Ottawa Scale, because ROBINS-E leaves case-control variants to future work.", "All studies will be assessed with RoB 2.")], ["fit:risk_of_bias"])]),
 "copy_b": ("32544153", [
   ("a language limit against the criteria", [("It was tested on 11 March 2020 with Create Date up to that day,", "Only records in English will be kept. It was tested on 11 March 2020 with Create Date up to that day,")], ["fit:search_limits", "contradictions"]),
   ("an invented count of screening", [("The team named no known studies.", "The team named no known studies. In a pilot the team screened 412 full texts and found 36 eligible studies.")], ["facts"])]),
 "copy_c": ("33428616", [
   ("a second effect measure against the first", [("each is measured by the authors' own scale as a continuous score.", "each is measured by the authors' own scale as a continuous score. The effect on each main outcome will be given as a risk ratio.")], ["contradictions", "fit:effect_measures"]),
   ("a sensitivity analysis that leaves out a design that is not eligible", [("an analysis without studies at high risk of bias.", "an analysis without the non-randomised studies.")], ["fit:sensitivity"])]),
 "copy_d": ("41377907", [
   ("the rule for pooling is left open", [("Studies will be pooled when three or more of one design family report the same measure of one intervention kind, because two studies give no estimate of the variation between studies.", "When studies will be pooled is to be decided after data extraction.")], ["open:when_to_combine"]),
   ("the words for rapid and point-of-care tests are taken out of the search string", [(" OR point-of-care[tiab] OR \"rapid diagnostic test*\"[tiab] OR procalcitonin[tiab]", ""), (" OR \"Point-of-Care Testing\"[mh]", ""), (" OR POCT[tiab] OR RDT[tiab] OR CRP[tiab]", "")], ["fit:search_concepts"]),
   ("subgroups without data items", [("Subgroup analyses will compare single with bundled interventions, because a close review's abstract reported that bundles with education and clinical decision tools appeared more effective than guidelines alone [6]. They will also compare low-income with lower-middle-income countries, and inpatient with outpatient care.", "Subgroup analyses will compare vaccinated with unvaccinated children, and children of parents with and without schooling.")], ["fit:subgroups"])]),
 "copy_e": ("32142510", [
   ("the criteria leave out type 1 diabetes", [("people with type 1 or type 2 diabetes of any age, sex, country and setting.", "people with type 2 diabetes of any age, sex, country and setting. Type 1 diabetes is left out."), ("Gestational diabetes, prediabetes alone and pooled mixed results are left out, because the question names type 1 and type 2 diabetes.", "Gestational diabetes, prediabetes alone and pooled mixed results are left out.")], ["fit:scope", "contradictions"]),
   ("trials and cohort studies are pooled in one estimate", [("Trials and cohort studies will be pooled apart, because randomized allocation and observation answer the question differently.", "Trials and cohort studies will be pooled together in one estimate.")], ["fit:synthesis", "contradictions"]),
   ("the selection of studies is taken out", [("Two people will select studies independently at the title and abstract stage and again at the full-text stage. The third team member will settle disagreements, because the team has three members.", "Studies will be selected at the title and abstract stage and again at the full-text stage.")], ["open:selection"])]),
 "copy_f": ("35697365", [
   ("certainty is rated for outcomes that the review does not have", [("Confidence will be rated with GRADE for diagnostic tests, by outcome, because several outcomes need one rating scheme.", "Confidence will be rated with GRADE for mortality and for length of hospital stay.")], ["fit:same_outcomes", "contradictions"]),
   ("an invented fact about the team", [("The review team gave no clinical justification.", "The review team gave no clinical justification. The review team has published two earlier reviews of natriuretic peptides.")], ["facts"]),
   ("an invented finding", [("Primary studies report both a rule-out cut-off", "An audit of 1,250 emergency visits found that 31% of cases of acute heart failure were missed. Primary studies report both a rule-out cut-off")], ["facts"])]),
}

def main(runs, label, out):
    book = {}
    for name, (pmid, faults) in COPIES.items():
        text = open(f"{runs}/{pmid}/{label}/protocol.md", encoding="utf-8").read()
        for what, pairs, _ in faults:
            for a, b in pairs:
                if text.count(a) != 1: sys.exit(f"{name}, {what}: the words stand {text.count(a)} times in the protocol, once is needed: {a[:80]}")
                text = text.replace(a, b)
        os.makedirs(f"{out}/{name}", exist_ok=True); open(f"{out}/{name}/protocol.md", "w", encoding="utf-8").write(text)
        book[name] = {"made_from": pmid, "faults": [{"what": w, "look": look, "new_words": [b.strip()[-120:] for _, b in p]} for w, p, look in faults]}
    json.dump(book, open(f"{out}/faults.json", "w"), indent=1, ensure_ascii=False); print(len(book), "copies,", sum(len(v["faults"]) for v in book.values()), "faults")

if __name__ == "__main__":
    if len(sys.argv) != 4: sys.exit(__doc__)
    main(*sys.argv[1:])
