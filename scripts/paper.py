"""Typeset the fixed v2 research paper from the checked experiment outputs."""

import io
import json
from pathlib import Path

from matplotlib.font_manager import FontProperties
from matplotlib.mathtext import math_to_image
from pypdf import PdfReader
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfgen.canvas import Canvas

D = Path("reports/v2")


def read(k):
    return json.loads((D / (k + ".json")).read_text())


T = read("tail")
M = read("methods")
V = read("comparison")
names = ["Gaussian", "Revolving", "Student5", "Sector"]
labels = ["Gaussian", "Revolving 4%", "Student t (5)", "Four sectors"]
navy = "#122D45"
teal = "#006F73"
grey = "#495F70"
light = "#EAF3F3"
amber = "#B04F21"
target = D / "RESEARCH_PAPER.pdf"
c = Canvas(str(target), pagesize=(595, 842), invariant=1)
c.setTitle("Credit portfolio tails, migration and real-time inference")
c.setAuthor("QuantRisk Engine | Research series")
page = 0
y = 0.0


def text(x, h, s, size=10, font="Helvetica", color=navy, right=False):
    c.setFillColor(HexColor(color))
    c.setFont(font, size)
    (c.drawRightString if right else c.drawString)(x, h, s)


def box(x, h, w, d, col):
    c.setFillColor(HexColor(col))
    c.rect(x, h, w, d, stroke=0, fill=1)


def finish():
    print(page, round(y))
    if y < 45:
        raise ValueError("Page overflow")
    c.showPage()


def start(label, title):
    global y, page
    if page:
        finish()
    page += 1
    c.bookmarkPage(str(page))
    c.addOutlineEntry(title, str(page))
    box(48, 795, 18, 7, teal)
    text(74, 795, "QUANTRISK   /   RESEARCH SERIES     02", 8.5, "Helvetica-Bold", teal)
    text(547, 795, label.upper(), 8.5, "Helvetica-Bold", grey, True)
    box(48, 779, 499, 0.8, navy)
    box(48, 45, 499, 0.6, grey)
    text(
        48,
        28,
        "CREDIT RISK RESEARCH     /     DECEMBER 2026     /     VERSION 2.0",
        8,
        "Helvetica",
        grey,
    )
    text(547, 28, f"{page:02d}    /    08", 8, "Helvetica-Bold", teal, True)
    y = 739
    text(48, y, title, 25, "Times-Bold")
    y -= 31


def head(s):
    global y
    y -= 7
    text(48, y, s, 12, "Helvetica-Bold", teal)
    y -= 20


def p(s, small=False):
    global y
    size, font, leading = (9.5, "Helvetica", 13.4) if small else (11.6, "Times-Roman", 15.8)
    for line in simpleSplit(s, font, size, 499):
        text(48, y, line, size, font, grey if small else navy)
        y -= leading
    y -= 8


def eq(s):
    global y
    f = io.BytesIO()
    math_to_image("$" + s + "$", f, prop=FontProperties(size=12), dpi=250, format="png", color=navy)
    f.seek(0)
    im = ImageReader(f)
    w, h = im.getSize()
    scale = min(72 / 250, 470 / w)
    height = h * scale
    box(48, y - height - 3, 499, height + 14, light)
    c.drawImage(
        im, (595 - w * scale) / 2, y - height + 4, width=w * scale, height=height, mask="auto"
    )
    y -= height + 24


def table(cols, rows, first=128):
    global y
    for i, row in enumerate([cols, *rows]):
        box(48, y - 6, 499, 20, navy if not i else (light if i % 2 else "#F6F8FA"))
        for j, s in enumerate(row):
            x = 55 if j == 0 else 40 + first + (499 - first) * j / (len(cols) - 1)
            font = "Helvetica" if i and j else "Helvetica-Bold"
            size = 9 if i else 8.5
            if c.stringWidth(s, font, size) > ((499 - first) / (len(cols) - 1) if j else first) - 7:
                raise ValueError(s)
            text(x, y, s, size, font, "#FFFFFF" if not i else navy, j != 0)
        y -= 20
    y -= 10


