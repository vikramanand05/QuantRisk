"""QuantRisk workstation. All panels compute locally or read measured run artifacts."""

import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from quantrisk.credit.model import explain, features, predict
from quantrisk.data.prepare import load
from quantrisk.portfolio.book import Assumptions, generate, summary
from quantrisk.reporting.exports import exports
from quantrisk.simulation.engine import native_available, simulate_portfolio_losses
from quantrisk.simulation.risk import risk
from quantrisk.stress.scenarios import Mapping, run

st.set_page_config(page_title="QuantRisk Engine", layout="wide", initial_sidebar_state="expanded")
st.markdown(
    """<style>
.block-container{padding-top:2.3rem;padding-bottom:1rem;max-width:1900px}
[data-testid="stSidebar"]{border-right:1px solid #263849}
[data-testid="stHeader"]{background:transparent}
[data-testid="stMetricValue"]{font-size:1.55rem;letter-spacing:-.04em;font-variant-numeric:tabular-nums}
[data-testid="stMetric"]{border-top:1px solid #294056;padding-top:8px}
[data-testid="stCaptionContainer"]{color:#9bacbf}
h1{font-size:1.85rem!important;letter-spacing:-.035em}
h3{font-size:1rem!important}
.kicker{color:#57ddc2;font:600 11px monospace;letter-spacing:1.7px;margin-bottom:6px}
</style>""",
    unsafe_allow_html=True,
)
A = Path("artifacts")
COLORS = ["#54dec0", "#80acff", "#ffb46e", "#e68393", "#baabff", "#8dccf2"]
NATIVE = native_available()
PAGES = [
    "Portfolio Overview",
    "Credit Scoring",
    "Econometric Research",
    "Monte Carlo Laboratory",
    "Stress Testing",
    "Model Validation",
    "Computational Benchmarks",
    "Research Reports",
]


def read(file):
    path = A / file
    if not path.exists():
        st.warning(f"Missing {file}. Run the research pipeline from the repository root.")
        st.stop()
    return json.loads(path.read_text())


def money(x):
    return f"${x / 1e6:,.2f}M" if abs(x) > 1e6 else f"${x:,.0f}"


def label(text):
    st.markdown(f'<div class="kicker">{text}</div>', unsafe_allow_html=True)


def strip(values):
    for col, (k, v) in zip(st.columns(len(values)), values.items()):
        col.metric(k, v)


def plot(f, title, h=312):
    f.update_layout(
        title={"text": title, "font_size": 15, "x": 0.03},
        height=h,
        margin={"l": 64, "r": 22, "t": 50, "b": 55},
        paper_bgcolor="#101f32",
        plot_bgcolor="#101f32",
        font={"color": "#cdd9eb", "size": 12},
        colorway=COLORS,
        legend={"orientation": "h", "y": -0.23, "x": 0},
        hovermode="closest",
    )
    f.update_xaxes(automargin=True, title_standoff=9, gridcolor="#22344b", zerolinecolor="#385069")
    f.update_yaxes(automargin=True, title_standoff=9, gridcolor="#22344b", zerolinecolor="#385069")
    st.plotly_chart(f, width="stretch", theme=None, config={"displaylogo": False})


def table(d):
    st.dataframe(d, width="stretch")


@st.cache_data(show_spinner=False)
def simulation(n, s, seed, rho, threads, engine):
    p = generate(Assumptions(n=n, **({} if rho is None else {"rho": (rho,) * 3})))
    t = time.perf_counter()
    x, c, m = simulate_portfolio_losses(p, s, seed, engine=engine, threads=threads)
    elapsed = time.perf_counter() - t
    return summary(p), risk(x, c, n, p.el.sum() * 2), x, c, m, elapsed


with st.sidebar:
    label("QR  /  RESEARCH")
    st.markdown("## QuantRisk Engine")
    st.caption("Credit & macroeconomic risk")
    st.divider()
    page = st.radio("Workspace", PAGES, label_visibility="collapsed")
    st.divider()
    st.caption("RESEARCH SCOPE")
    st.write(
        "Taiwan · Next-month PD\n\nUS · Quarterly delinquency\n\nSynthetic · Annual USD losses"
    )
    st.caption("Research use only · v1.0")
