# HBM Concept Design: a first-order prediction of an HBM5-class stack

차세대(HBM5급) HBM의 기초설계를 공개 자료와 단순 물리 모델로 예측해 본 개념설계입니다.

**This is an educational estimate, not a manufacturable design and not vendor data.** It contains no confidential information. It was written with AI (Claude, Anthropic) and has not been reviewed by a memory or packaging engineer.

## 예측 결과 (한국어 요약)

- **제안 구성:** 16단, 32Gb 다이, 64GB, 2,048 I/O, 핀당 28Gb/s, 약 7.2TB/s
- **접합:** 마이크로범프로는 28Gb/s에서 D램이 약 150°C로 계산되어 성립하지 않음. 하이브리드 본딩이 필요
- **발열:** 하이브리드 본딩만으로도 약 103°C로 95°C 목표를 넘음. 베이스 다이 열의 절반을 다른 경로로 빼면 약 89°C
- **결론:** 이 모델에서 차세대 HBM의 첫 번째 한계는 대역폭 배선이 아니라 **열**
- 소비전력·열전도 값은 가정이므로 온도는 정밀한 예측이 아니라 방향을 보는 용도

## Proposed configuration

| Item | HBM4 reference | HBM5-class proposal | Basis |
|---|---|---|---|
| Data I/O | 2,048 | 2,048 | reported |
| Pin speed | 8 Gb/s | 28 Gb/s | reported target |
| Bandwidth | 2.05 TB/s | 7.17 TB/s | calculated |
| Channels | 32 x 2 pseudo | 32 x 2 pseudo | HBM4 value kept |
| Stack | 16 x 32 Gb = 64 GB | 16 x 32 Gb = 64 GB | HBM4 maximum kept |
| Burst length | 8 | 16 | proposed, see below |
| Bonding | microbump | hybrid bond | proposed |
| DRAM die thickness | 34.7 um | 42.7 um | calculated for 775 um height |
| Power at full bandwidth | 44 W | 155 W | calculated from assumed pJ/bit |

```
        coolant / cold plate
  +---------------------------+
  | DRAM die 1  (top)         |
  |   ... 16 dies, TSVs ...   |   4 dies per rank (assumed)
  | DRAM die 16               |
  +---------------------------+
  | base die: PHY, test,      |==> separate heat path (proposed)
  | repair, TSV interface     |
  +---------------------------+
        interposer -> GPU
```

## Reasoning

1. **Column timing.** With an assumed 2 ns same-bank-group cycle, BL8 at 28 Gb/s needs 7 interleaved bank groups per pseudo-channel, but the assumed layout has 4. BL16 needs 3.5 and fits. The cost is a 64-byte access instead of 32 bytes.
2. **Height.** Thinner bond lines leave more height for silicon. The model gives hybrid-bonded dies 23% more thickness than microbumped ones, close to the 24% SK hynix has claimed.
3. **Heat.** Base-die heat must cross all 16 DRAM layers to reach the cooler.

| Case | Hottest DRAM die at 28 Gb/s | Pin speed at 95 C | P10 to P90 |
|---|---|---|---|
| Microbump | 150 C | 14.0 Gb/s | 10.6 to 17.7 |
| Hybrid bond | 103 C | 24.3 Gb/s | 19.1 to 30.6 |
| Hybrid bond, 50% of base heat bypassed | 89 C | 31.5 Gb/s | not run |

4. **Assembly yield.** Sixteen layers at 99% each give 85% per stack; 99.9% each gives 98%. Independent layer failures are assumed.

The P10 to P90 range comes from varying the assumed energy and thermal inputs. It reflects those chosen ranges only, not total uncertainty.

## Limits

- Energy per bit, bond-line conductivity, layer thicknesses, cooling, rank layout and column timing are **assumptions**, marked `[A]` in the code.
- Energy per bit is held constant with pin speed. A report says the HBM5 PHY may draw over 4x the power of HBM4E, so real base-die heat could be higher.
- The thermal model is 1-D, steady-state and uniform. Hot spots would make temperatures worse.
- The heat bypass case removes a share of base heat from the model without designing its cooler.
- Not covered: circuits, layout, signal and power integrity, TSV current, refresh, ECC, stress and warpage, cost.
- JEDEC documents were not read directly. HBM4 values come from press coverage.

## Run

```
python hbm_model.py
```

Python 3.9+ and no packages. Saved output: `results.txt`. The built-in checks test arithmetic and published HBM4 capacity and bandwidth; they do not validate the thermal or power assumptions.

## Sources

- HBM4 interface, speed, channels, density: [Tom's Hardware](https://www.tomshardware.com/pc-components/ram/jedec-finalizes-hbm4-memory-standard-with-major-bandwidth-and-efficiency-upgrades), [Business Wire](https://www.businesswire.com/news/home/20250416843598/en)
- 775 um height and microbumps in HBM4: [Semiconductor Engineering](https://semiengineering.com/hbm4-sticks-with-microbumps-postponing-hybrid-bonding/)
- HBM4 footprint, hybrid bonding comparison: [ServeTheHome, SK hynix at Hot Chips 2026](https://www.servethehome.com/sk-hynix-hbm-packaging-at-hot-chips-2026/)
- HBM5 2,048 pins, 28 Gb/s, PHY power: [SemiAnalysis](https://x.com/SemiAnalysis_/status/2120025695283785966)
- HBM5 targets: [TechPowerUp](https://www.techpowerup.com/352233/samsung-new-memory-roadmap-hbm5-aims-for-2x-performance-zhbm-for-8x)

Sources were read through search summaries, not in full.
