"""Uncertainty, significance and error analysis, with the trace as the unit.

    python -m eval.stats

The other scripts report pooled scores. Steps and sentences inside one trace
are not independent (one model, one problem, one annotator), so here every
comparison resamples whole traces:

1. Step types: classifier vs marker rule (and vs always "development"), on
   the 61 test traces (model trained on the 241 train traces; predictions
   from eval/results/steptypes.json) and on the 10-fold grouped
   cross-validation over all 302 traces. Accuracy and macro-F1 are pooled
   over the steps of the selected traces, as in eval.steptypes. For the
   difference A - B: a 95% confidence interval from a paired bootstrap
   (10,000 resamples of the traces, with replacement) and a paired
   permutation test (in each permutation the two methods' predictions are
   swapped within each trace with probability 1/2). Per type as well.
2. Segmentation: per-trace Pk and WindowDiff on the 11 test traces (from
   eval/results/results.json); the mean difference between MeDRA's
   segmenter and each other method, with a bootstrap CI and an exact
   sign-flip permutation test (all 2^11 sign patterns).
3. Concepts and topics: per-trace F1 on the 30 traces, same tests
   (Monte Carlo sign flips).
   P-values are corrected with Holm's method within each family.
4. Step-type errors: confusion matrix, recall by whether the step opens
   with a lexicon marker, by step length, and examples of the errors in the
   rare types (eval/results/stats_errors.md, for reading).
5. Trace length: Spearman correlation between a trace's length and its
   scores.
6. Locating steps end to end, as the panel does it (paragraph segments with
   a minimum of 8 sentences, typed by the classifier trained on the 241
   train traces), on the 61 test traces: how many of the annotated steps of
   each type, and of the strategy changes (alternative + backtrack), the
   panel shows with the right type, how many of the steps it shows are
   right, and how much of the text a reader must read, against reading the
   whole trace and against searching the marker words. Also with the
   pivots flagged (paragraphs typed as a correction or an alternative
   inside a segment of another type), and the paired bootstrap of that
   change.

Writes eval/results/stats.json, stats.md and stats_errors.md.
"""

from __future__ import annotations

import json
import random
import sys
from collections import Counter
from datetime import date
from itertools import product

import numpy as np
from scipy.stats import spearmanr
from sklearn.model_selection import GroupKFold

from eval.annotations import load_all
from eval.common import RESULTS_DIR, TRAIN_ANNOTATIONS_DIR, git_commit, mine, source_of
from eval.steptypes import CV_FOLDS, Labelled, fit, labelled, predict, step_split
from medra.mining.segment import PARAGRAPH_MIN_SENTENCES, paragraph_boundaries
from medra.mining.steptypes import DEVELOPMENT, StepInput, pivots

B = 10_000  # bootstrap resamples
R = 10_000  # random permutations (when not exhaustive)
SEED = 0
TYPES = ["planning", "development", "verification", "backtrack", "alternative", "conclusion"]
STRATEGY = {"alternative", "backtrack"}  # a change of strategy: trying another way, or undoing a mistake
ES = {"planning": "planificación", "development": "desarrollo", "verification": "verificación",
      "backtrack": "corrección", "alternative": "alternativa", "conclusion": "conclusión"}


# ------------------------------------------------------------- pooled classification, by trace

def confusions(per_trace: list[list[tuple[str, str]]]) -> np.ndarray:
    """One 6x6 confusion matrix (gold row, predicted column) per trace."""
    idx = {t: i for i, t in enumerate(TYPES)}
    out = np.zeros((len(per_trace), len(TYPES), len(TYPES)))
    for k, pairs in enumerate(per_trace):
        for g, p in pairs:
            out[k, idx[g], idx[p]] += 1
    return out


def scores(conf: np.ndarray) -> dict[str, np.ndarray]:
    """Accuracy, macro-F1 (over the types present in the reference, as
    eval.metrics.classification) and per-type F1, for one or many pooled
    confusion matrices (shape (..., 6, 6))."""
    tp = np.diagonal(conf, axis1=-2, axis2=-1)
    gold = conf.sum(-1)
    pred = conf.sum(-2)
    with np.errstate(invalid="ignore", divide="ignore"):
        precision = np.where(pred > 0, tp / pred, 0.0)
        recall = np.where(gold > 0, tp / gold, 0.0)
        f1 = np.where(precision + recall > 0, 2 * precision * recall / (precision + recall), 0.0)
    present = gold > 0
    out = {"accuracy": tp.sum(-1) / conf.sum((-2, -1)),
           "macro_f1": (f1 * present).sum(-1) / present.sum(-1)}
    for i, t in enumerate(TYPES):
        out[f"f1_{t}"] = f1[..., i]
    return out