idx = PAGES.index(page)
label(
    f"0{idx + 1}   /   "
    + [
        "SYNTHETIC   •   USD   •   1 YEAR",
        "TAIWAN   •   NEXT MONTH",
        "UNITED STATES   •   QUARTERLY",
        "SYNTHETIC   •   1 YEAR",
        "SYNTHETIC   •   FED 2026 INPUTS",
        "TAIWAN   •   FINAL HOLDOUT",
        "COMPUTE   •   LOCAL MEASUREMENTS",
        "RESEARCH   •   EXPORTS",
    ][idx]
)
st.title(page)
if idx == 0:
    b, r, x, c, m, t = simulation(10000, 10000, 17, None, 4, "cpp" if NATIVE else "numpy")
    strip(
        {
            "Total EAD": money(b["exposure"]),
            "Borrowers": f"{b['borrowers']:,}",
            "EAD-weighted PD": f"{b['weighted_pd']:.2%}",
            "Expected loss": money(b["el"]),
            "Unexpected loss": money(r["ul"]),
            "99% VaR": money(r["var99"]),
            "99% ES": money(r["es99"]),
        }
    )
    st.caption(
        "10,000 simulated annual outcomes  /  EL uses analytical probabilities  /  UL is the population standard deviation of losses"
    )
    left, right = st.columns([1.6, 1])
    with left:
        f = px.histogram(
            x=x,
            nbins=72,
            labels={"x": "Loss · USD", "count": "Scenarios"},
            color_discrete_sequence=["#498dae"],
        )
        for k, v, color in [
            ("EL", b["el"], COLORS[0]),
            ("VaR 99", r["var99"], COLORS[2]),
            ("ES 99", r["es99"], COLORS[3]),
        ]:
            f.add_vline(
                x=v,
                line_color=color,
                line_width=2,
                annotation_text=k,
                annotation_position="top left" if k.startswith("VaR") else "top right",
            )
        plot(f, "Annual loss distribution")
    with right:
        g = pd.DataFrame(b["grade"]).T
        plot(
            px.bar(
                g,
                x=g.index,
                y="ead",
                labels={"index": "Risk grade", "ead": "EAD · USD"},
                color_discrete_sequence=COLORS,
            ),
            "Exposure by grade",
        )
    left, right = st.columns([1.6, 1])
    with left:
        s = pd.DataFrame(b["segment"]).T
        s["weight"] = s.ead / b["exposure"]
        s["rate"] = s.el / s.ead
        st.subheader("Segment attribution")
        table(
            s.rename(
                columns={
                    "ead": "EAD",
                    "el": "Expected loss",
                    "weight": "Exposure share",
                    "rate": "Loss rate",
                }
            ).style.format(
                {
                    "EAD": "${:,.0f}",
                    "Expected loss": "${:,.0f}",
                    "Exposure share": "{:.1%}",
                    "Loss rate": "{:.2%}",
                }
            )
        )
    with right:
        d = pd.DataFrame(b["sector"]).T
        plot(
            px.bar(
                x=d.ead / b["exposure"],
                y=d.index,
                orientation="h",
                labels={"x": "Share", "y": ""},
                color_discrete_sequence=[COLORS[1]],
            ).update_xaxes(tickformat=".0%"),
            f"Sector concentration   /   HHI {b['sector_hhi']:.3f}",
            225,
        )
