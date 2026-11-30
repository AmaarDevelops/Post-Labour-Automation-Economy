import numpy as np
import matplotlib.pyplot as plt

np.random.seed(42)

# ============================================================
# PARAMETERS
# ============================================================
N_HH, N_LL, T = 1000, 50, 60
P_E, P_S = 1.0, 1.0
alpha, beta, delta = 0.35, 0.30, 0.15
A_bar, U_cash = 400.0, 1000.0
w0 = 1500.0
H_max = 25.0
initial_developed = 25
construction_lag = 12
e0, kappa = 0.85, 2.0

hh_type = np.array([0]*200 + [1]*600 + [2]*200)
np.random.shuffle(hh_type)
gamma_arr = np.where(hh_type == 0, 0.15, np.where(hh_type == 1, 0.20, 0.28))
CE_ratio = np.where(hh_type == 0, 0.7, np.where(hh_type == 1, 1.0, 1.3))
slack_A = np.where(hh_type == 0, 0.3, np.where(hh_type == 1, 0.0, -0.3)) * A_bar / P_E

skills = np.clip(np.random.normal(1.0, 0.35, N_HH), 0.3, 2.2)
auto_exp = np.random.beta(2, 2, N_HH)

land_values = np.random.uniform(0.8, 1.2, N_LL) * 20000.0
construction_costs = np.random.uniform(0.9, 1.1, N_LL) * 600.0
reservation_frac = np.random.uniform(0.005, 0.03, N_LL)

# ============================================================
# HOUSEHOLD PROBLEMS (Now with exact analytical CES solution)
# ============================================================
def hh_cash(w, U, R, gamma_i, rho):
    if abs(rho) < 1e-8: # Cobb-Douglas
        denom = alpha + beta + gamma_i + delta
        mu = denom / (w + U)
        return (alpha/(mu*P_E), beta/(mu*P_S), gamma_i/(mu*R),
                max(0.0, 1.0 - delta/(mu*w)))

    # CES Exact Solution
    expo = 1.0/(1-rho)
    A = alpha**expo * P_E**(1-expo)
    B = beta**expo * P_S**(1-expo)
    C = gamma_i**expo * R**(1-expo)
    D = delta**expo * w**(1-expo)
    mu = ((A + B + C + D) / (w + U))**(1/expo)

    C_E = (alpha/(mu*P_E))**expo
    C_S = (beta/(mu*P_S))**expo
    H = (gamma_i/(mu*R))**expo
    L = max(0.0, 1.0 - (delta/(mu*w))**expo)
    return C_E, C_S, H, L

def hh_dual(w, M, R, gamma_i, C_E, rho):
    if abs(rho) < 1e-8: # Cobb-Douglas
        denom = beta + gamma_i + delta
        mu = denom / (w + M)
        return (C_E, beta/(mu*P_S), gamma_i/(mu*R),
                max(0.0, 1.0 - delta/(mu*w)))

    # CES Exact Solution
    expo = 1.0/(1-rho)
    B = beta**expo * P_S**(1-expo)
    C = gamma_i**expo * R**(1-expo)
    D = delta**expo * w**(1-expo)
    mu = ((B + C + D) / (w + M))**(1/expo)

    C_S = (beta/(mu*P_S))**expo
    H = (gamma_i/(mu*R))**expo
    L = max(0.0, 1.0 - (delta/(mu*w))**expo)
    return C_E, C_S, H, L

def agg_demand(R, w_arr, M_arr, regime, rho, C_E_arr=None):
    total = 0.0
    for i in range(N_HH):
        if regime == 'cash':
            _, _, H, _ = hh_cash(w_arr[i], M_arr[i], R, gamma_arr[i], rho)
        else:
            _, _, H, _ = hh_dual(w_arr[i], M_arr[i], R, gamma_arr[i], C_E_arr[i], rho)
        total += H
    return total

