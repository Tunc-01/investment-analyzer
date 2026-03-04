from __future__ import annotations

import csv
from dataclasses import dataclass
from typing import List, Optional, Dict, Tuple


@dataclass
class SimulationInput:
    initial_capital: float
    monthly_contribution: float
    annual_return_rate: float  # e.g. 0.10 for 10%
    years: int
    contribution_growth_rate: float = 0.00  # optional, e.g. 0.05 means monthly contribution grows 5% per year
    inflation_rate: float = 0.00  # optional
    tax_rate_on_gains: float = 0.00  # optional, simplified model


@dataclass
class YearRow:
    year: int
    start_balance: float
    contributions: float
    gains: float
    taxes: float
    end_balance: float
    inflation_adjusted_end: float


def money(x: float) -> str:
    return f"{x:,.2f}"


def input_float(prompt: str, default: Optional[float] = None) -> float:
    while True:
        raw = input(prompt).strip().replace(",", ".")
        if not raw and default is not None:
            return float(default)
        try:
            return float(raw)
        except ValueError:
            print("Please enter a valid number.")


def input_int(prompt: str, default: Optional[int] = None) -> int:
    while True:
        raw = input(prompt).strip()
        if not raw and default is not None:
            return int(default)
        try:
            return int(raw)
        except ValueError:
            print("Please enter a valid integer.")


def input_pct(prompt: str, default: Optional[float] = None) -> float:
    """
    Reads percent like '10' for 10% and converts to decimal 0.10
    """
    val = input_float(prompt, default=default)
    return val / 100.0


def simulate_years(cfg: SimulationInput) -> List[YearRow]:
    """
    Simulates portfolio growth with monthly compounding.
    Simplified tax: tax_rate_on_gains applied to yearly gains (not realistic, but good for a project).
    Inflation: inflation_adjusted_end computed by discounting end balance by (1+inflation)^year.
    """
    monthly_rate = (1 + cfg.annual_return_rate) ** (1 / 12) - 1
    balance = cfg.initial_capital
    rows: List[YearRow] = []

    for y in range(1, cfg.years + 1):
        start_balance = balance
        yearly_contrib = 0.0
        yearly_gains = 0.0

        # Contribution grows each year if configured
        monthly_contrib = cfg.monthly_contribution * ((1 + cfg.contribution_growth_rate) ** (y - 1))

        for _ in range(12):
            # add contribution at start of month
            balance += monthly_contrib
            yearly_contrib += monthly_contrib

            # grow for the month
            before = balance
            balance *= (1 + monthly_rate)
            yearly_gains += (balance - before)

        taxes = max(0.0, yearly_gains) * cfg.tax_rate_on_gains
        balance -= taxes

        infl_adj = balance / ((1 + cfg.inflation_rate) ** y) if cfg.inflation_rate > 0 else balance

        rows.append(
            YearRow(
                year=y,
                start_balance=start_balance,
                contributions=yearly_contrib,
                gains=yearly_gains,
                taxes=taxes,
                end_balance=balance,
                inflation_adjusted_end=infl_adj,
            )
        )

    return rows


def print_table(rows: List[YearRow]) -> None:
    print("\nResults (Yearly)")
    print("-" * 95)
    print(f"{'Year':>4}  {'Start':>14}  {'Contrib':>14}  {'Gains':>14}  {'Taxes':>12}  {'End':>14}")
    print("-" * 95)
    for r in rows:
        print(
            f"{r.year:>4}  {money(r.start_balance):>14}  {money(r.contributions):>14}  "
            f"{money(r.gains):>14}  {money(r.taxes):>12}  {money(r.end_balance):>14}"
        )
    print("-" * 95)

    final = rows[-1].end_balance if rows else 0.0
    print(f"Final Balance: {money(final)}")


