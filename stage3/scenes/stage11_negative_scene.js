// Stage 11 negative-argument scene: the session seed selects one invalid call (1..=18).
// Each case is uncaught, so the job must fail with the host's explicit error message.
if (seed === 18) {
  const cvBig = hw.canvas(3000, 100, [0.03, 0.04, 0.06, 1.0]);
  hw.kit.postFX(cvBig, { aa: 4 });
  throw new Error("stage11 negative scene: expected an error for seed 18");
}
const cv = hw.canvas(64, 64, [0.03, 0.04, 0.06, 1.0]);
if (seed === 1) {
  hw.kit.clay(5);
} else if (seed === 2) {
  hw.kit.clay({ toon: { bands: 1 } });
} else if (seed === 3) {
  hw.kit.clay({ toon: { bands: 3.5 } });
} else if (seed === 4) {
  hw.kit.clay({ toon: { softness: 0.9 } });
} else if (seed === 5) {
  hw.kit.clay({ toon: "soft" });
} else if (seed === 6) {
  hw.kit.clay({ clay: { grain: 1.5 } });
} else if (seed === 7) {
  hw.kit.clay({ clay: { grainScale: 0 } });
} else if (seed === 8) {
  hw.kit.clay({ clay: { wrap: -0.1 } });
} else if (seed === 9) {
  hw.kit.clay({ clay: { rim: 2 } });
} else if (seed === 10) {
  hw.kit.clay({ clay: 3 });
} else if (seed === 11) {
  hw.kit.postFX(cv, { aa: 0 });
} else if (seed === 12) {
  hw.kit.postFX(cv, { aa: 2.5 });
} else if (seed === 13) {
  hw.kit.postFX(cv, { aa: 5 });
} else if (seed === 14) {
  hw.kit.postFX(cv, { outline: { width: 0 } });
} else if (seed === 15) {
  hw.kit.postFX(cv, { outline: { color: [1, 0] } });
} else if (seed === 16) {
  hw.kit.postFX(cv, { outline: { threshold: 0 } });
} else if (seed === 17) {
  hw.kit.postFX(cv, { outline: 7 });
} else {
  throw new Error("stage11 negative scene: unknown seed " + seed);
}
throw new Error("stage11 negative scene: expected an error for seed " + seed);
