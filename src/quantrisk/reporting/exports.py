import json

import markdown
import pandas as pd


def exports(name: str, obj: dict) -> dict[str, str]:
    if name == "credit":
        title = "Next-month default validation · Taiwan"
        note = "Random holdout, conditional on the fitted models. Champion chosen by separate selection Brier. No temporal evidence."
        d = pd.DataFrame(obj["models"]).T[
            ["method", "selection_brier", "auc", "pr_auc", "brier", "ks", "log_loss"]
        ]
        config = {
            "split": obj["split_sizes"],
            "seed": 83,
            "grid": obj["grid"],
            "champion": obj["champion"],
        }
    elif name == "forecast":
        title = "US quarterly delinquency backtest"
        note = "One quarter ahead using revised histories. MAE and RMSE in percentage points, bias and mae_bp in basis points."
        d = pd.concat([pd.DataFrame(obj[k]).T.assign(window=k) for k in ("expanding", "rolling")])
        config = {"start": "2008Q1", "end": "2025Q4", "rolling": 40, "horizon": 1}
    elif name == "stress":
        title = "Synthetic annual portfolio stress · USD"
        note = "Illustrative transmission from official macro paths. Annual snapshots cannot be summed. The moderate scenario is interpolated."
        d = pd.DataFrame(
            {
                n: {**r["snapshot"], "VaR99": r["risk"]["var99"], "ES99": r["risk"]["es99"]}
                for n, r in obj["results"].items()
            }
        ).T
        config = {k: v for k, v in obj.items() if k not in ("results", "grid")}
    elif name == "benchmarks":
        title = "Measured simulation performance"
        note = "Median wall time. Sampled RSS includes the Python process. Independent stochastic streams."
        d = pd.DataFrame(obj["rows"]).drop(columns="times")
        config = obj["config"]
    else:
        raise ValueError("Unknown report")
    table = d.reset_index().to_csv(index=False, float_format="%.10g", lineterminator="\n")
    md = f"# {title}\n\n{note}\n\n" + "~~~csv\n" + table + "~~~\n"
    page = (
        '<!doctype html><html><meta charset="utf-8"><title>'
        + title
        + "</title><style>body{font:16px system-ui;margin:4%;color:#14304a}td,th{padding:8px;border-bottom:1px solid #bdd}th{text-align:left}</style>"
        + markdown.markdown(md.split("~~~")[0])
        + d.to_html(border=0)
        + "</html>"
    )
    return {
        "csv": table,
        "json": json.dumps(obj, indent=2),
        "md": md,
        "html": page,
        "config.json": json.dumps(config, indent=2),
    }
