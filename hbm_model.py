"""First-order model of a hypothetical HBM5-class stack. Standard library only.

[S] = public report (see README), [A] = author's assumption, not vendor data.
Usage: python hbm_model.py
"""
import random
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Stack:
    name: str
    pin_gbps: float
    gap_um: float            # die-to-die bond line [A]
    k_gap: float             # effective conductivity of bond line, W/mK [A]
    layers: int = 16         # [S] HBM4 maximum
    die_gbit: int = 32       # [S] HBM4 maximum
    io: int = 2048           # [S]
    channels: int = 32       # [S] two pseudo-channels each
    banks_per_die: int = 256 # [S] HBM4
    height_um: float = 775   # [S] HBM4 module height
    base_um: float = 60      # [A]
    area_mm2: float = 12.8 * 11  # [S] reported HBM4 footprint
    e_core: float = 1.6      # pJ/bit, DRAM array + die datapath [A]
    e_tsv: float = 0.2       # pJ/bit [A], counted with the DRAM dies
    e_base: float = 0.9      # pJ/bit, base logic + PHY [A]
    k_si: float = 120        # W/mK, hot thinned silicon [A]
    beol_um: float = 5       # [A]
    k_beol: float = 1.5      # W/mK [A]
    r_top: float = 0.10      # K/W, top of stack to coolant [A]
    t_coolant: float = 40    # C [A]
    t_ccd_l: float = 2.0     # ns, same-bank-group column cycle [A]
    ranks: int = 4           # 4 dies share a rank -> 512 DQ per die [A]


def capacity_gb(s): return s.layers * s.die_gbit / 8
def bandwidth_tb(s): return s.io * s.pin_gbps / 8 / 1000
def die_um(s): return (s.height_um - s.base_um - s.layers * s.gap_um) / s.layers


def groups_needed(s, burst):
    """Bank groups that must be interleaved to keep a pseudo-channel busy."""
    return s.t_ccd_l / (burst / s.pin_gbps)


def groups_available(s, banks_per_group=4):
    pc_per_die = s.channels * 2 * s.ranks / s.layers
    return s.banks_per_die / pc_per_die / banks_per_group


def power_w(s):
    tbit = bandwidth_tb(s) * 8            # Tbit/s x pJ/bit = W
    return tbit * (s.e_core + s.e_tsv), tbit * s.e_base


def layer_r(s):
    a = s.area_mm2 * 1e-6
    return (die_um(s) / s.k_si + s.beol_um / s.k_beol + s.gap_um / s.k_gap) * 1e-6 / a


def t_max(s):
    """Lowest DRAM die temperature, 1-D, uniform power, all heat leaves the top."""
    core, base = power_w(s)
    r, n = layer_r(s), s.layers
    t = s.t_coolant + s.r_top * (core + base)
    # interface below die i (1 = top) is crossed by all heat generated under it
    for i in range(1, n):
        t += r * (base + core * (n - i) / n)
    return t


def max_pin_speed(s, limit=95.0):
    """Temperature rise is linear in bandwidth in this model."""
    return s.pin_gbps * (limit - s.t_coolant) / (t_max(s) - s.t_coolant)


def monte_carlo(s, runs=20000, seed=1):
    rng, out = random.Random(seed), []
    u = lambda x, f: x * rng.uniform(1 - f, 1 + f)
    for _ in range(runs):
        out.append(max_pin_speed(replace(
            s, e_core=u(s.e_core, .3), e_tsv=u(s.e_tsv, .3), e_base=u(s.e_base, .4),
            k_gap=u(s.k_gap, .4), k_beol=u(s.k_beol, .3), r_top=u(s.r_top, .3))))
    out.sort()
    return [out[int(runs * q)] for q in (.1, .5, .9)]


REF = Stack("HBM4 reference (microbump)", 8, 10, 2.0)
MB = Stack("HBM5-class, microbump", 28, 10, 2.0)
HB = Stack("HBM5-class, hybrid bond", 28, 2, 3.0)


def check():
    assert capacity_gb(REF) == 64                       # published HBM4 maximum
    assert abs(bandwidth_tb(REF) - 2.048) < 1e-9        # published "2 TB/s"
    for s in (REF, MB, HB):
        total = s.base_um + s.layers * (die_um(s) + s.gap_um)
        assert abs(total - s.height_um) < 1e-9
        v = replace(s, pin_gbps=max_pin_speed(s))
        assert abs(t_max(v) - 95) < 1e-6
        # closed form of the ladder sum
        c, b = power_w(s); n = s.layers
        closed = s.t_coolant + s.r_top*(c+b) + layer_r(s)*((n-1)*b + c*(n-1)/2)
        assert abs(closed - t_max(s)) < 1e-6


if __name__ == "__main__":
    check()
    for s in (REF, MB, HB):
        c, b = power_w(s); lo, mid, hi = monte_carlo(s)
        print(f"\n== {s.name} @ {s.pin_gbps} Gb/s per pin")
        print(f"capacity           {capacity_gb(s):.0f} GB")
        print(f"bandwidth          {bandwidth_tb(s):.2f} TB/s")
        print(f"DRAM die thickness {die_um(s):.1f} um")
        print(f"bank groups needed BL8 {groups_needed(s,8):.1f} / BL16 {groups_needed(s,16):.1f}, available {groups_available(s):.0f}")
        print(f"power              {c+b:.0f} W (DRAM {c:.0f}, base {b:.0f})")
        print(f"hottest DRAM die   {t_max(s):.0f} C")
        print(f"pin speed at 95 C  {max_pin_speed(s):.1f} Gb/s; P10/P50/P90 {lo:.1f}/{mid:.1f}/{hi:.1f}")
    print("\n== hybrid bond, share of base-die heat removed by a separate path")
    for f in (0, .5, .8):
        # approximation: only this share bypasses the stack; its own cooler is not modelled
        s = replace(HB, e_base=HB.e_base * (1 - f))
        print(f"{f:.0%}: hottest DRAM die {t_max(s):.0f} C, pin speed at 95 C {max_pin_speed(s):.1f} Gb/s")
    print("\n== assembly yield, 16 layers")
    for y in (.98, .99, .995, .999): print(f"per-layer {y:.1%} -> stack {y**16:.1%}")
    print("\nall checks passed")
