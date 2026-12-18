"""FLoCIC koraka 2 in 3: preslikava napak v nenegativna števila in kumulativne vsote.

Preslikava (prva vrednost ostane nespremenjena):
    E >= 0  ->  N = 2E
    E <  0  ->  N = 2|E| - 1

Kumulativne vsote:
    C0 = N0,  Ci = Ci-1 + Ni

Zaporedje C je nepadajoče in je vhod za interpolativno kodiranje.
"""

import numpy as np


def map_errors(errors: np.ndarray) -> np.ndarray:
    """Preslika napake v nenegativna cela števila (int64)."""
    e = np.asarray(errors, dtype=np.int64)
    if e.size == 0:
        return e.copy()
    if e[0] < 0:
        raise ValueError("Prva vrednost mora biti nenegativna (ostane nespremenjena).")
    mapped = np.where(e >= 0, 2 * e, -2 * e - 1)
    mapped[0] = e[0]
    return mapped


def unmap_errors(mapped: np.ndarray) -> np.ndarray:
    """Inverz map_errors."""
    n = np.asarray(mapped, dtype=np.int64)
    if n.size == 0:
        return n.copy()
    if np.any(n < 0):
        raise ValueError("Preslikane vrednosti morajo biti nenegativne.")
    errors = np.where(n % 2 == 0, n // 2, -((n + 1) // 2))
    errors[0] = n[0]
    return errors


def cumulative_sums(mapped: np.ndarray) -> np.ndarray:
    """C0 = N0, Ci = Ci-1 + Ni (int64)."""
    return np.cumsum(np.asarray(mapped, dtype=np.int64))


def inverse_cumulative_sums(sums: np.ndarray) -> np.ndarray:
    """Inverz cumulative_sums: N0 = C0, Ni = Ci - Ci-1."""
    c = np.asarray(sums, dtype=np.int64)
    if c.size == 0:
        return c.copy()
    return np.diff(c, prepend=0)