def compare_pooled(a: np.ndarray, b: np.ndarray, rng: np.random.Generator) -> dict:
    """A - B for pooled scores; a and b are per-trace confusions of the same
    traces. Bootstrap CI and paired permutation p-value (two-sided)."""
    n = len(a)
    obs_a, obs_b = scores(a.sum(0)), scores(b.sum(0))
    idx = rng.integers(0, n, size=(B, n))
    boot_a, boot_b = scores(a[idx].sum(1)), scores(b[idx].sum(1))
    swap = rng.random((R, n)) < 0.5  # True: the trace's predictions are swapped
    da = np.einsum("rn,nij->rij", (~swap).astype(float), a) + np.einsum("rn,nij->rij", swap.astype(float), b)
    db = np.einsum("rn,nij->rij", swap.astype(float), a) + np.einsum("rn,nij->rij", (~swap).astype(float), b)
    perm_a, perm_b = scores(da), scores(db)
    out = {}
    for key in obs_a:
        diff = float(obs_a[key] - obs_b[key])
        boot = boot_a[key] - boot_b[key]
        perm = perm_a[key] - perm_b[key]
        out[key] = {"a": float(obs_a[key]), "b": float(obs_b[key]), "diff": diff,
                    "ci": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
                    "p": float((np.sum(np.abs(perm) >= abs(diff) - 1e-12) + 1) / (R + 1))}
    return out


def per_trace_wins(a: np.ndarray, b: np.ndarray) -> dict:
    acc_a = np.trace(a, axis1=1, axis2=2) / a.sum((1, 2))
    acc_b = np.trace(b, axis1=1, axis2=2) / b.sum((1, 2))
    return {"better": int(np.sum(acc_a > acc_b)), "equal": int(np.sum(acc_a == acc_b)),
            "worse": int(np.sum(acc_a < acc_b))}


# ------------------------------------------------------------- per-trace means

def compare_means(x: list[float], y: list[float], rng: np.random.Generator) -> dict:
    """Mean of x - y over traces: bootstrap CI and sign-flip permutation p
    (exact when there are at most 16 traces)."""
    d = np.array(x) - np.array(y)
    n = len(d)
    boot = d[rng.integers(0, n, size=(B, n))].mean(1)
    if n <= 16:
        signs = np.array(list(product([1, -1], repeat=n)))
    else:
        signs = rng.choice([1, -1], size=(R, n))
    perm = (signs * d).mean(1)
    p = float(np.mean(np.abs(perm) >= abs(d.mean()) - 1e-12)) if n <= 16 else \
        float((np.sum(np.abs(perm) >= abs(d.mean()) - 1e-12) + 1) / (R + 1))
    return {"mean_a": float(np.mean(x)), "mean_b": float(np.mean(y)), "diff": float(d.mean()),
            "ci": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))], "p": p,
            "a_better": int(np.sum(d > 0)), "equal": int(np.sum(d == 0)), "b_better": int(np.sum(d < 0)), "n": n}


def holm(ps: list[float]) -> list[float]:
    order = sorted(range(len(ps)), key=ps.__getitem__)
    out, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        out[i] = running
    return out


# ------------------------------------------------------------- data

def step_data() -> tuple[dict[str, Labelled], list[str], list[str]]:
    by_trace = labelled(load_all(status="corrected"))
    by_trace.update(labelled(load_all(status="corrected", directory=TRAIN_ANNOTATIONS_DIR)))
    train_ids, test_ids = step_split(sorted(by_trace))
    return by_trace, train_ids, test_ids


def cv_predictions(by_trace: dict[str, Labelled], settings: dict) -> dict[str, list[str]]:
    """The 10-fold grouped CV of eval.steptypes, kept per trace."""
    everything = [x for t in sorted(by_trace) for x in by_trace[t]]
    preds: list[str | None] = [None] * len(everything)
    for fit_on, held in GroupKFold(n_splits=CV_FOLDS).split(everything, groups=[t for _, _, t in everything]):
        model = fit([everything[i] for i in fit_on], **settings)
        for i, (_, p) in zip(held, predict(model, [everything[i] for i in held])):
            preds[i] = p
    out: dict[str, list[str]] = {}
    for (_, _, t), p in zip(everything, preds):
        out.setdefault(t, []).append(p)
    return out


