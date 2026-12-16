"""Price a run from its token counts, so arms served on different hosts (or on the Studio) are costed the same way.

Reads RUN/log.jsonl and applies list prices per million tokens:
cost = (prompt - cached) x input + cached x cache_read + completion x output. Also reports the price with no cache
(every prompt token at the input price), and the amount the provider billed when the log has one.

    python3 scripts/token_cost.py --runs DIR/oh_q9 DIR/prov_q9_pi_w8 --prices prices.json --out token_cost.json

prices.json: {"date": "...", "source": "...", "hosts": {"primeintellect/flex": {"input": 0.0425, "output": 0.0625,
"cache_read": 0.0382}, ...}}
"""
import argparse, json
from pathlib import Path


def tokens(r):
    return r.get("prompt_tokens") or 0, r.get("cached_tokens") or 0, r.get("completion_tokens") or 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--prices", required=True)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    prices = json.load(open(a.prices))
    out = dict(prices=prices, runs=[])
    for run in a.runs:
        rows = [json.loads(l) for l in open(Path(run) / "log.jsonl") if l.strip()]
        P = C = O = 0
        billed = 0.0
        for r in rows:
            p, c, o = tokens(r)
            P, C, O = P + p, C + c, O + o
            billed += r.get("cost") or 0.0
        n = len(rows)
        res = dict(run=Path(run).name, tasks=n, prompt_tokens_per_task=round(P / n), cached_share=round(C / P, 3) if P else 0,
                   completion_tokens_per_task=round(O / n), billed_per_task=round(billed / n, 5), at_list_price={})
        for host, pr in prices["hosts"].items():
            with_cache = ((P - C) * pr["input"] + C * pr.get("cache_read", pr["input"]) + O * pr["output"]) / 1e6
            no_cache = (P * pr["input"] + O * pr["output"]) / 1e6
            res["at_list_price"][host] = dict(per_task=round(with_cache / n, 5), per_task_no_cache=round(no_cache / n, 5))
        out["runs"].append(res)
        print(f"{res['run']:22s} tasks {n:3d}  prompt/task {res['prompt_tokens_per_task']:>8,}  cached {res['cached_share']:.0%}  "
              f"completion/task {res['completion_tokens_per_task']:>6,}  billed/task ${res['billed_per_task']:.4f}  " +
              "  ".join(f"{h} ${v['per_task']:.4f}" for h, v in res["at_list_price"].items()))
    if a.out:
        json.dump(out, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