elif idx in [1, 5]:
    report = read("credit.json")
    models = report["models"]
    st.caption(
        "Stratified UCI holdout · 6,000 accounts · Champion selected on separate Brier scores"
    )
    strip(
        {
            "Champion": report["champion"],
            **{n + " AUC": f"{v['auc']:.4f}" for n, v in models.items()},
            "Champion KS": f"{models[report['champion']]['ks']:.3f}",
        }
    )
    table(
        pd.DataFrame(
            {
                k: {
                    a: v[a]
                    for a in [
                        "method",
                        "selection_brier",
                        "brier",
                        "auc",
                        "pr_auc",
                        "ks",
                        "gini",
                        "precision",
                        "recall",
                        "f1",
                        "log_loss",
                    ]
                }
                for k, v in models.items()
            }
        ).T.astype(str)
    )
    for col, k, title in zip(
        st.columns(3),
        ["roc", "pr", "calibration"],
        ["ROC · FPR / TPR", "Precision vs recall", "Calibration · forecast / observed"],
    ):
        with col:
            f = go.Figure()
            for n, v in models.items():
                f.add_scatter(
                    x=v[k][0],
                    y=v[k][1],
                    name=n,
                    mode="lines+markers" if k == "calibration" else "lines",
                )
            if k != "pr":
                f.add_shape(
                    type="line", x0=0, y0=0, x1=1, y1=1, line={"color": "#738195", "dash": "dot"}
                )
            plot(f, title)
    if idx == 1:
        left, right = st.columns(2)
        with left:
            imp = pd.Series(report["shap"]).sort_values()
            plot(
                px.bar(
                    x=imp.values,
                    y=imp.index,
                    orientation="h",
                    labels={"x": "Mean absolute contribution", "y": ""},
                ),
                "Tree SHAP · raw log odds",
                395,
            )
        with right:
            st.subheader("Unpenalized logistic odds ratios")
            st.caption("Per standard deviation with approximate 95% Wald bounds")
            table(pd.DataFrame(report["mle"]["coefficients"]).T.round(3))
        st.subheader("Individual UCI account")
        account = st.number_input("Record ID", 1, 30000, 1)
        row = load("uci").loc[[account]]
        bundle = joblib.load(A / "credit.joblib")
        strip({k: f"{v[0]:.2%}" for k, v in predict(bundle, row).items()})
        xrow = features(row)
        table(
            pd.DataFrame(
                {
                    "value": xrow.iloc[0],
                    "tree_log_odds": explain(bundle["XGBoost"][0], xrow)[0, :-1],
                }
            )
        )
    else:
        for n, v in models.items():
            st.write(
                n,
                "AUC 95% CI",
                v["auc_ci"],
                "Brier 95% CI",
                v["brier_ci"],
                "Train AUC",
                round(v["train_auc"], 4),
                "Mean CV AUC",
                round(np.mean(v["cv_auc"]), 4),
            )
            st.caption(
                f"Score PSI {v['score_psi']:.4f}  ·  Observed {v['observed']:.2%}  ·  Predicted {v['predicted']:.2%}"
            )
        table(
            pd.DataFrame(
                {
                    "Feature PSI": report["feature_psi"],
                    **{n + " ΔPD": v["effects"] for n, v in models.items()},
                }
            )
        )
        st.caption(
            "Sensitivity adds 0.25 training SD with range clipping. Bootstrap intervals condition on fitted models. Random splits cannot measure temporal drift or transportability."
        )