# ------------------------------------------------------------- analyses

def step_type_tests(by_trace, ids, preds, rng) -> dict:
    gold = [[g for _, g, _ in by_trace[t]] for t in ids]
    clf = confusions([list(zip(g, preds[t])) for g, t in zip(gold, ids)])
    rule = confusions([[(g, s.marker_type or DEVELOPMENT) for s, g, _ in by_trace[t]] for t in ids])
    maj = confusions([[(g, DEVELOPMENT) for g in gs] for gs in gold])
    return {"traces": len(ids), "steps": int(clf.sum()),
            "classifier_vs_rule": compare_pooled(clf, rule, rng), "classifier_vs_majority": compare_pooled(clf, maj, rng),
            "rule_vs_majority": compare_pooled(rule, maj, rng), "wins_vs_rule": per_trace_wins(clf, rule),
            "confusion": clf.sum(0).astype(int).tolist()}


def error_analysis(by_trace, ids, preds) -> tuple[dict, list[str]]:
    """Where the classifier goes wrong (CV predictions over all traces)."""
    rows = []  # (gold, pred, opener marker type, sentences in step, opener text, trace)
    for t in ids:
        m = mine(t)
        a = next(iter(load_for(t)))
        for k, ((s, g, _), p) in enumerate(zip(by_trace[t], preds[t])):
            last = (a.starts[k + 1] if k + 1 < len(a.starts) else len(m.spans))
            rows.append((g, p, s.marker_type, last - a.starts[k], s.opener, t))

    by_marker = {}
    for g in TYPES:
        sub = [r for r in rows if r[0] == g]
        groups = {"same": [r for r in sub if r[2] == g], "other": [r for r in sub if r[2] and r[2] != g],
                  "none": [r for r in sub if not r[2]]}
        by_marker[g] = {k: {"n": len(v), "recall": (sum(r[1] == g for r in v) / len(v)) if v else None}
                        for k, v in groups.items()}

    bins = [(1, 2), (3, 5), (6, 10), (11, 10_000)]
    by_length = {}
    for lo, hi in bins:
        sub = [r for r in rows if lo <= r[3] <= hi]
        key = f"{lo}-{hi}" if hi < 10_000 else f"{lo}+"
        by_length[key] = {"n": len(sub), "accuracy": sum(r[0] == r[1] for r in sub) / len(sub) if sub else None,
                          **{f"recall_{g}": (sum(r[1] == g for r in sub if r[0] == g) / n if (n := sum(r[0] == g for r in sub)) else None)
                             for g in ("backtrack", "alternative")}}

    examples = []
    rnd = random.Random(SEED)
    for g in ("backtrack", "alternative", "verification"):
        wrong = [r for r in rows if r[0] == g and r[1] != g]
        rnd.shuffle(wrong)
        examples.append(f"## {g}: {len(wrong)} errores; muestra aleatoria de 25\n")
        for r in wrong[:25]:
            opener = " ".join(r[4].split())[:140]
            examples.append(f"- **{r[1]}** · marcador {r[2] or '-'} · {r[3]} frases · {r[5]}: {opener}")
        examples.append("")
    return {"by_opener_marker": by_marker, "by_step_length": by_length,
            "step_length_median": {g: float(np.median([r[3] for r in rows if r[0] == g])) for g in TYPES}}, examples


_ANNOTATIONS: dict = {}


def load_for(trace_id: str):
    if not _ANNOTATIONS:
        for a in load_all(status="corrected") + load_all(status="corrected", directory=TRAIN_ANNOTATIONS_DIR):
            _ANNOTATIONS[a.trace_id] = a
    return [_ANNOTATIONS[trace_id]]


