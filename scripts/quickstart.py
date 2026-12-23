"""Offline, synthetic, five million borrower-scenario comparisons."""

from quantrisk.portfolio.book import Assumptions, generate
from quantrisk.simulation.engine import simulate_portfolio_losses
from quantrisk.simulation.risk import tail


def main():
    p = generate(Assumptions(n=1000, seed=42))
    losses, _, _ = simulate_portfolio_losses(p, 5000, seed=17)
    var, es = tail(losses, 0.99)
    print("Synthetic portfolio | 1,000 accounts | 5,000 paths | USD")
    print(f"EAD {p.ead.sum():,.2f}   EL {p.el.sum():,.2f}   MC mean {losses.mean():,.2f}")
    print(f"99% VaR {var:,.2f}   99% ES {es:,.2f}")


if __name__ == "__main__":
    main()