def export_csv(rows: List[YearRow], filename: str) -> None:
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["year", "start_balance", "contributions", "gains", "taxes", "end_balance", "inflation_adj_end"])
        for r in rows:
            writer.writerow([r.year, r.start_balance, r.contributions, r.gains, r.taxes, r.end_balance, r.inflation_adjusted_end])


def years_to_target(
    initial_capital: float,
    monthly_contribution: float,
    annual_return_rate: float,
    target: float,
) -> Tuple[int, float]:
    """
    Returns (months_needed, ending_balance)
    """
    monthly_rate = (1 + annual_return_rate) ** (1 / 12) - 1
    balance = initial_capital
    months = 0

    while balance < target and months < 12 * 200:  # cap at 200 years
        balance += monthly_contribution
        balance *= (1 + monthly_rate)
        months += 1

    return months, balance


def compare_scenarios(base: SimulationInput, scenario_rates: List[float]) -> None:
    print("\nScenario Comparison (Final Balance)")
    print("-" * 60)
    print(f"{'Annual Return':>14}  {'Final Balance':>20}  {'Infl-Adj Final':>20}")
    print("-" * 60)

    for r in scenario_rates:
        cfg = SimulationInput(
            initial_capital=base.initial_capital,
            monthly_contribution=base.monthly_contribution,
            annual_return_rate=r,
            years=base.years,
            contribution_growth_rate=base.contribution_growth_rate,
            inflation_rate=base.inflation_rate,
            tax_rate_on_gains=base.tax_rate_on_gains,
        )
        rows = simulate_years(cfg)
        final = rows[-1].end_balance
        final_infl = rows[-1].inflation_adjusted_end
        print(f"{(r*100):>13.2f}%  {money(final):>20}  {money(final_infl):>20}")

    print("-" * 60)


def main():
    print("Investment Analyzer (Compound Growth Simulator)")

    initial = input_float("Initial capital (e.g., 100000): ")
    monthly = input_float("Monthly contribution (e.g., 5000): ")
    years = input_int("Years to simulate (e.g., 10): ")
    annual_return = input_pct("Expected annual return % (e.g., 10): ")

    contrib_growth = input_pct("Contribution growth per year % (optional, Enter for 0): ", default=0)
    inflation = input_pct("Inflation rate per year % (optional, Enter for 0): ", default=0)
    tax_rate = input_pct("Tax on gains % (optional, Enter for 0): ", default=0)

    cfg = SimulationInput(
        initial_capital=initial,
        monthly_contribution=monthly,
        annual_return_rate=annual_return,
        years=years,
        contribution_growth_rate=contrib_growth,
        inflation_rate=inflation,
        tax_rate_on_gains=tax_rate,
    )

    rows = simulate_years(cfg)
    print_table(rows)

    # CSV export
    export = input("\nExport results to CSV? (y/n): ").strip().lower()
    if export == "y":
        filename = input("CSV filename (default results.csv): ").strip() or "results.csv"
        export_csv(rows, filename)
        print(f"✅ Exported to {filename}")

    # Target calculator
    target_q = input("\nCalculate months needed to reach a target amount? (y/n): ").strip().lower()
    if target_q == "y":
        target = input_float("Target amount: ")
        months_needed, end_bal = years_to_target(initial, monthly, annual_return, target)
        years_needed = months_needed // 12
        rem_months = months_needed % 12
        print(f"Target reached in ~{years_needed} years {rem_months} months. Ending balance: {money(end_bal)}")

    # Scenario comparison
    comp = input("\nCompare multiple return scenarios? (y/n): ").strip().lower()
    if comp == "y":
        print("Enter scenarios like: 6, 8, 10, 12 (percent)")
        raw = input("Rates (%): ").strip()
        rates = []
        for part in raw.split(","):
            p = part.strip()
            if not p:
                continue
            try:
                rates.append(float(p) / 100.0)
            except ValueError:
                pass
        if rates:
            compare_scenarios(cfg, rates)
        else:
            print("No valid rates entered.")

    print("\nDone.")


if __name__ == "__main__":
    main()
