import math, random, collections
def kappa(a, b):
    pairs = [(x, y) for x, y in zip(a, b) if x not in (None, "") and y not in (None, "")]
    if not pairs: return float("nan")
    n = len(pairs); po = sum(x == y for x, y in pairs) / n
    ca, cb = collections.Counter(x for x, _ in pairs), collections.Counter(y for _, y in pairs)
    pe = sum(ca[k] * cb.get(k, 0) for k in ca) / n / n
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")
def boot_kappa(a, b, B=1000, seed=20261218):
    rng = random.Random(seed); idx = list(range(len(a))); ks = []
    for _ in range(B):
        s = [rng.choice(idx) for _ in idx]; k = kappa([a[i] for i in s], [b[i] for i in s])
        if not math.isnan(k): ks.append(k)
    ks.sort(); return (ks[int(.025 * len(ks))], ks[int(.975 * len(ks)) - 1]) if ks else (float("nan"),) * 2
def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"),) * 3
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0, c - h), min(1, c + h)
def zero_bound(n, alpha=0.05): return 1 - alpha ** (1 / n)
def macro_f1(gold, pred):
    labs = set(g for g in gold if g); f = []
    for l in labs:
        tp = sum(g == l and p == l for g, p in zip(gold, pred)); fp = sum(g != l and p == l for g, p in zip(gold, pred)); fn = sum(g == l and p != l for g, p in zip(gold, pred))
        pr = tp / (tp + fp) if tp + fp else 0; rc = tp / (tp + fn) if tp + fn else 0
        f.append(2 * pr * rc / (pr + rc) if pr + rc else 0)
    return sum(f) / len(f) if f else float("nan")
