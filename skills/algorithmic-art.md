---
name: algorithmic-art
description: Creating generative and algorithmic art with p5.js, seeded randomness, flow fields and interactive parameter exploration.
triggers: [algorithmic art, p5.js, generative art, flow field, seeded randomness, creative coding, visual art]
---

# Algorithmic Art & Generative Aesthetics

Computational aesthetics: making images and animations from rules, randomness and
time instead of from a hand-drawn file. Use this when someone wants art, a
poster, a background, a visual identity, or an exploratory piece generated with
code.

## 1. Pick the movement before the code

Define the aesthetic in one sentence (for example "organic turbulence", "slow
grid drift", "paper-cut geometry"). The sentence decides the rules:

| Movement | Rules that make it |
|---|---|
| Organic turbulence | Perlin noise flow field, 2-4 seeds, soft edges |
| Ordered grids | Modular arithmetic, one rule per cell, deliberate breaks |
| Particle weather | Thousands of simple agents, local attraction/repulsion |
| L-systems | Rewrite grammar, branching angle, recursion depth |

## 2. Implementation with p5.js

- **Seeded randomness is mandatory** for reproducibility:
  `randomSeed(seed)` and `noiseSeed(seed)` at the top of `setup()`.
- **Flow fields**: `noise(x * scale, y * scale)` returns an angle; step particles
  along it and fade old trails with `background(0, 8)`.
- **Particles**: keep state in arrays (position, velocity, age); cap the count so
  the sketch holds 60fps.
- **Interaction**: map pointer position to 2-3 parameters only (scale, hue,
  recursion depth) so the piece stays coherent.
- **Export**: `saveCanvas()` for a still, `saveGif()` or screen capture for
  motion.

## 3. A minimal sketch

```javascript
let seed = 7;
function setup() {
  createCanvas(800, 800);
  randomSeed(seed); noiseSeed(seed);
  background(20);
  noStroke();
}
function draw() {
  const a = noise(frameCount * 0.005, seed) * TWO_PI;
  const r = random(1, 3);
  fill(random(180, 255), 120, 90, 40);
  circle(width / 2 + cos(a) * 300, height / 2 + sin(a) * 300, r * 4);
  if (frameCount > 2000) noLoop();
}
```

## 4. Quality bar

- One idea, executed cleanly: no more than three visual variables changing at once.
- Deliberate palette: 3-5 colours chosen for contrast, not defaults.
- It must look intentional at the first frame and at the last.
- Say what the seed and the parameters do, so the piece can be reproduced.
