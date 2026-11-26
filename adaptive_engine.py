"""Adaptive Engine (Table 3.1): learner knowledge tracing and level estimation.

IMPORTANT: Chapter 3 specifies Attentive Knowledge Tracing (AKT). AKT is a Transformer that needs
a large dataset of learner interactions to be trained, which a one-week prototype does not have.
This module therefore implements Bayesian Knowledge Tracing (BKT, Corbett & Anderson, 1994), the
classic probabilistic model reviewed in Section 2.2.4, as a scaled-down stand-in. The interface
(update a knowledge state after each answer, estimate the level, choose the next skill) is the one
an AKT model would plug into later.

Run `python adaptive_engine.py` to validate the engine on simulated learners (WP3).
"""
import random

SKILLS = ["vocabulary", "grammar", "listening"]
LEVELS = ["A1", "A2", "B1"]

P_INIT, P_LEARN, P_GUESS, P_SLIP = 0.2, 0.1, 0.2, 0.1


def default_state():
    return {s: {"p": P_INIT, "n": 0} for s in SKILLS}


def bkt_update(p, correct, learn=P_LEARN, guess=P_GUESS, slip=P_SLIP):
    """Posterior probability that the skill is known after one observed answer, then learning step."""
    if correct:
        num = p * (1 - slip)
        den = num + (1 - p) * guess
    else:
        num = p * slip
        den = num + (1 - p) * (1 - guess)
    post = num / den
    return post + (1 - post) * learn


def predict_correct(p):
    """Probability that the next answer will be correct."""
    return p * (1 - P_SLIP) + (1 - p) * P_GUESS


def update_state(state, skill, correct):
    new = {s: dict(v) for s, v in state.items()}
    new[skill]["p"] = bkt_update(new[skill]["p"], correct)
    new[skill]["n"] += 1
    return new


def estimate_level(state, start_level="A1", min_obs=5):
    """CEFR level from the (observation-weighted) mean knowledge probability."""
    n = sum(v["n"] for v in state.values())
    if n < min_obs:
        return start_level
    mean_p = sum(v["p"] * v["n"] for v in state.values()) / n
    if mean_p >= 0.85:
        return "B1"
    if mean_p >= 0.6:
        return "A2"
    return "A1"


def choose_skill(state, rng=random):
    """Pick the skill to practise next: weaker skills are more likely, but all stay possible."""
    weights = [(1 - state[s]["p"]) + 0.15 for s in SKILLS]
    return rng.choices(SKILLS, weights=weights, k=1)[0]


def simulate(true_p_correct, n_answers=30, seed=0):
    """Simulate a learner who answers correctly with a fixed probability; return final state."""
    rng = random.Random(seed)
    state = default_state()
    for _ in range(n_answers):
        skill = choose_skill(state, rng)
        state = update_state(state, skill, rng.random() < true_p_correct)
    return state


if __name__ == "__main__":
    print(f"{'true P(correct)':>16} {'mean p_known':>13} {'estimated level':>16}   (30 answers, averaged over 200 learners)")
    for tp in (0.2, 0.4, 0.6, 0.8, 0.95):
        means, levels = [], {"A1": 0, "A2": 0, "B1": 0}
        for seed in range(200):
            st = simulate(tp, 30, seed)
            means.append(sum(v["p"] * v["n"] for v in st.values()) / max(1, sum(v["n"] for v in st.values())))
            levels[estimate_level(st)] += 1
        dominant = max(levels, key=levels.get)
        print(f"{tp:>16.2f} {sum(means) / len(means):>13.2f} {dominant:>16}   {levels}")