def clear_rent(supply, w_arr, M_arr, regime, rho, C_E_arr=None):
    def ex(R):
        return agg_demand(R, w_arr, M_arr, regime, rho, C_E_arr) - supply
    Rs = np.logspace(2, 3.7, 40)
    vals = np.array([ex(R) for R in Rs])
    for k in range(len(Rs)-1):
        if vals[k] * vals[k+1] < 0:
            from scipy.optimize import brentq
            return brentq(ex, Rs[k], Rs[k+1])
    return Rs[-1] if vals[0] > 0 else Rs[0]

def util(C_E, C_S, H, L, gamma_i, rho):
    ell = max(1.0-L, 1e-3); C_E = max(C_E, 1e-3)
    C_S = max(C_S, 1e-3); H = max(H, 1e-3)
    if abs(rho) < 1e-8:
        return (alpha*np.log(C_E) + beta*np.log(C_S)
                + gamma_i*np.log(H) + delta*np.log(ell))
    comp = alpha*C_E**rho + beta*C_S**rho + gamma_i*H**rho + delta*ell**rho
    return (1.0/rho)*np.log(comp) if comp > 0 else -1e10

def wages_at(t):
    auto = 0.45 * t / (T - 1)
    return w0 * skills * (1 - auto_exp * auto)

def black_transfer(eta):
    e = e0 * (1 - eta)**kappa
    M = np.zeros(N_HH)
    M[hh_type == 0] = e * np.abs(slack_A[hh_type == 0])
    M[hh_type == 2] = -e * np.abs(slack_A[hh_type == 2])
    return M, e

def CE_dual(eta):
    e = e0 * (1 - eta)**kappa
    ce = CE_ratio * A_bar / P_E
    if e == 0:
        ce[hh_type == 2] = A_bar / P_E
    return ce

# ============================================================
# SIMULATION
# ============================================================
def simulate(regime, rho=0.0, eta=1.0):
    use_cash = regime in ('cash', 'cash_lvt')
    use_lvt = regime in ('cash_lvt', 'dual_lvt')
    tau_L = 0.8 if use_lvt else 0.0
    developed = initial_developed
    landholders = set(range(initial_developed, N_LL))
    pipeline = {}
    out = {k: np.zeros(T) for k in
           ['rent', 'supply', 'util', 'labor', 'capture', 'dev']}
    for t in range(T):
        w_arr = wages_at(t)
        supply = developed * H_max
        out['supply'][t] = supply; out['dev'][t] = developed
        if use_cash:
            M_arr = np.full(N_HH, U_cash); C_E_arr = None
        else:
            M_arr, _ = black_transfer(eta); C_E_arr = CE_dual(eta)
        R_star = clear_rent(supply, w_arr, M_arr,
                            'cash' if use_cash else 'dual', rho, C_E_arr)
        out['rent'][t] = R_star
        utils = np.zeros(N_HH); labor = np.zeros(N_HH)
        for i in range(N_HH):
            if use_cash:
                ce, cs, h, L = hh_cash(w_arr[i], M_arr[i], R_star, gamma_arr[i], rho)
            else:
                ce, cs, h, L = hh_dual(w_arr[i], M_arr[i], R_star, gamma_arr[i], C_E_arr[i], rho)
            utils[i] = util(ce, cs, h, L, gamma_arr[i], rho)
            labor[i] = L
        out['util'][t] = utils.mean()
        out['labor'][t] = labor.mean()
        transfer_total = U_cash*N_HH if use_cash else A_bar*N_HH
        if transfer_total > 0:
            out['capture'][t] = (R_star - 480.0) * supply / transfer_total
        if use_lvt:
            for j in list(landholders):
                if tau_L > reservation_frac[j] and R_star > construction_costs[j]:
                    pipeline[t+construction_lag] = pipeline.get(t+construction_lag, 0) + 1
                    landholders.discard(j)
            developed += pipeline.pop(t, 0)
    return out

