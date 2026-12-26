import numpy as np


def decide(proba, threshold):
    """Highest level k whose probability of 'k or worse' reaches the threshold."""
    tail = np.cumsum(np.asarray(proba)[:, ::-1], axis=1)[:, ::-1]
    return (tail[:, 1:] >= threshold).sum(axis=1)
