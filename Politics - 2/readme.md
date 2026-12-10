# Passing the Unpassable Tax: Coalition Mechanism Design and Cooperative Automation in Post-Labor Transitions

[![DOI](https://zenodo.org)](https://doi.org)

**Author:** Amaar Ali (Independent Researcher, Hyderabad, Pakistan)  
**Date:** December 2026  
**Continues:** [Preventing Rent Capture in Post-Labor Economies (`10.5281/zenodo.24855242`)](https://doi.org)  
**License:** CC BY 4.0

## Overview

Paper 1 showed that a municipal Land Value Tax (LVT) paired with a Dual-Tier Currency prevents landlord rent capture under automated abundance, but assumed a planner able to enact an 80% LVT by decree. This paper models how a city actually gets there over 15 years without losing the vote, crashing bank collateral, or seizing private utilities by force:

1. **Median-Voter LVT Coalition:** A Capped Homestead Exemption, Equity-Deferral Rule, upzoning, and earmarked Tier 1 dividends split renters and middle-class homeowners from mega-landlords.
2. **Budget Constraint & Ground-Rent Base:** LVT is levied on annual ground rental value rather than falling resale prices, with revenue split explicitly across dividends, bonds, and utility acquisition ($\phi_D + \phi_B + \phi_C = 1$).
3. **36-Month Valley of Transition:** A 15-year phase-in and LVT-Backed Transition Bonds protect bank collateral, while merchant-locked automation levies bridge early worker displacement.
4. **Cooperative Buyout:** Zero-marginal-cost competition pushes private utilities into a pricing Prisoner's Dilemma, letting a Strategic Infrastructure Fund acquire distressed hardware at liquidation value.

## Files

| File | Purpose |
| :--- | :--- |
| `passing_the_unpassable_tax_lvt_transition.pdf` | Compiled preprint |
| `passing_the_unpassable_tax_lvt_transition.tex` | LaTeX manuscript source |
| `lvt_transition_abm.py` | 15-year stylized transition simulation (10,000 voters) |
| `paper2_transition_simulation.png` | Rendered figure comparing protected rules vs. lobbying repeal |

## Reproduce Figure 1

Run from inside `paper2/` so `paper2_transition_simulation.png` writes next to the `.tex` file:

```bash
python -m pip install numpy matplotlib
cd paper2
python lvt_transition_abm.py
```

The script compares two stylized runs: a locked Capped Homestead Exemption (durable coalition, stable banking solvency, >90% municipalized utility capacity by Year 15) versus landlord lobbying that repeals the exemption in Year 8 (collateral shock and banking collapse).

## Compile LaTeX

```bash
cd paper2
pdflatex passing_the_unpassable_tax_lvt_transition.tex
pdflatex passing_the_unpassable_tax_lvt_transition.tex
```

## Citation

```bibtex
@misc{ali2026unpassable,
  author       = {Ali, Amaar},
  title        = {Passing the Unpassable Tax: Coalition Mechanism Design and Cooperative Automation in Post-Labor Transitions},
  year         = {2026},
  month        = dec,
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.25039430},
  url          = {https://doi.org}
}
```