def length_effects(by_trace, ids, preds, seg_rows) -> dict:
    n_sent = [len(mine(t).spans) for t in ids]
    acc = [np.mean([g == p for (_, g, _), p in zip(by_trace[t], preds[t])]) for t in ids]
    rule_acc = [np.mean([g == (s.marker_type or DEVELOPMENT) for s, g, _ in by_trace[t]]) for t in ids]
    rho, p = spearmanr(n_sent, acc)
    rho_r, p_r = spearmanr(n_sent, rule_acc)
    terciles = np.percentile(n_sent, [100 / 3, 200 / 3])
    groups = {}
    for name, lo, hi in (("cortas", 0, terciles[0]), ("medias", terciles[0], terciles[1]), ("largas", terciles[1], 1e9)):
        sel = [i for i, n in enumerate(n_sent) if lo < n <= hi or (name == "cortas" and n <= hi and lo == 0)]
        pairs = [(g, p) for i in sel for (_, g, _), p in zip(by_trace[ids[i]], preds[ids[i]])]
        groups[name] = {"traces": len(sel), "sentences": [int(min(n_sent[i] for i in sel)), int(max(n_sent[i] for i in sel))],
                        "accuracy": float(np.mean([g == p for g, p in pairs]))}
    within = {}
    for source in ("deepseek", "openthoughts"):
        sel = [i for i, t in enumerate(ids) if source_of(t) == source]
        rho_k, p_k = spearmanr([n_sent[i] for i in sel], [acc[i] for i in sel])
        within[source] = {"traces": len(sel), "spearman_rho": float(rho_k), "p": float(p_k),
                          "accuracy": float(np.mean([acc[i] for i in sel])),
                          "median_sentences": float(np.median([n_sent[i] for i in sel]))}
    seg_n = [r["sentences"] for r in seg_rows]
    wd = [r["segmentation"]["paragraphs_min"]["windowdiff"] for r in seg_rows]
    rho_s, p_s = spearmanr(seg_n, wd)
    return {"step_types": {"traces": len(ids), "spearman_rho": float(rho), "p": float(p),
                           "rule_spearman_rho": float(rho_r), "rule_p": float(p_r), "by_tercile": groups,
                           "by_source": within,
                           "sentences_range": [min(n_sent), max(n_sent)]},
            "segmentation": {"traces": len(seg_rows), "spearman_rho": float(rho_s), "p": float(p_s)}}


def locate(by_trace, train_ids, test_ids, settings, rng) -> dict:
    """Section 6 of the module docstring."""
    model = fit([x for t in train_ids for x in by_trace[t]], **settings)
    variants = {"panel": lambda m, a: paragraph_boundaries(m.features, PARAGRAPH_MIN_SENTENCES),
                "paragraphs": lambda m, a: paragraph_boundaries(m.features, 1),
                "reference": lambda m, a: list(a.starts)}
    out = {name: locate_with(by_trace, test_ids, model, get, rng) for name, get in variants.items()}
    out["panel_pivots"] = locate_with(by_trace, test_ids, model, variants["panel"], rng, with_pivots=True)
    out["pivots_vs_panel"] = {k: pivot_gain(out["panel"], out["panel_pivots"], k, rng) for k in ("strategy", "backtrack", "alternative")}
    return out


def pivot_gain(base: dict, flagged: dict, kind: str, rng) -> dict:
    """Paired bootstrap over the traces of the change in pooled recall and
    precision when the pivots are flagged (same traces, same classifier)."""
    rows = [(a["types"][kind], b["types"][kind]) for a, b in zip(base["per_trace"], flagged["per_trace"])]
    arr = {f"{side}_{k}": np.array([r[i][k] for r in rows]) for i, side in enumerate(("a", "b"))
           for k in ("gold", "found", "shown", "shown_right")}
    idx = rng.integers(0, len(rows), size=(B, len(rows)))
    s = lambda k: arr[k][idx].sum(1)  # noqa: E731
    rec = s("b_found") / np.maximum(s("b_gold"), 1) - s("a_found") / np.maximum(s("a_gold"), 1)
    pre = s("b_shown_right") / np.maximum(s("b_shown"), 1) - s("a_shown_right") / np.maximum(s("a_shown"), 1)
    tot = {k: int(v.sum()) for k, v in arr.items()}
    return {"recall_diff": tot["b_found"] / tot["b_gold"] - tot["a_found"] / tot["a_gold"],
            "recall_diff_ci": [float(np.percentile(rec, 2.5)), float(np.percentile(rec, 97.5))],
            "precision_diff": tot["b_shown_right"] / max(tot["b_shown"], 1) - tot["a_shown_right"] / max(tot["a_shown"], 1),
            "precision_diff_ci": [float(np.percentile(pre, 2.5)), float(np.percentile(pre, 97.5))]}