def main():
    global y
    start("Portfolio credit risk", "Credit portfolio tails, migration")
    text(48, y, "and real-time inference", 25, "Times-Bold")
    y -= 30
    p("A controlled study of dependence, rare events and the cost of revised inputs", True)
    head("Abstract")
    p(
        "The same expected loss can coexist with very different capital estimates. On a fixed synthetic book of 10,000 accounts, changing Gaussian dependence to a five-degree Student t copula raised simulated 99.9% Expected Shortfall from USD 7.60 million to USD 17.39 million. Allocating 40% of systematic variance to separate sectors reduced it to USD 6.15 million. These are model sensitivities under imposed assumptions."
    )
    p(
        "Two independent integrals agree on a finite-book default-count probability of 0.17178%. A shifted Gaussian proposal reduced estimator error. In a separate study of 59 US quarters, historical inputs raised ARIMA nowcast error by 0.60 basis points. The measurements distinguish dependence risk, sampling risk and the effect of data revisions."
    )
    head("Figure 1    /    How dependence changes the upper tail")
    p(
        "Annual losses in USD millions. The dark segment ends at 99.9% VaR. The colored extension reaches Expected Shortfall. Each specification uses 100,000 scenarios.",
        True,
    )
    for label, name in zip(labels, names):
        t = T["models"][name]["0.999"]
        v, e = t["var"] / 1e6, t["es"] / 1e6
        text(48, y, label, 10, "Helvetica-Bold")
        box(150, y - 2, 19 * v, 11, navy)
        box(150 + 19 * v, y - 2, 19 * (e - v), 11, amber if name == "Student5" else teal)
        text(157 + 19 * e, y, f"{e:.2f}", 10, "Helvetica-Bold")
        y -= 26
    head("Scope and identification")
    p(
        "Three studies remain separate. The annual book uses hypothetical US-dollar exposures, the Taiwan cohort supplies next-month binary outcomes, and US macroeconomic releases describe aggregate delinquency. The migration matrices are an additional scenario exercise. None of these sources identifies a joint borrower and macro model."
    )
    p(
        "Independent calculations in this paper challenge the implementation. They do not constitute external model approval, supervisory capital advice or an accounting determination.",
        True,
    )

    start("01    /    Portfolio losses", "Granularity and analytical capital")
    head("H1    /    A granular one-factor limit approximates the simulated tail")
    p(
        "Set severity c equal to exposure at default times loss given default. Conditional on a standard normal market factor Z, borrowers default independently when the sum of systematic and residual normal shocks falls below the inverse-normal PD threshold. Conditional loss per unit exposure concentrates as the largest weight vanishes and residual covariance is zero."
    )
    eq(
        r"q_i(z)=\Phi\!\left(\frac{\Phi^{-1}(p_i)-\sqrt{\rho_i}z}{\sqrt{1-\rho_i}}\right),\quad m(z)=\sum_i c_i q_i(z),\quad EL=\sum_i c_i p_i"
    )
    p(
        "Conditional loss decreases in Z. Evaluating it at the lower market quantile therefore gives upper loss VaR. Integrating that same tail yields ES. The annual unexpected loss amount K excludes EL [1, 2]."
    )
    eq(
        r"v_a=m(-\Phi^{-1}(a)),\quad K_a=v_a-EL,\quad ES_a=\frac{\int_{-\infty}^{-\Phi^{-1}(a)}m(z)\phi(z)\,dz}{1-a}"
    )
    head("Table 1    /    Analytical and simulated losses in USD millions")
    rows = []
    for i in [0, 1]:
        for a in ["0.99", "0.999"]:
            t = T["models"][names[i]][a]
            r = t["asrf"]
            rows.append(
                [
                    labels[i],
                    f"{float(a):.1%}",
                    *[
                        f"{v / 1e6:.3f}"
                        for v in [r["var"], t["var"], r["es"], t["es"], r["capital"]]
                    ],
                ]
            )
    table(["Specification", "Level", "ASRF VaR", "MC VaR", "ASRF ES", "MC ES", "ASRF K"], rows, 110)
    p(
        "The Gaussian book uses 10%, 15% and 22% systematic variance by segment. The separate Basel II qualifying revolving retail illustration fixes correlation at 4% and evaluates capital at 99.9%. The book has USD 86.31 million EAD and USD 1.072 million EL. The illustrative K is USD 2.102 million. Eligibility, input floors, downturn calibration and reporting adjustments are outside scope."
    )
    head("Interpretation")
    p(
        "Both 99.9% analytical VaRs lie inside the corresponding Monte Carlo rank intervals. The baseline difference of USD 135,458 mixes finite granularity with simulation error. A single seed cannot identify a granularity adjustment. ASRF requires a dominant common driver, many small names and deterministic severities. The formula does not benchmark the sector or Student t models."
    )
    p(
        "Source evidence in tail.json. Conditional ES uses adaptive quadrature. The baseline mean also agrees with the earlier Gauss-Hermite result to machine precision.",
        True,
    )

    start("02    /    Model risk", "Tail dependence and sector structure")
    head("H2    /    A shared stochastic scale increases joint distress")
    p(
        "Start from the Gaussian latent variable X with unit variance. Divide all names on a path by the same independent chi-square scale. Thresholding the resulting Student variate at its own quantile preserves each marginal PD [3]. A small shared denominator makes extreme moves more likely across the book."
    )
    eq(r"D_i=\mathbf{1}\{X_i<t_{\nu}^{-1}(p_i)\sqrt{S/\nu}\},\quad S\sim\chi^2_{\nu},\qquad \nu=5")
    p(
        "For two independent Gaussian numerators with identical thresholds, the joint probability is the expectation of the squared conditional PD over S. The two-name test checks that integral directly. Independent scales by borrower would miss this source of dependence."
    )
    head("H3    /    Sector diversification reduces common exposure")
    p(
        "Use an independent market factor, four independent sector factors and independent residuals. The market fraction g equals 0.6 in the sector case and 1 in the control. Within-sector covariance is unchanged. Across sectors it falls to g times the original covariance."
    )
    eq(r"X_i=\sqrt{\rho_i g}Z+\sqrt{\rho_i(1-g)}Z_{s(i)}+\sqrt{1-\rho_i}\epsilon_i")
    head("Table 2    /    Simulation results and nominal 95% intervals")
    rows = []
    for label, n in zip(labels, names):
        m = T["models"][n]
        a = m["0.999"]

        def bounds(k, a=a):
            return " to ".join(f"{v / 1e6:.2f}" for v in a[k])

        rows.append(
            [
                label,
                f"{m['mean'] / 1e6:.3f}",
                f"{m['0.99']['es'] / 1e6:.2f}",
                bounds("var_ci"),
                bounds("es_ci"),
            ]
        )
    table(["Model", "Mean", "99% ES", "99.9% VaR CI", "99.9% ES CI"], rows, 116)
    p(
        "USD millions. All four means fall within two simulation standard errors of the same EL. Each pair of models reuses normal streams to reduce noise. The reference Gaussian paths reproduce the original losses under shared seeds. Confidence intervals are marginal, with no paired test of differences.",
        True,
    )
    head("Limits on inference")
    p(
        "These results establish sensitivity at chosen parameters. No defaults panel identifies degrees of freedom or sector loadings here. Independent sectors can understate correlated stress. Common LGD shocks, economic feedback and exposure drawdowns could further alter the tail."
    )

    start("03    /    Numerical methods", "A finite-book rare-event experiment")
    head("H4    /    Two integration routes recover the same event probability")
    p(
        "Take 1,000 equal-loss names, each with PD 1% and Gaussian asset correlation 15%. We seek at least 100 defaults. Given Z, the count is binomial. Alternatively, the event occurs if the 100th smallest of 1,000 independent uniforms falls below the conditional PD. Its beta law gives a second integral after reversing the conditioning."
    )
    eq(
        r"P=\int P(\mathrm{Bin}(n,q(z))\geq k)\phi(z)\,dz=E_U\left[\Phi\left(\frac{\Phi^{-1}(p)-\sqrt{1-\rho}\Phi^{-1}(U)}{\sqrt{\rho}}\right)\right]"
    )
    p(
        "With U distributed Beta(100,901), the integrals yield 0.001717797744558377 and 0.001717797744558383. Their agreement checks the event boundary and normal sign. Numerical error estimates are diagnostics, not rigorous bounds.",
        True,
    )
    head("H5    /    Conditioning, tilting and low discrepancy reduce error")
    p(
        "Plain Monte Carlo compares a uniform to the conditional event probability. Antithetic draws pair (Z,U) with (-Z,1-U). Conditioning removes the uniform entirely. Importance sampling draws Z from a normal with mean -3 and unit variance, then weights by the target-to-proposal density ratio [4]."
    )
    eq(r"w(z)=\exp(-\mu z+\mu^2/2),\qquad \hat P=N^{-1}\sum_j w(Z_j)P(K\geq k\mid Z_j)")
    p(
        "Randomized Sobol points use independent scrambles, one dimension after conditioning or two for the indicator, with a half-cell offset on a 32-bit grid [5]. Replicate variation measures error across scrambles. The offset discretizes the integral."
    )
    rows = []
    for label, key in [
        ("Plain", "plain"),
        ("Antithetic", "antithetic"),
        ("Conditional", "conditional"),
        ("Tilted", "tilted"),
        ("Sobol", "sobol"),
        ("All three", "sobol_tilted_conditional"),
    ]:
        r = M["methods"]["8192"][key]
        rows.append(
            [
                label,
                f"{M['methods']['1024'][key]['rmse']:.2e}",
                f"{r['rmse']:.2e}",
                f"{r['ms']:.2f}",
                f"{r['efficiency']:.3g}",
            ]
        )
    table(["Estimator", "RMSE 1,024", "RMSE 8,192", "ms at 8,192", "Efficiency"], rows, 118)
    p(
        "Efficiency divides plain variance times runtime by the same product for each method across 64 runs. The combined method benefits from a smooth one-dimensional integrand and a well-placed shift. The large ratio cannot be extrapolated to a heterogeneous or high-dimensional book. Antithetics alone lost efficiency at 8,192.",
        True,
    )

    start("04    /    Lifetime losses", "Rating migration and first default")
    head("H6    /    Migration changes the cumulative default curve")
    p(
        "Use grades A, B, C and absorbing default D. An account starts in B. Under annual, stationary row-stochastic matrix P, the distribution evolves by right multiplication. The first-default mass is the increase in cumulative default probability. This avoids charging the same default again."
    )
    eq(r"\pi_t=e_B^\mathsf{T}P^t,\qquad f_t=\pi_{t,D}-\pi_{t-1,D}=\sum_{j\ne D}\pi_{t-1,j}P_{jD}")
    m = M["migration"]
    rows = []
    for j in range(1, 6):
        state = m["states"][j][-1]
        rows.append(
            [
                str(j),
                *[
                    f"{x:.3%}"
                    for x in [state, state - m["states"][j - 1][-1], m["draws"][j][-1], 1 - 0.98**j]
                ],
            ]
        )
    table(["Year", "P(default by t)", "First default", "Simulated CDF", "Flat 2% hazard"], rows, 65)
    p(
        "Base performing rows in A, B, C, D order are (91, 8, 0.9, 0.1), (4, 84, 10, 2) and (1, 9, 78, 12) in percent. Stress rows are (85, 12, 2.5, 0.5), (2, 75, 17, 6) and (0, 5, 70, 25). The largest absolute difference across all states and years versus one million simulated accounts was 0.078 percentage points.",
        True,
    )
    head("H7    /    Lifetime allowances exceed the one-year measure here")
    p(
        "Weight base and stress scenarios 75% and 25%. Loss at default uses 45% LGD and annual exposures of USD 100, 85, 70, 50 and 30 thousand. Discount at a 5% effective rate. The IFRS 9-inspired 12-month measure considers lifetime losses from defaults in the first year. The lifetime measure includes defaults over all five years [6]."
    )
    eq(r"ECL_H=\sum_s w_s\sum_{t=1}^H f_{s,t}\,EAD_t\,LGD_t(1+r)^{-t}")
    p(
        "Stage 1 gives USD 1,285.71 and stage 2 gives USD 5,616.50. For a separate impaired balance of USD 100,000, subtract the present value of USD 20,000, 15,000 and 10,000 expected net receipts at successive year ends. The shortfall is USD 58,708.56."
    )
    p(
        "The exercise assumes losses measured at default, external stage assignment and deterministic runoff. It omits cures, prepayment, contractual detail, estimation of significant increases in credit risk and accounting controls. The matrices are hypothetical.",
        True,
    )

    start("05    /    Release timing", "Real-time versus revised observations")
    head("H8    /    Revised inputs make historical accuracy look better")
    p(
        "For each quarter end from 2011 Q2 through 2025 Q4, retrieve that date's ALFRED vintages for US credit card delinquency, unemployment and three-month Treasury bills [7]. Require the exact series and vintage header, no future observations and complete aligned history from 1991 Q1 through the preceding quarter. Monthly rates use three-month arithmetic means."
    )
    p(
        "Re-estimate each model on both that information set and a fixed revised history of the same length. The common outcome is the archived revised delinquency rate in percentage points. These are quarter-end nowcasts of an unreleased target. Neither calculation uses target-quarter regressors."
    )
    eq(
        r"\Delta_m=\frac{100}{59}\sum_q\left(\left|y_q-\hat y_{mq}^{\,vintage}\right|-\left|y_q-\hat y_{mq}^{\,revised}\right|\right)"
    )
    head("Table 3    /    Absolute errors in basis points over identical quarters")
    s = V["metrics"]
    rows = []
    for model in sorted(s["alfred"], key=lambda k: s["alfred"][k]["mae_bp"]):
        a, b = (s[k][model]["mae_bp"] for k in ["alfred", "revised"])
        rows.append([model, f"{a:.3f}", f"{b:.3f}", f"{a - b:+.3f}"])
    table(["Model", "Historical inputs", "Revised inputs", "Difference"], rows, 125)
    p(
        "The last available delinquency value differed in 49 of 59 quarters. ARIMA error increased by 0.602 bp and persistence error by 0.271 bp. The comparison is not uniform across models. ARIMAX recorded the smallest observed historic-input MAE, only 0.152 bp below ARIMA. This is insufficient evidence of a stable ranking."
    )
    head("Selection and timing limits")
    p(
        "Thirteen earlier quarterly delinquency requests from 2008 Q1 to 2011 Q1 returned HTTP 404. Their exclusion removes crisis years. The original 72-quarter revised benchmark is retained separately. Evaluation against revised outcomes leaves target revision risk. Serial dependence and nine-model selection preclude a simple independent-sample significance claim.",
        True,
    )

    start("06    /    Statistical validation", "What the intervals measure")
    head("H9    /    Row resampling tests model-based coefficient uncertainty")
    p(
        "On the original 15,000 training borrowers from Taiwan [8], fit unpenalized next-month logistic regression by Newton iteration. Standardize once in the training units. For each of 500 replicates, resample paired design rows and outcomes, refit all coefficients and take percentile bounds. Compare with the inverse observed-information interval."
    )
    eq(
        r"\hat\beta=\arg\min_b\sum_i\{\log(1+e^{x_i^\mathsf{T}b})-y_i x_i^\mathsf{T}b\},\quad I=X^\mathsf{T}\mathrm{diag}(\hat p_i(1-\hat p_i))X"
    )
    rows = []
    for key in ["log_limit", "late_count", "last_status", "serious"]:
        b = T["coefficients"][key]
        rows.append(
            [
                key,
                f"{b['beta']:.3f}",
                *[" to ".join(f"{x:.3f}" for x in b[k]) for k in ["wald", "boot"]],
            ]
        )
    table(["Standardized term", "Estimate", "Wald 95%", "Pairs 95%"], rows, 135)
    p(
        "All point estimates match the earlier MLE. The serious-arrears coefficient has a slightly wider resampling interval. Neither method captures geographic transfer, cohort shifts, model selection or uncertainty in the annual synthetic inputs. The test partition was excluded from every refit.",
        True,
    )
    head("H10    /    Do nominal 95% intervals attain their target?")
    p(
        "Invert central binomial counts for VaR. If the interval for the number below the true quantile is [l,h], use order statistics l and h+1. Recompute empirical ES for 500 IID loss resamples. The positive-part definition below handles mass at the quantile. A normal approximation uses the sample standard deviation of the positive excess divided by the tail probability and square root of sample size."
    )
    eq(r"\widehat{ES}_a=\hat v_a+\frac{1}{N(1-a)}\sum_i(L_i-\hat v_a)_+")
    p(
        "For a unit-rate exponential loss the 99% quantile is log(100) and ES is one unit higher. Across 200 independent samples of size 5,000 with 200 resamples per sample, rank coverage was 95.0%, ES bootstrap coverage 92.0% and normal ES coverage 93.5%. At 95% true coverage the experiment's standard error is about 1.5 percentage points."
    )
    p(
        "This diagnostic suggests caution. A thin simulation tail cannot establish exact coverage. These intervals do not apply directly to weighted samples, scrambled nets or dependent forecast errors.",
        True,
    )

    start("07    /    Reproduction", "Evidence, limitations and references")
    head("Reproduction protocol")
    p(
        "Use Python 3.12 and the pinned requirements. Execute the study modules from the repository root as specified in reports/v2/REPRODUCE.md. Version 1.0.0 is anchored by a digest inventory covering 39 files. New runs write to reports/current/v2. Compare statistics before timings. No external service is needed for the core mathematical tests."
    )
    p(
        "Annual book seed 42, simulation seed 17, interval seed 412 and training bootstrap seed 742. The finite-book benchmark uses 64 independently seeded replications per budget. In the migration check, seed 41 drives multinomial transition counts. The ALFRED inventory records 177 dated URLs and checksums. Repeated nowcasts matched byte for byte on the study host."
    )
    head("Validation conclusion")
    p(
        "The pathwise Gaussian control and independent integration checks support numerical correctness for the tested parameter range. The strongest sensitivity was the choice of latent dependence. The principal empirical limitation is identification. Loss history does not establish the assumed copula, sector weights or migration law. The real-time experiment documents material differences in the inputs even when model equations are fixed."
    )
    p(
        "Model use should remain exploratory. Further evidence would require longitudinal defaults and recoveries, dated migration observations, release-calendar controls and independent out-of-time validation. A lower simulation variance cannot resolve these data limitations."
    )
    head("References and data sources")
    refs = [
        (
            "BCBS (2004). International Convergence of Capital Measurement and Capital Standards, para. 329.",
            "https://www.bis.org/publ/bcbs107.pdf",
        ),
        (
            "Gordy (2003). A risk-factor model foundation for ratings-based bank capital rules. JFI 12.",
            "https://www.sciencedirect.com/science/article/pii/S1042957303000408",
        ),
        (
            "Demarta and McNeil (2005). The t Copula and Related Copulas. International Statistical Review 73.",
            "https://doi.org/10.1111/j.1751-5823.2005.tb00254.x",
        ),
        (
            "Glasserman and Li (2005). Importance Sampling for Portfolio Credit Risk. Management Science 51.",
            "https://business.columbia.edu/sites/default/files-efs/pubfiles/1368/Glasserman_importance_sampling.pdf",
        ),
        (
            "SciPy. Scrambled Sobol sequences and power-of-two sample sizes. scipy.stats.qmc.Sobol.",
            "https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.qmc.Sobol.html",
        ),
        (
            "IASB (2014). IFRS 9 Financial Instruments, Project Summary. Impairment section.",
            "https://www.ifrs.org/content/dam/ifrs/project/fi-impairment/ifrs-standard/published-documents/project-summary-july-2014.pdf",
        ),
        (
            "Federal Reserve Bank of St. Louis. ALFRED and FRED. DRCCLACBS, UNRATE and TB3MS.",
            "https://alfred.stlouisfed.org/series?seid=DRCCLACBS",
        ),
        (
            "Yeh (2009). Default of Credit Card Clients. UCI Machine Learning Repository.",
            "https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients",
        ),
    ]
    for k, (s, link) in enumerate(refs, 1):
        text(48, y, f"[{k}]", 9, "Helvetica-Bold", teal)
        for line in simpleSplit(s, "Helvetica", 9.5, 476):
            text(69, y, line, 9.5, "Helvetica", teal)
            c.linkURL(link, (68, y - 2, 547, y + 10), relative=0)
            y -= 13
        y -= 7
    p(
        "Each reference links to its source. The companion validation, benchmark and test reports contain run details, numerical tolerances and remaining limitations.",
        True,
    )
    finish()
    c.save()
    pdf = PdfReader(str(target))
    assert len(pdf.pages) == 8 and all(len(p.extract_text()) > 800 for p in pdf.pages)


if __name__ == "__main__":
    main()