elif idx == 2:
    result = read("forecast.json")
    window = st.radio("Estimation window", ["expanding", "rolling"], horizontal=True)
    metrics = pd.DataFrame(result[window]).T.sort_values("mae_bp")
    model = st.selectbox("One-step model", metrics.index)
    d = load("us").loc[:"2025Q4"]
    d.index = d.index.astype(str)
    f = pd.read_csv(A / (window + ".csv"))
    z = f.loc[f.model == model]
    strip(
        {
            "MAE": f"{metrics.loc[model, 'mae_bp']:.2f} bp",
            "Bias": f"{metrics.loc[model, 'bias_bp']:+.2f} bp",
            "95% coverage": f"{metrics.loc[model, 'coverage']:.1%}",
            "Persistence MAE": f"{metrics.loc['Persistence', 'mae_bp']:.2f} bp",
        }
    )
    g = go.Figure()
    for k in ["high", "low"]:
        g.add_scatter(
            x=z.quarter,
            y=z[k],
            mode="lines",
            line={"width": 0},
            fill="tonexty" if k == "low" else None,
            fillcolor="rgba(95,145,244,.22)",
            showlegend=False,
        )
    for k, color in zip(["actual", "prediction"], COLORS):
        g.add_scatter(x=z.quarter, y=z[k], mode="lines", name=k, line_color=color)
    plot(g, "Delinquency rate · % with 95% prediction intervals")
    plot(
        px.line(
            d.rename(columns={"y": "Delinquency", "u": "Unemployment", "r": "3m Treasury"}),
            labels={"value": "Percent", "index": "Quarter"},
        ),
        "Revised US series",
    )
    table(metrics.round(4))
    diag = result["diagnostics"]
    plot(px.line(y=diag["residuals"]), "Multiple regression residuals · full sample", 240)
    st.json({k: v for k, v in diag.items() if k != "residuals"}, expanded=False)
    st.caption(
        "Forecasts use lagged macro observations. Revised vintages and publication delays limit real-time interpretation. Rolling history spans 40 quarters."
    )
elif idx == 3:
    with st.form("lab"):
        a, b, c = st.columns(3)
        n = a.number_input("Borrowers", 100, 20000, 10000, 100)
        s = b.number_input("Scenarios", 100, 200000, 10000, 100)
        seed = c.number_input("Scenario seed", 0, 99999999, 17)
        rho = a.slider("Asset correlation", 0.0, 1.0, 0.15, 0.01)
        engine = b.selectbox("Engine", ["cpp", "numpy"] if NATIVE else ["numpy"])
        threads = c.slider("Native threads", 1, 8, 4)
        st.form_submit_button("Run simulation", type="primary")
    if n * s > 2_000_000_000:
        st.error("Scenario budget exceeds two billion draws.")
        st.stop()
    b, r, x, c, m, t = simulation(n, s, seed, rho, threads, engine)
    strip(
        {
            "Runtime": f"{t:.3f} s",
            "Scenarios / s": f"{s / t:,.0f}",
            "Mean loss": money(r["mean"]),
            "99% VaR": money(r["var99"]),
            "99% ES": money(r["es99"]),
        }
    )
    st.caption(
        "Timing is from the original cached run. NumPy uses a single simulation stream. Zero correlation selects independent defaults."
    )
    left, right = st.columns(2)
    with left:
        f = px.histogram(x=x, nbins=70, labels={"x": "USD"})
        for k, color in zip(["var99", "es99"], COLORS[2:]):
            f.add_vline(
                x=r[k],
                line_color=color,
                annotation_text=k,
                annotation_position="top left" if k == "var99" else "top right",
            )
        plot(f, "Loss frequency")
        plot(
            px.line(pd.DataFrame(r["convergence"]), x="scenarios", y=["mean", "var99", "es99"]),
            "Prefix convergence · USD",
        )
    with right:
        plot(px.ecdf(x=x, labels={"x": "USD"}), "Empirical CDF")
        plot(
            px.scatter(
                x=m[:4000],
                y=c[:4000] / n,
                opacity=0.3,
                labels={"x": "Systematic shock", "y": "Default fraction"},
            ),
            "Default clustering · first 4,000 or fewer",
        )
    st.json(r, expanded=False)
