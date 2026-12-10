import numpy as np
import matplotlib.pyplot as plt

np.random.seed(42)

# ============================================================
# PARAMETERS
# ============================================================
N_VOTERS = 10000
YEARS = 15
TARGET_LVT = 0.80

# Budget Constraint Phases
# Years 0-9: 40% Bonds, 30% SIF, 30% Dividend
# Years 10-14: 0% Bonds, 30% SIF, 70% Dividend
PHI_B = np.where(np.arange(YEARS) < 10, 0.40, 0.0)
PHI_C = 0.30
PHI_D = 1.0 - PHI_B - PHI_C

# Voter types: 1 = Renter, 2 = Homeowner, 3 = Landlord
voter_types = np.random.choice([1, 2, 3], size=N_VOTERS, p=[0.50, 0.35, 0.15])

# Land Values and Ground Rents
land_values = np.random.lognormal(mean=10, sigma=0.8, size=N_VOTERS)
ground_rents = land_values * 0.05 # 5% annual yield

# Landlords hold portfolios of ~10 properties on average
landlord_multiplier = 10.0
land_values[voter_types == 3] *= landlord_multiplier
ground_rents[voter_types == 3] *= landlord_multiplier

# Median Home Value (For Capped Exemption)
median_home_value = np.median(land_values[voter_types == 2])

# Banking Model Variables
initial_mortgage_debt = land_values.copy() * 0.80
collateral_value = land_values.copy()

