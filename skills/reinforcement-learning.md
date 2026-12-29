---
name: reinforcement-learning
description: "Train self-improving agents with reinforcement learning: reward design, replay buffers, DQN and PPO, evaluation, and safe rollout."
triggers: [reinforcement, learning, dqn, ppo, rewards]
imported_from: SKILL.md
---
# Reinforcement Learning

## Overview
Reinforcement learning fits problems where a sequence of decisions has delayed feedback: resource allocation, pricing, scheduling, and ranking. It does not fit problems with a closed-form answer or plentiful labelled data; use supervised learning or a rule there.

## Instructions
- Model the loop first: state, action set, reward, episode boundary, and what counts as a terminal state.
- Start with a baseline policy (random or a hand-written heuristic) and log its reward before training anything.
- Use tabular Q-learning or DQN with a replay buffer for discrete action spaces.
- Use PPO for large or continuous action spaces, or when training in a simulator.
- Normalise observations and rewards; clip reward magnitude to keep value estimates stable.
- Separate the offline simulator from the live environment. Never train directly against production traffic.
- Evaluate on fixed seeds and holdout episodes; report mean and spread, not a single run.
- Log per-step reward, loss, entropy, and episode length. A rising training reward with falling evaluation reward means overfitting or reward hacking.

## Reward Design
- Reward only what you can measure after the decision and cannot game by doing nothing.
- Penalise cost and side effects directly; a policy that acts rarely must not score well by default.
- Add small shaping terms early, then remove them; shaped rewards often change the final policy.
- Check terms against each other: if the sum can be maximised by a degenerate action, add a constraint.
- Review reward changes with the same care as production code, and version them with model checkpoints.

## Examples
```python
# Log-ratio reward trading action cost against outcome gain
def reward_function(success: bool, gain_realized: float, cost_paid: float) -> float:
    if not success:
        return -0.1
    if cost_paid <= 0:
        return 0.0
    return (gain_realized / cost_paid) * 10.0
```

## Deployment Checklist
- Shadow mode: run the policy alongside the baseline and compare decisions without acting on them.
- Offline replay on logged decisions, checked for distribution shift.
- Canary at a small traffic share with automatic rollback on guardrail breach.
- A fixed evaluation loop and a documented kill switch that falls back to the baseline policy.