elif idx == 4:
    saved = read("stress.json")
    with st.form("shock"):
        a, b, c = st.columns(3)
        dates = [r["quarter"] for r in saved["results"]["Baseline"]["path"]]
        q = a.selectbox("Snapshot", dates, index=dates.index(saved["quarter"]))
        beta = b.slider("Unemployment coefficient", 0.0, 0.6, 0.26, 0.01)
        target = c.number_input("EL threshold · USD", value=saved["target"], min_value=1.0)
        if st.form_submit_button("Recalculate scenario paths", type="primary"):
            st.session_state.stress = run(
                generate(),
                engine="cpp" if NATIVE else "numpy",
                threads=4,
                params=Mapping(unemployment=beta),
                target=target,
                quarter=q,
            )
    v = st.session_state.get("stress", saved)
    st.caption(
        f"{v['quarter']}  /  Fed baseline and severe inputs · Moderate is the midpoint · Annual snapshots overlap · Synthetic mapping βu = {v['params']['unemployment']:.2f}"
    )
    rows = v["results"]
    df = pd.DataFrame(
        {
            k: {**a["snapshot"], "VaR99": a["risk"]["var99"], "ES99": a["risk"]["es99"]}
            for k, a in rows.items()
        }
    ).T
    table(df[["u", "r", "pd", "lgd", "ead", "el", "VaR99", "ES99"]].astype(float).round(4))
    paths = pd.concat([pd.DataFrame(a["path"]).assign(scenario=k) for k, a in rows.items()])
    field = st.selectbox(
        "Trajectory",
        ["u", "r", "pd", "lgd", "ead", "el"],
        format_func=lambda k: {
            "u": "Unemployment (%)",
            "r": "Treasury (%)",
            "pd": "Weighted PD",
            "lgd": "Weighted LGD",
            "ead": "EAD",
            "el": "Expected loss",
        }[k],
    )
    left, right = st.columns(2)
    with left:
        plot(
            px.line(paths, x="quarter", y=field, color="scenario", color_discrete_sequence=COLORS),
            "Quarterly paths",
        )
        g = pd.DataFrame(v["grid"]).pivot(index="du", columns="dr", values="el")
        plot(
            px.imshow(
                g,
                labels={"x": "Rate Δ pp", "y": "Unemployment Δ pp"},
                color_continuous_scale="Teal",
            ),
            "Expected loss · USD",
        )
    with right:
        plot(
            px.bar(df[["el", "VaR99", "ES99"]].astype(float), barmode="group"),
            "Annual tail loss · USD",
        )
        a = rows["Severe"]["attribution"]
        plot(
            go.Figure(
                go.Waterfall(
                    x=["Base", "PD", "LGD", "EAD", "Severe"],
                    measure=["absolute", "relative", "relative", "relative", "total"],
                    y=list(a.values()),
                )
            ),
            "Severe loss bridge · USD",
        )
    st.write(
        "Unemployment shock to reach " + money(v["target"]) + " expected loss at unchanged rates",
        f"{v['reverse_du']:.3f} pp"
        if v["reverse_du"] is not None
        else "Outside 0–20 pp search interval",
    )
elif idx == 6:
    b = read("benchmarks.json")
    d = pd.DataFrame(b["rows"])
    st.caption(f"{b['config']['machine']}   /   {b['config']['compiler']}")
    d["workload"] = d.n.astype(str) + " × " + d.scenarios.astype(str)
    d["implementation"] = d.engine + " · " + d.threads.astype(str)
    plot(
        px.bar(d, x="workload", y="seconds", color="implementation", barmode="group"),
        "Median runtime · seconds",
    )
    left, right = st.columns(2)
    with left:
        plot(
            px.line(
                d.loc[d.engine == "cpp"], x="threads", y="speedup", color="workload", markers=True
            ),
            "Speed relative to NumPy",
        )
    with right:
        plot(
            px.bar(d, x="workload", y="rss_mib", color="implementation", barmode="group"),
            "Sampled process RSS · MiB",
        )
    table(d.drop(columns=["times"]).round(4))
    st.caption(
        "Measured on one host. Independent generators produce different samples. Difference SE is the mean gap divided by pooled Monte Carlo standard error."
    )
else:
    st.caption("Download aggregate results only. No borrower records are exported.")
    name = st.selectbox("Study", ["credit", "forecast", "stress", "benchmarks"])
    obj = read(name + ".json")
    for c, (ext, data) in zip(st.columns(5), exports(name, obj).items()):
        c.download_button(ext.upper(), data, file_name=name + "." + ext, width="stretch")
    st.markdown(exports(name, obj)["md"])
    st.json(obj, expanded=False)