# ============================================================
# SIMULATION ENGINE
# ============================================================
def run_transition(allow_lobbying=False):
    banking_solvency = np.zeros(YEARS)
    sif_fund = np.zeros(YEARS)
    coops_owned = np.zeros(YEARS)
    universal_dividend = np.zeros(YEARS)
    exemption_active = np.ones(YEARS)

    total_private_utilities = 100
    utility_value = 10000

    landlord_lobby_power = 0
    landlord_wealth_pool = np.sum(land_values[voter_types == 3] * 0.01)

    for year in range(YEARS):
        current_lvt = TARGET_LVT * ((year + 1) / YEARS)

        # --- THE LOBBYING MECHANISM ---
        if allow_lobbying:
            landlord_lobby_power += landlord_wealth_pool * (year / YEARS)
            if landlord_lobby_power > 50000 and year >= 7:
                exemption_active[year] = 0
        else:
            exemption_active[year] = 1

        # --- TAX CALCULATION (On Ground Rent, not Selling Price) ---
                # --- TAX CALCULATION (On Ground Rent, not Selling Price) ---
        tax_base = 0
        for i in range(N_VOTERS):
            if voter_types[i] == 3: # Landlord
                tax_base += ground_rents[i]
            elif voter_types[i] == 2: # Homeowner
                if exemption_active[year] == 0:
                    # Exemption stripped by lobbying
                    tax_base += ground_rents[i]
                else:
                    # Combined Household Deferral (Primary + Secondary Plot)
                    # Tax is only applied to total land value above 3x the median
                    threshold = median_home_value * 3.0

                    if land_values[i] > threshold:
                        excess_land_value = land_values[i] - threshold
                        # Convert excess land value to ground rent equivalent (5%)
                        tax_base += (excess_land_value * 0.05)
                    else:
                        # Fully deferred (Below threshold)
                        tax_base += 0

        lvt_revenue = tax_base * current_lvt

        # --- BUDGET CONSTRAINT ---
        dividend_pool = lvt_revenue * PHI_D[year]
        bond_payment = lvt_revenue * PHI_B[year]
        sif_allocation = lvt_revenue * PHI_C

        universal_dividend[year] = dividend_pool / N_VOTERS

        # --- SIF & COOPERATIVE BUYOUT ---
        if year > 0:
            sif_fund[year] = sif_fund[year-1] + sif_allocation
        else:
            sif_fund[year] = sif_allocation

        automation_shock = (year / YEARS) * 50
        buyout_cost = utility_value * (1 - automation_shock/100)

        max_affordable = int(sif_fund[year] // buyout_cost)
        available_utilities = total_private_utilities - (coops_owned[year-1] if year > 0 else 0)
        utilities_bought = min(max_affordable, available_utilities)

        if year > 0:
            coops_owned[year] = coops_owned[year-1] + utilities_bought
        else:
            coops_owned[year] = utilities_bought

        sif_fund[year] -= utilities_bought * buyout_cost

        # --- BANKING COLLATERAL CRASH MODEL ---
        collateral_value = land_values * (1 - current_lvt)
        total_collateral = np.sum(collateral_value)
        total_debt = np.sum(initial_mortgage_debt)

        if allow_lobbying and exemption_active[year] == 0:
            # Political instability causes bondholders to panic.
            # Transition bonds lose their backstop, triggering a solvency crisis.
            bond_backstop = 0
            banking_solvency[year] = (total_collateral / total_debt) * 40
        else:
            # Stable bonds provide a backstop
            bond_backstop = bond_payment / total_debt * 100
            banking_solvency[year] = 80 + (20 * (total_collateral / total_debt)) + bond_backstop

    return banking_solvency, universal_dividend, coops_owned, exemption_active

# Run both scenarios
solv_no_lobby, div_no_lobby, coops_no_lobby, _ = run_transition(allow_lobbying=False)
solv_lobby, div_lobby, coops_lobby, exemp_lobby = run_transition(allow_lobbying=True)

# ============================================================
# EXPECTED VOTING (Year 0)
# ============================================================
expected_dividend = np.mean(div_no_lobby)

net_benefit = np.zeros(N_VOTERS)
for i in range(N_VOTERS):
    if voter_types[i] == 1: # Renter
        rent_savings = ground_rents[i] * 0.5
        net_benefit[i] = expected_dividend + rent_savings
    elif voter_types[i] == 2: # Homeowner
        net_benefit[i] = expected_dividend
    elif voter_types[i] == 3: # Landlord
        net_benefit[i] = expected_dividend - (ground_rents[i] * TARGET_LVT * 0.5)

yes_votes = np.sum(net_benefit > 0)
winning_pct = (yes_votes / N_VOTERS) * 100

# ============================================================
# PLOTTING
# ============================================================
fig, axs = plt.subplots(1, 3, figsize=(18, 5), dpi=150)
fig.suptitle(f"15-Year Transition Simulation (Winning Coalition: {winning_pct:.1f}%)", fontweight='bold')

years = np.arange(1, YEARS + 1)

# Plot 1: The Median Voter Coalition
labels = ['Renters\n(50%)', 'Homeowners\n(35%)', 'Landlords\n(15%)']
benefits = [
    np.mean(net_benefit[voter_types == 1]),
    np.mean(net_benefit[voter_types == 2]),
    np.mean(net_benefit[voter_types == 3])
]
colors = ['#2b5c8f', '#f0ad4e', '#d9534f']
axs[0].bar(labels, benefits, color=colors)
axs[0].axhline(0, color='black', linewidth=1)
axs[0].set_title('Voting Coalition: Expected Net Benefit')
axs[0].set_ylabel('Net Benefit ($/month)')

# Plot 2: Banking Solvency
axs[1].plot(years, solv_no_lobby, color='#5cb85c', lw=3, label='EAT Package (Stable)')
axs[1].plot(years, solv_lobby, color='#d9534f', lw=2, linestyle='--', label='Landlord Lobbying (Crisis)')
axs[1].axhline(100, color='black', linestyle=':', label='Full Solvency')
axs[1].set_title('Banking Solvency Index')
axs[1].set_xlabel('Years into Transition')
axs[1].set_ylabel('Solvency (%)')
axs[1].legend()
axs[1].grid(alpha=0.3)

# Plot 3: Cooperative Buyouts & Dividends
axs[2].bar(years, coops_no_lobby, color='#5bc0de', label='Cooperatives Owned')
ax2 = axs[2].twinx()
ax2.plot(years, div_no_lobby * 10, color='#8e44ad', lw=2, label='Dividend (x10)')
ax2.plot(years, div_lobby * 10, color='#d9534f', lw=2, linestyle='--', label='Dividend (Lobbying)')
axs[2].set_title('Henry George Loop')
axs[2].set_xlabel('Years into Transition')
axs[2].set_ylabel('Utilities Bought')
ax2.set_ylabel('Dividend Scale')
axs[2].grid(alpha=0.3)

# Combine legends for plot 3
lines, labels = axs[2].get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
axs[2].legend(lines + lines2, labels + labels2, loc='upper left')

plt.tight_layout()
plt.savefig('paper2_transition_simulation.png')
plt.show()