def baseline_rent():
    return clear_rent(initial_developed*H_max, wages_at(0), np.zeros(N_HH), 'cash', 0.0)

# ============================================================
# RUN AND PLOT
# ============================================================
if __name__ == "__main__":
    regimes = [('cash', 'Cash UBI'), ('cash_lvt', 'Cash + LVT'),
               ('dual', 'Dual-Tier'), ('dual_lvt', 'Dual + LVT')]

    print("Generating Figure 1 (Four-Regime Decomposition)...")
    results = {r: simulate(r, rho=0.0, eta=1.0) for r, _ in regimes}
    R_base = baseline_rent()

    months = np.arange(1, T+1)
    fig, axs = plt.subplots(2, 2, figsize=(13, 9), dpi=150)
    fig.suptitle("Dual-Tier Abundance Model: Four-Regime Decomposition", fontweight='bold')
    colors = ['#d9534f', '#f0ad4e', '#5bc0de', '#2b5c8f']

    for (r, name), c in zip(regimes, colors):
        res = results[r]
        axs[0,0].plot(months, res['rent'], label=name, color=c, lw=2)
        axs[0,1].plot(months, res['capture']*100, label=name, color=c, lw=2)
        axs[1,0].plot(months, res['util'], label=name, color=c, lw=2)
        axs[1,1].plot(months, res['labor']*100, label=name, color=c, lw=2)

    axs[0,0].axhline(R_base, color='gray', ls='--', label=f'Baseline (${R_base:.0f})')
    axs[0,0].set_title('Equilibrium Monthly Rent ($)'); axs[0,0].set_ylabel('Rent')
    axs[0,1].set_title('Capture Rate (% of transfer)'); axs[0,1].set_ylabel('%')
    axs[1,0].set_title('Mean Utility'); axs[1,0].set_ylabel('U'); axs[1,0].set_xlabel('Month')
    axs[1,1].set_title('Mean Labor Supply (%)'); axs[1,1].set_ylabel('%'); axs[1,1].set_xlabel('Month')

    for ax in axs.flat: ax.legend(fontsize=8); ax.grid(alpha=0.3)
    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    plt.savefig('fig1_decomposition.png', dpi=150)
    plt.close()

    print("Generating Figure 2 (Sensitivity Surface)...")
    rhos = np.array([-0.5, 0.0, 0.5])
    etas = np.array([0.0, 0.25, 0.5, 0.75, 1.0])
    capture_grid = np.zeros((len(rhos), len(etas)))
    util_grid = np.zeros_like(capture_grid)

    for i, rho in enumerate(rhos):
        for j, eta in enumerate(etas):
            res = simulate('dual', rho=rho, eta=eta)
            capture_grid[i,j] = res['capture'][-1]*100
            util_grid[i,j] = res['util'][-1]

    fig, axs = plt.subplots(1, 2, figsize=(12, 4.5), dpi=150)
    for ax, grid, title in [(axs[0], capture_grid, 'Capture Rate (%)'),
                            (axs[1], util_grid, 'Welfare (U)')]:
        im = ax.imshow(grid, aspect='auto', cmap='RdYlBu_r', origin='lower')
        ax.set_xticks(range(len(etas))); ax.set_xticklabels([str(e) for e in etas])
        ax.set_yticks(range(len(rhos))); ax.set_yticklabels([str(r) for r in rhos])
        ax.set_xlabel('Enforcement'); ax.set_ylabel('Preference')
        ax.set_title(title); plt.colorbar(im, ax=ax)
        for i in range(grid.shape[0]):
            for j in range(grid.shape[1]):
                ax.text(j, i, f"{grid[i,j]:.2f}", ha='center', va='center', fontsize=8)

    plt.suptitle("Dual-Tier Regime: Sensitivity Surface", fontweight='bold')
    plt.tight_layout()
    plt.savefig('fig2_rho_eta.png', dpi=150)
    plt.close()

    print("Done! Both figures saved successfully.")
