"""Efficiency benchmark: cost per update as the text grows.

    python -m eval.bench                # ~30,000 words
    python -m eval.bench --words 10000

The evaluation traces are joined (and repeated if needed) into one long text
and streamed word by word, about the size of a DeepSeek streaming chunk,
through the same TextMiner and ViewPresenter the server uses. For every chunk
that commits a sentence (and so produces a MiningUpdate) the time of
miner.feed and of presenter.present is recorded against the words so far.

The miner rebuilds the snapshot (segments, TF-IDF, PMI, topics) from its
per-sentence counts on each update, so its cost grows with the text; the
question is whether it stays well below the time between sentences of a live
stream. The server also throttles views to at most 5 per second
(pipeline.MIN_VIEW_INTERVAL), which this benchmark does not do: here every
update is presented, the worst case.

Also recorded per update: the process's resident memory, and the size of
the ViewUpdate the server would send to the browser (JSON bytes; measured
outside the timings). With --profile, a cProfile of the updates after
5,000 and after 25,000 words shows which stages take the time.

Writes eval/results/bench.json and bench.md. Timings depend on the machine;
the report records it.
"""

from __future__ import annotations

import argparse
import cProfile
import ctypes
import json
import pstats
import platform
import re
import sys
import time
from datetime import date

import numpy as np

from eval.common import RESULTS_DIR, get_trace, git_commit, trace_ids
from medra.contracts import TextChunk
from medra.mining.language import load_nlp
from medra.mining.miner import TextMiner
from medra.present import ViewPresenter

BUCKET_WORDS = 5000


def rss_mb() -> float:
    """Resident memory of this process, in MB (Windows or POSIX)."""
    if sys.platform == "win32":
        class Counters(ctypes.Structure):
            _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
        c = Counters()
        c.cb = ctypes.sizeof(c)
        get_info = ctypes.windll.kernel32.K32GetProcessMemoryInfo
        get_info.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong]
        get_current = ctypes.windll.kernel32.GetCurrentProcess
        get_current.restype = ctypes.c_void_p
        get_info(get_current(), ctypes.byref(c), c.cb)
        return c.WorkingSetSize / 2**20
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def long_text(target_words: int) -> str:
    parts, words = [], 0
    traces = [get_trace(t).reasoning for t in trace_ids()]
    while words < target_words:
        for text in traces:
            parts.append(text)
            words += len(text.split())
            if words >= target_words:
                break
    return "\n\n".join(parts)


def run(target_words: int) -> dict:
    text = long_text(target_words)
    chunks = re.findall(r"\S+\s*|\s+", text)
    miner = TextMiner("bench")
    presenter = ViewPresenter()
    rows = []  # (words so far, miner ms, presenter ms, view KB, memory MB)
    load_nlp("en"), load_nlp("es")  # loaded once at server start, not per session
    start_mb = rss_mb()
    words = 0
    started = time.perf_counter()
    for seq, piece in enumerate(chunks):
        words += bool(piece.strip())
        final = seq == len(chunks) - 1
        t0 = time.perf_counter()
        update = miner.feed(TextChunk(session_id="bench", seq=seq, channel="reasoning", text=piece, t=0.0, final=final))
        t1 = time.perf_counter()
        if update is not None:
            view = presenter.present(update)
            t2 = time.perf_counter()
            view_kb = len(view.model_dump_json()) / 1024 if view is not None else 0.0
            rows.append((words, (t1 - t0) * 1000, (t2 - t1) * 1000, view_kb, rss_mb()))
            started += time.perf_counter() - t2  # the measurements are not part of the throughput
    total = time.perf_counter() - started

    buckets = []
    for lo in range(0, words, BUCKET_WORDS):
        sel = [r for r in rows if lo < r[0] <= lo + BUCKET_WORDS]
        if not sel:
            continue
        m = np.array([r[1] for r in sel])
        both = np.array([r[1] + r[2] for r in sel])
        buckets.append({"words": f"{lo + 1}-{lo + BUCKET_WORDS}", "updates": len(sel),
                        "miner_p50_ms": float(np.percentile(m, 50)), "miner_p95_ms": float(np.percentile(m, 95)),
                        "total_p50_ms": float(np.percentile(both, 50)), "total_p95_ms": float(np.percentile(both, 95)),
                        "view_kb_p50": float(np.percentile([r[3] for r in sel], 50)),
                        "memory_mb_max": float(max(r[4] for r in sel))})
    return {
        "date": date.today().isoformat(),
        "commit": git_commit(),
        "machine": {"platform": platform.platform(), "processor": platform.processor(),
                    "python": platform.python_version()},
        "words": words,
        "chunks": len(chunks),
        "updates": len(rows),
        "seconds": round(total, 2),
        "words_per_second": round(words / total, 1),
        "memory_mb_start": round(start_mb, 1),
        "sentences_per_second": round(len(rows) / total, 1),
        "buckets": buckets,
    }


