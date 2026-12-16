"""Compare arms whose figure tasks have been judged (runs/vm_judge.sh) on all 102 ScienceAgentBench tasks.

Sets:
  - all102: every task; figure tasks scored by the GPT-4o judge (3 samples, as the benchmark does).
  - figure: the 64 tasks whose output is an image.
  - figure_gold_runs: figure tasks whose reference program runs and saves its figure in the VM (gold figures were not
    judged, so this only rules out tasks the environment cannot run).
  - checked: the 30 non-figure tasks whose reference program passes (as in compare_nonfigure.py).
Paired exact sign test against --ref on each set. Cost per solved task uses provider plus sandbox CPU dollars.

    python3 runs/compare_judged.py --dir results/2026-12-13-studio-providers --arms prov_q4_flex_w8 astra_direct \
        --ref astra_direct --out results/2026-12-13-studio-providers/judged.json
"""
import argparse, json
from pathlib import Path
from compare_nonfigure import FIG, sign_p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--tasks", default="sab_tasks.json")
    ap.add_argument("--gold", default="gold_check")
    ap.add_argument("--arms", nargs="+", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    tasks = json.load(open(a.tasks))
    ids = sorted(int(t["instance_id"]) for t in tasks)
    fig = {int(t["instance_id"]) for t in tasks if str(t["output_fname"]).lower().endswith(FIG)}
    gold = {int(r["instance_id"]): r for r in map(json.loads, open(Path(a.dir) / a.gold / "eval.jsonl"))}
    sets = dict(all102=ids, figure=sorted(fig),
                figure_gold_runs=sorted(i for i in fig if gold.get(i, {}).get("valid_program")),
                checked=sorted(i for i in ids if i not in fig and gold.get(i, {}).get("success")))
    arms = {}
    for n in a.arms:
        ev = {int(r["instance_id"]): r for r in map(json.loads, open(Path(a.dir) / n / "eval.jsonl"))}
        waiting = sorted(i for i, r in ev.items() if r.get("needs_judge"))
        if waiting:
            raise SystemExit(f"{n}: {len(waiting)} figure tasks still wait for the judge ({waiting[:10]}...)")
        cost = json.load(open(Path(a.dir) / n / "provider_cost.json"))[0]
        arms[n] = dict(ok={i: int(r["success"]) for i, r in ev.items()}, cost=cost,
                       judge_dollars=round(sum(r.get("judge_cost", 0) for r in ev.values()), 3))
    R = arms[a.ref]["ok"]
    rows = []
    for n, A in arms.items():
        c = A["cost"]
        total = c["provider_dollars"] + c["cpu_dollars"]
        row = dict(arm=n, judge_dollars=A["judge_dollars"], provider_per_task=c["per_task"],
                   total_per_task=round(total / c["tasks"], 5))
        for s, S in sets.items():
            k = sum(A["ok"].get(i, 0) for i in S)
            row[s] = k
            if n != a.ref:
                b = sum(1 for i in S if R.get(i, 0) and not A["ok"].get(i, 0))
                cc = sum(1 for i in S if A["ok"].get(i, 0) and not R.get(i, 0))
                row[s + "_vs_ref"] = dict(ref_only=b, arm_only=cc, sign_p=round(sign_p(b, cc), 4))
        row["provider_per_solve_all102"] = round(c["provider_dollars"] / c["tasks"] * len(ids) / row["all102"], 5)
        row["total_per_solve_all102"] = round(total / c["tasks"] * len(ids) / row["all102"], 5)
        rows.append(row)
    for r in rows:
        print(f"{r['arm']:20s} all102 {r['all102']:3d}  figure {r['figure']:2d}/{len(sets['figure'])}  "
              f"figure_gold_runs {r['figure_gold_runs']:2d}/{len(sets['figure_gold_runs'])}  checked {r['checked']:2d}/{len(sets['checked'])}  "
              f"$/task {r['total_per_task']}  $/solve {r['total_per_solve_all102']}  vs ref {r.get('all102_vs_ref', '')}")
    if a.out:
        json.dump(dict(sets={k: len(v) for k, v in sets.items()}, ref=a.ref, judge="openai/gpt-4o-2024-05-13 via OpenRouter, "
                       "3 samples a figure, benchmark prompt; judged 13 Dec in the Studio VM", arms=rows), open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