def locate_with(by_trace, test_ids, model, get_starts, rng, with_pivots=False) -> dict:
    """with_pivots: the panel also flags, inside each segment, the paragraphs
    typed as a correction or an alternative (medra.mining.steptypes.pivots);
    each flag counts as one more shown step, of the paragraph's type."""
    per_trace = []
    for t in test_ids:
        m, a = mine(t), load_for(t)[0]
        n = len(m.spans)
        starts = get_starts(m, a)
        def type_of(first: int, last: int) -> str:
            return model.predict(StepInput(opener=m.text[m.spans[first][0]:m.spans[first][1]],
                                           text=m.text[m.spans[first][0]:m.spans[last][1]],
                                           marker_type=m.features[first].marker_type, first=first == 0))
        segs = []
        para_starts = paragraph_boundaries(m.features, 1)
        for i, first in enumerate(starts):
            last = (starts[i + 1] if i + 1 < len(starts) else n) - 1
            ty = type_of(first, last)
            segs.append((first, last, ty))
            if with_pivots:
                segs += pivots(first, last, para_starts, ty, type_of)
        gold = list(zip(a.starts, a.types))
        hits = [i for i, f in enumerate(m.features) if i and f.marker_type in STRATEGY]
        row = {"trace": t, "sentences": n, "segments": len(segs), "types": {}}
        # A shown step "covers" an annotated start s when s lies in it, or is the
        # sentence just before it (boundaries are scored within one sentence).
        covers = lambda seg, s: seg[0] - 1 <= s <= seg[1]  # noqa: E731
        for kind, want in [(ty, {ty}) for ty in TYPES] + [("strategy", STRATEGY)]:
            g = [s for s, ty in gold if ty in want]
            shown = [seg for seg in segs if seg[2] in want]
            row["types"][kind] = {
                "gold": len(g), "found": sum(any(covers(seg, s) for seg in shown) for s in g),
                "shown": len(shown), "shown_right": sum(any(covers(seg, s) for s in g) for seg in shown),
                "read": len({i for seg in shown for i in range(seg[0], seg[1] + 1)})}
        # Every annotated step, found if a shown step of its own type covers it.
        row["types"]["all"] = {"gold": len(gold), "found": sum(any(covers(seg, s) and seg[2] == ty for seg in segs)
                                                               for s, ty in gold),
                               "shown": len(segs), "shown_right": sum(any(covers(seg, s) and seg[2] == ty for s, ty in gold)
                                                                       for seg in segs), "read": n}
        g = [s for s, ty in gold if ty in STRATEGY]
        row["search"] = {"gold": len(g), "found": sum(any(abs(h - s) <= 1 for h in hits) for s in g),
                         "shown": len(hits), "shown_right": sum(any(abs(h - s) <= 1 for s in g) for h in hits),
                         "read": len(hits)}
        per_trace.append(row)

    def pooled(get) -> dict:
        rows = [get(r) for r in per_trace]
        tot = {k: sum(r[k] for r in rows) for k in ("gold", "found", "shown", "shown_right", "read")}
        sentences = sum(r["sentences"] for r in per_trace)
        idx = rng.integers(0, len(rows), size=(B, len(rows)))
        arr = {k: np.array([r[k] for r in rows]) for k in ("gold", "found", "shown", "shown_right", "read")}
        rec = arr["found"][idx].sum(1) / np.maximum(arr["gold"][idx].sum(1), 1)
        pre = arr["shown_right"][idx].sum(1) / np.maximum(arr["shown"][idx].sum(1), 1)
        return {**tot, "recall": tot["found"] / tot["gold"] if tot["gold"] else None,
                "recall_ci": [float(np.percentile(rec, 2.5)), float(np.percentile(rec, 97.5))],
                "precision": tot["shown_right"] / tot["shown"] if tot["shown"] else None,
                "precision_ci": [float(np.percentile(pre, 2.5)), float(np.percentile(pre, 97.5))],
                "read_share": tot["read"] / sentences}

    return {"traces": len(test_ids), "sentences": sum(r["sentences"] for r in per_trace),
            "segments": sum(r["segments"] for r in per_trace),
            "gold_steps": sum(r["types"][t]["gold"] for r in per_trace for t in TYPES),
            "panel": {kind: pooled(lambda r, k=kind: r["types"][k]) for kind in TYPES + ["strategy", "all"]},
            "search": pooled(lambda r: r["search"]), "per_trace": per_trace}


def segmentation_tests(res: dict, rng) -> dict:
    test = [r for r in res["per_trace"] if r["split"] == "test"]
    out = {}
    for metric in ("windowdiff", "pk"):
        comps = {other: compare_means([r["segmentation"]["paragraphs_min"][metric] for r in test],
                                      [r["segmentation"][other][metric] for r in test], rng)
                 for other in ("cohesion", "tuned", "paragraphs", "texttiling", "markers", "fixed")}
        comps["tuned_vs_cohesion"] = compare_means([r["segmentation"]["tuned"][metric] for r in test],
                                                   [r["segmentation"]["cohesion"][metric] for r in test], rng)
        for key, p in zip(comps, holm([c["p"] for c in comps.values()])):
            comps[key]["p_holm"] = p
        out[metric] = comps
    return out


