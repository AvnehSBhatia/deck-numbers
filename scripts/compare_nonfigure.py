"""Compare arms on ScienceAgentBench's non-figure tasks, the ones scored without the GPT-4o judge.

Two sets:
  - all38: every non-figure task (output is not an image), 38 of 102.
  - checked: the non-figure tasks whose reference program passes in the scoring env (runs/vm_gold_check.sh). A failure
    there is the environment, so these are the tasks where the VM's score can be trusted.
VM arms come from DIR/<name>/eval.jsonl (and provider_cost.json); box arms from the 8 Dec per-task file, which was
scored on the VESSL box (x86, its own env), so compare them to VM arms only as a cross-check.

    python3 runs/compare_nonfigure.py --dir results/2026-12-13-studio-providers --gold gold_check \
        --vm prov_q4 astra_direct luna_direct ... --box results/2026-12-08-sab-scaling/sab_success_by_task.json \
        --ref prov_q4 --out results/2026-12-13-studio-providers/nonfigure.json
"""
import argparse, json, math
from pathlib import Path

FIG = (".png", ".jpg", ".jpeg", ".pdf", ".svg")


def sign_p(b, c):
    """Two-sided exact sign test on discordant pairs (b wins for one arm, c for the other)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def load_vm(d, name):
    ev = {}
    for l in open(Path(d) / name / "eval.jsonl"):
        r = json.loads(l); ev[int(r["instance_id"])] = int(r["success"])
    cost = None
    p = Path(d) / name / "provider_cost.json"
    if p.exists():
        cost = json.load(open(p))[0]
    return ev, cost


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--tasks", default="sab_tasks.json")
    ap.add_argument("--gold", default="gold_check")
    ap.add_argument("--vm", nargs="+", required=True)
    ap.add_argument("--box", default="")
    ap.add_argument("--ref", default="")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    tasks = json.load(open(a.tasks))
    nonfig = sorted(int(t["instance_id"]) for t in tasks if not str(t["output_fname"]).lower().endswith(FIG))
    gold, _ = load_vm(a.dir, a.gold)
    checked = [i for i in nonfig if gold.get(i)]
    arms = {}
    for n in a.vm:
        ev, cost = load_vm(a.dir, n)
        arms[n] = dict(kind="vm", ev=ev, cost=cost)
    if a.box:
        for n, v in json.load(open(a.box)).items():
            arms["box:" + n] = dict(kind="box", ev={int(k): int(x["success"]) for k, x in v.items()}, cost=None)
    rows = []
    for n, A in arms.items():
        c = A["cost"] or {}
        row = dict(arm=n, all38=sum(A["ev"].get(i, 0) for i in nonfig), checked=sum(A["ev"].get(i, 0) for i in checked),
                   per_task=c.get("per_task"), cpu_per_task=round(c["cpu_dollars"] / c["tasks"], 5) if c.get("tasks") else None,
                   mean_prompt_tokens=c.get("mean_prompt_tokens"), mean_completion_tokens=c.get("mean_completion_tokens"),
                   mean_seconds=c.get("mean_seconds"))
        if c.get("per_task") is not None and row["checked"]:
            n_tasks = c["tasks"]
            row["dollars_per_checked_solve"] = round((c["provider_dollars"] + c["cpu_dollars"]) / n_tasks * len(checked) / row["checked"], 4)
        if a.ref and a.ref in arms and n != a.ref:
            R = arms[a.ref]["ev"]
            b = sum(1 for i in checked if R.get(i, 0) and not A["ev"].get(i, 0))
            cc = sum(1 for i in checked if A["ev"].get(i, 0) and not R.get(i, 0))
            row["vs_ref_checked"] = dict(ref_only=b, arm_only=cc, sign_p=round(sign_p(b, cc), 4))
        rows.append(row)
    out = dict(nonfigure_tasks=len(nonfig), checked_tasks=len(checked), checked_ids=checked,
               note="checked = non-figure tasks whose reference program passes in the VM; box arms were scored on the "
                    "VESSL box (8 Dec), VM arms in the Studio VM (13 Dec)", arms=rows)
    for r in rows:
        print(f"{r['arm']:36s} all38 {r['all38']:3d}  checked {r['checked']:3d}/{len(checked)}  "
              f"$/task {r['per_task']}  vs_ref {r.get('vs_ref_checked', '')}")
    if a.out:
        json.dump(out, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