def report(r: dict) -> str:
    lines = ["# Eficiencia de MeDRA", "",
             f"`python -m eval.bench`, {r['date']}, commit {r['commit']}. Máquina: {r['machine']['platform']}, "
             f"{r['machine']['processor'] or 'CPU desconocida'}, Python {r['machine']['python']}.", "",
             f"{r['words']} palabras en {r['chunks']} trozos de una palabra, {r['updates']} actualizaciones "
             f"(una por trozo que cierra al menos una frase). Minero + presentador en cada actualización (sin el "
             f"límite de 5 vistas/s del servidor): {r['seconds']} s en total, **{r['words_per_second']} palabras/s** "
             f"sostenidas de media.", "",
             "| Palabras ya recibidas | Actualizaciones | Minero p50 (ms) | Minero p95 (ms) | Total p50 (ms) "
             "| Total p95 (ms) | Vista p50 (KB) | Memoria máx. (MB) |", "|---|---|---|---|---|---|---|---|"]
    for b in r["buckets"]:
        lines.append(f"| {b['words']} | {b['updates']} | {b['miner_p50_ms']:.1f} | {b['miner_p95_ms']:.1f} "
                     f"| {b['total_p50_ms']:.1f} | {b['total_p95_ms']:.1f} | {b['view_kb_p50']:.1f} "
                     f"| {b['memory_mb_max']:.0f} |")
    lines.append(f"\nMemoria del proceso al empezar (modelos de spaCy cargados): {r['memory_mb_start']:.0f} MB.")
    for p in r.get("profile", []):
        lines += ["", f"Perfil (cProfile) de {p['updates']} actualizaciones tras {p['after_words']} palabras: "
                  f"{p['ms_per_update']:.1f} ms por actualización con el perfilador.", "",
                  "| Etapa | Parte del tiempo |", "|---|---|"]
        lines += [f"| {k} | {v:.0%} |" for k, v in p["shares"].items()]
    return "\n".join(lines) + "\n"


# Stages of one update, by the function that does them (cumulative time).
STAGES = {
    "spaCy y extracción de términos (oraciones nuevas)": ("miner.py", "_commit"),
    "Segmentación (huecos y tramos)": ("miner.py", "_segments"),
    "TF-IDF por tramo": ("weights.py", "tfidf_top_k"),
    "Temas (Louvain)": ("topics.py", "communities"),
    "Modelos Pydantic (en todas las etapas)": ("main.py", "__init__"),
    "Presentador (total)": ("presenter.py", "present"),
}


def profile(text: str, after_words: int, updates: int = 40) -> dict:
    """cProfile of `updates` updates once `after_words` words have arrived."""
    chunks = re.findall(r"\S+\s*|\s+", text)
    cut = 0
    for words, piece in enumerate(c for c in chunks if c.strip()):
        cut += 1
        if words >= after_words:
            break
    head = "".join(chunks[:cut])
    miner, presenter = TextMiner("profile"), ViewPresenter()
    presenter.present(miner.feed(TextChunk(session_id="p", seq=0, channel="reasoning", text=head, t=0.0)))
    prof, done, seq = cProfile.Profile(), 0, 1
    t0 = time.perf_counter()
    for piece in chunks[cut:]:
        prof.enable()
        update = miner.feed(TextChunk(session_id="p", seq=seq, channel="reasoning", text=piece, t=0.0))
        if update is not None:
            presenter.present(update)
        prof.disable()
        seq += 1
        done += update is not None
        if done >= updates:
            break
    elapsed = time.perf_counter() - t0
    stats = pstats.Stats(prof).stats  # {(file, line, name): (cc, nc, tt, ct, callers)}
    total = sum(v[2] for v in stats.values())
    shares = {}
    for label, (file, name) in STAGES.items():
        ct = sum(v[3] for (f, _, n), v in stats.items() if n == name and f.replace("\\", "/").endswith(file)
                 and (file != "main.py" or "pydantic" in f))
        shares[label] = ct / total
    return {"after_words": after_words, "updates": done, "ms_per_update": 1000 * elapsed / max(done, 1), "shares": shares}


def main() -> None:
    parser = argparse.ArgumentParser(description="Time the miner and presenter on a long streamed text.")
    parser.add_argument("--words", type=int, default=30000)
    parser.add_argument("--profile", action="store_true", help="also profile the stages after 5,000 and 25,000 words")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    result = run(args.words)
    if args.profile:
        text = long_text(args.words)
        result["profile"] = [profile(text, w) for w in (5000, 25000)]
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "bench.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    md = report(result)
    (RESULTS_DIR / "bench.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