def concept_topic_tests(res: dict, rng) -> dict:
    rows = [r for r in res["per_trace"] if r["concepts"] and r["topics"]]
    comps = {
        "concepts_f1": compare_means([r["concepts"]["medra"]["f1"] for r in rows],
                                     [r["concepts"]["frequency"]["f1"] for r in rows], rng),
        "concepts_lenient_f1": compare_means([r["concepts"]["medra"]["lenient_f1"] for r in rows],
                                             [r["concepts"]["frequency"]["lenient_f1"] for r in rows], rng),
        "topics_f1": compare_means([r["topics"]["louvain"]["f1"] for r in rows],
                                   [r["topics"]["agglomerative"]["f1"] for r in rows], rng),
        "topics_coverage": compare_means([r["topics"]["louvain"]["coverage"] for r in rows],
                                         [r["topics"]["agglomerative"]["coverage"] for r in rows], rng),
    }
    for key, p in zip(comps, holm([c["p"] for c in comps.values()])):
        comps[key]["p_holm"] = p
    return comps


# ------------------------------------------------------------- report

def fmt_p(p: float) -> str:
    return "< 0,001" if p < 0.001 else f"{p:.3f}".replace(".", ",")


def num(x: float, d: int = 2) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def report(r: dict) -> str:
    L = ["# Incertidumbre, significación y errores", "",
         f"`python -m eval.stats`, {r['date']}, commit {r['commit']}. La unidad de remuestreo es la traza: "
         f"bootstrap pareado ({B} remuestreos) para el intervalo del 95 % y prueba de permutación pareada "
         "(intercambio de las dos predicciones dentro de cada traza) para el valor p. Holm dentro de cada familia.", ""]
    for name, block in (("Test (61 trazas)", r["step_types"]["test"]), ("Validación cruzada (302 trazas)", r["step_types"]["cv"])):
        L += [f"## Tipo de paso: {name}, {block['steps']} pasos", "",
              "| Comparación | Métrica | A | B | A − B | IC 95 % | p |", "|---|---|---|---|---|---|---|"]
        for comp, label in (("classifier_vs_rule", "Clasificador − regla"), ("classifier_vs_majority", "Clasificador − «desarrollo»"),
                            ("rule_vs_majority", "Regla − «desarrollo»")):
            for key in ["accuracy", "macro_f1"] + [f"f1_{t}" for t in TYPES]:
                if comp != "classifier_vs_rule" and key.startswith("f1_"):
                    continue
                c = block[comp][key]
                L.append(f"| {label} | {key} | {num(c['a'])} | {num(c['b'])} | {num(c['diff'])} "
                         f"| [{num(c['ci'][0])}, {num(c['ci'][1])}] | {fmt_p(c['p'])} |")
        w = block["wins_vs_rule"]
        L += ["", f"Exactitud por traza, clasificador frente a regla: mejor en {w['better']}, igual en {w['equal']}, "
                  f"peor en {w['worse']}.", ""]
    L += ["## Matriz de confusión (validación cruzada, 302 trazas; filas = referencia)", "",
          "| | " + " | ".join(ES[t] for t in TYPES) + " | Cobertura |", "|---" * (len(TYPES) + 2) + "|"]
    conf = r["step_types"]["cv"]["confusion"]
    for i, t in enumerate(TYPES):
        L.append(f"| {ES[t]} | " + " | ".join(str(v) for v in conf[i]) + f" | {num(conf[i][i] / sum(conf[i]))} |")
    e = r["errors"]
    L += ["", "## Cobertura según el marcador que abre el paso (validación cruzada)", "",
          "| Tipo | Marcador del mismo tipo (n, cobertura) | De otro tipo | Sin marcador | Mediana de frases por paso |",
          "|---|---|---|---|---|"]
    for t in TYPES:
        b = e["by_opener_marker"][t]
        cell = lambda k: f"{b[k]['n']}, {num(b[k]['recall']) if b[k]['recall'] is not None else '—'}"  # noqa: E731
        L.append(f"| {ES[t]} | {cell('same')} | {cell('other')} | {cell('none')} | {num(e['step_length_median'][t], 0)} |")
    L += ["", "## Según la longitud del paso (validación cruzada)", "",
          "| Frases | Pasos | Exactitud | Cobertura corrección | Cobertura alternativa |", "|---|---|---|---|---|"]
    for k, v in e["by_step_length"].items():
        f = lambda x: num(x) if x is not None else "—"  # noqa: E731
        L.append(f"| {k} | {v['n']} | {f(v['accuracy'])} | {f(v['recall_backtrack'])} | {f(v['recall_alternative'])} |")
    s = r["segmentation"]
    L += ["", "## Segmentación: MeDRA (párrafos + mín. 8) frente a cada método, 11 trazas de prueba", "",
          "| B | Métrica | MeDRA | B | MeDRA − B | IC 95 % | p exacto | p Holm | MeDRA mejor / igual / peor |",
          "|---|---|---|---|---|---|---|---|---|"]
    for metric in ("windowdiff", "pk"):
        for k, c in s[metric].items():
            L.append(f"| {k} | {metric} | {num(c['mean_a'], 3)} | {num(c['mean_b'], 3)} | {num(c['diff'], 3)} "
                     f"| [{num(c['ci'][0], 3)}, {num(c['ci'][1], 3)}] | {fmt_p(c['p'])} | {fmt_p(c['p_holm'])} "
                     f"| {c['b_better']} / {c['equal']} / {c['a_better']} |")
    L += ["", "(Pk y WindowDiff: menor es mejor, así que «MeDRA mejor» cuenta las trazas con diferencia negativa. "
              "La fila tuned_vs_cohesion compara el segmentador de cohesión ajustado con el sin ajustar.)", "",
          "## Conceptos y temas (30 trazas)", "", "| Comparación | A | B | A − B | IC 95 % | p | p Holm |", "|---|---|---|---|---|---|---|"]
    for k, c in r["concepts_topics"].items():
        L.append(f"| {k} | {num(c['mean_a'])} | {num(c['mean_b'])} | {num(c['diff'])} | [{num(c['ci'][0])}, {num(c['ci'][1])}] "
                 f"| {fmt_p(c['p'])} | {fmt_p(c['p_holm'])} |")
    le = r["length"]
    L += ["", "## Longitud de la traza", "",
          f"Tipo de paso (validación cruzada, {le['step_types']['traces']} trazas de {le['step_types']['sentences_range'][0]} a "
          f"{le['step_types']['sentences_range'][1]} frases): Spearman entre frases y exactitud por traza "
          f"ρ = {num(le['step_types']['spearman_rho'])} (p {fmt_p(le['step_types']['p'])}); regla "
          f"ρ = {num(le['step_types']['rule_spearman_rho'])} (p {fmt_p(le['step_types']['rule_p'])}).", ""]
    for k, v in le["step_types"]["by_tercile"].items():
        L.append(f"- {k}: {v['traces']} trazas de {v['sentences'][0]} a {v['sentences'][1]} frases, exactitud {num(v['accuracy'])}")
    L += ["", f"Segmentación (MeDRA, {le['segmentation']['traces']} trazas): Spearman entre frases y WindowDiff "
              f"ρ = {num(le['segmentation']['spearman_rho'])} (p {fmt_p(le['segmentation']['p'])}).", ""]
    lo = r["locate"]["panel"]
    L += [f"## Localizar pasos de principio a fin ({lo['traces']} trazas de prueba, {lo['sentences']} frases, "
          f"{lo['gold_steps']} pasos anotados; el panel muestra {lo['segments']} tramos)", "",
          "| Qué se busca | Anotados | Encontrados | Cobertura (IC 95 %) | Mostrados | Correctos | Precisión (IC 95 %) | Texto que hay que leer |",
          "|---|---|---|---|---|---|---|---|"]
    for k, v in list(lo["panel"].items()) + [("search", lo["search"])]:
        label = {"strategy": "Cambios de estrategia (panel)", "search": "Cambios de estrategia (buscar marcadores)",
                 "all": "Todos los pasos, con su tipo"}.get(k, ES.get(k, k))
        L.append(f"| {label} | {v['gold']} | {v['found']} | {num(v['recall'])} [{num(v['recall_ci'][0])}, {num(v['recall_ci'][1])}] "
                 f"| {v['shown']} | {v['shown_right']} | {num(v['precision'])} [{num(v['precision_ci'][0])}, {num(v['precision_ci'][1])}] "
                 f"| {num(100 * v['read_share'], 0)} % |")
    L += ["", "## Variantes de la segmentación del panel (mismas trazas y mismo clasificador)", "",
          "| Tramos | Tramos mostrados | Todos los pasos: cobertura | Precisión | Cambios de estrategia: cobertura "
          "| Precisión | Texto que hay que leer | Corrección: encontrados / anotados | Conclusión: cobertura |",
          "|---|---|---|---|---|---|---|---|---|"]
    for name, label in (("panel", f"Párrafos + mín. {PARAGRAPH_MIN_SENTENCES} (el panel)"), ("paragraphs", "Cada párrafo"),
                        ("panel_pivots", f"Párrafos + mín. {PARAGRAPH_MIN_SENTENCES}, con los giros marcados"),
                        ("reference", "Fronteras de la referencia")):
        v = r["locate"][name]
        a, st_, bt, cc = v["panel"]["all"], v["panel"]["strategy"], v["panel"]["backtrack"], v["panel"]["conclusion"]
        L.append(f"| {label} | {v['panel']['all']['shown']} | {num(a['recall'])} | {num(a['precision'])} | {num(st_['recall'])} "
                 f"| {num(st_['precision'])} | {num(100 * st_['read_share'], 0)} % | {bt['found']} / {bt['gold']} | {num(cc['recall'])} |")
    L += ["", "Giros marcados frente al panel sin ellos (bootstrap pareado por traza, IC 95 %): " + "; ".join(
        f"{ {'strategy': 'cambios de estrategia', 'backtrack': 'corrección', 'alternative': 'alternativa'}[k]}: cobertura "
        f"{'+' if g['recall_diff'] >= 0 else ''}{num(g['recall_diff'])} [{num(g['recall_diff_ci'][0])}, {num(g['recall_diff_ci'][1])}], "
        f"precisión {'+' if g['precision_diff'] >= 0 else ''}{num(g['precision_diff'])} [{num(g['precision_diff_ci'][0])}, {num(g['precision_diff_ci'][1])}]"
        for k, g in r["locate"]["pivots_vs_panel"].items()) + "."]
    bs = r["length"]["step_types"]["by_source"]
    L += ["", "Longitud dentro de cada fuente (validación cruzada): " + "; ".join(
        f"{k}: {v['traces']} trazas, mediana {num(v['median_sentences'], 0)} frases, exactitud {num(v['accuracy'])}, "
        f"ρ = {num(v['spearman_rho'])} (p {fmt_p(v['p'])})" for k, v in bs.items()) + "."]
    return "\n".join(L) + "\n"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    rng = np.random.default_rng(SEED)
    st = json.loads((RESULTS_DIR / "steptypes.json").read_text(encoding="utf-8"))
    res = json.loads((RESULTS_DIR / "results.json").read_text(encoding="utf-8"))
    settings = st["settings"]
    by_trace, train_ids, test_ids = step_data()
    assert test_ids == st["split"]["test"], "the classifier's split changed; re-run eval.steptypes"
    cv = cv_predictions(by_trace, settings)
    cv_ids = sorted(by_trace)
    out = {"date": date.today().isoformat(), "commit": git_commit(), "bootstrap": B, "permutations": R, "seed": SEED,
           "step_types": {"test": step_type_tests(by_trace, test_ids, st["test_predictions"], rng),
                          "cv": step_type_tests(by_trace, cv_ids, cv, rng)}}
    # The pooled numbers must be the ones eval.steptypes reported.
    for part, ref in (("test", st["test"]["classifier"]), ("cv", st["cv"]["classifier"])):
        got = out["step_types"][part]["classifier_vs_rule"]["accuracy"]["a"]
        assert abs(got - ref["accuracy"]) < 1e-9, (part, got, ref["accuracy"])
    out["errors"], examples = error_analysis(by_trace, cv_ids, cv)
    out["length"] = length_effects(by_trace, cv_ids, cv, res["per_trace"])
    out["segmentation"] = segmentation_tests(res, rng)
    out["concepts_topics"] = concept_topic_tests(res, rng)
    out["locate"] = locate(by_trace, train_ids, test_ids, settings, rng)
    (RESULTS_DIR / "stats.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    md = report(out)
    (RESULTS_DIR / "stats.md").write_text(md, encoding="utf-8")
    (RESULTS_DIR / "stats_errors.md").write_text(
        "# Errores del clasificador en los tipos difíciles (validación cruzada)\n\n"
        "Formato: **predicción** · marcador del léxico al inicio · frases del paso · traza: primeras palabras.\n\n"
        + "\n".join(examples) + "\n", encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
