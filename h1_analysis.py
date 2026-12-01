"""
H1: CPI categories naturally split into "flexible" and "sticky" groups.

Pipeline:
    1. monthly_changes()     index levels -> monthly % changes
    2. build_features()      one row per category describing how its inflation behaves
    3. run_kmeans()          unsupervised clustering (the model never sees the labels)
    4. permutation_test()    does the clustering agree with Bryan & Meyer's labels
                             more than chance would?

Null hypothesis: agreement (adjusted Rand index) between the k-means clusters and
the sticky/flexible labels is no better than random assignment.
"""

import numpy as np
import pandas as pd

from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler


# ---------------------------------------------------------------- 1. changes
def monthly_changes(levels):
    '''
    Index levels -> monthly % change (log difference x 100).
    A missing month (e.g. Oct 2025) makes that month AND the next one NaN;
    every feature below ignores NaNs, so nothing needs filling in.
    '''
    return np.log(levels).diff() * 100


# ---------------------------------------------------------------- 2. features
def _sign_change_rate(s):
    '''Share of months where the change flips direction (up->down or down->up).'''
    signs = np.sign(s.dropna())
    signs = signs[signs != 0]
    return (signs != signs.shift()).iloc[1:].mean()


def _persistence(s, max_lag=12):
    '''Sum of autocorrelations at lags 1..max_lag: high = slow-moving, trending inflation.'''
    return sum(s.autocorr(lag) for lag in range(1, max_lag + 1))


def build_features(changes, oil_changes=None):
    '''
    One row per category. Features (all computed from the monthly % changes):

    log_volatility    log of the std. dev. of monthly changes (logged because
                      energy is ~50x more volatile than rent and would dominate)
    ar1               lag-1 autocorrelation: does this month look like last month?
    persistence       sum of autocorrelations at lags 1-12
    sign_change_rate  how often the change flips between up and down
    corr_oil          correlation with monthly % change in oil prices (optional)

    Note: these come from the aggregate index, NOT the micro price data Bils & Klenow
    used to make the labels. That's what makes H1 a real test: can the
    behavior of the published index recover how often individual prices change?
    '''
    feats = pd.DataFrame(index=changes.columns)
    feats["log_volatility"] = np.log(changes.std())
    feats["ar1"] = changes.apply(lambda s: s.autocorr(1))
    feats["persistence"] = changes.apply(_persistence)
    feats["sign_change_rate"] = changes.apply(_sign_change_rate)
    if oil_changes is not None:
        oil = oil_changes.reindex(changes.index)
        feats["corr_oil"] = changes.apply(lambda s: s.corr(oil))
    feats.index.name = "category"
    return feats


# ---------------------------------------------------------------- 3. clustering
def run_kmeans(features, k=2, seed=42):
    '''
    Standardize features, then k-means. Returns (cluster labels Series, scaled X, fitted model).
    n_init=50 reruns with different starting points so the result doesn't depend on luck.
    '''
    X = StandardScaler().fit_transform(features)
    model = KMeans(n_clusters=k, n_init=50, random_state=seed).fit(X)
    return pd.Series(model.labels_, index=features.index, name="cluster"), X, model


def silhouette_by_k(features, ks=range(2, 7), seed=42):
    '''Silhouette score for several k: shows whether 2 groups is a natural fit for the data.'''
    X = StandardScaler().fit_transform(features)
    return pd.Series(
        {k: silhouette_score(X, KMeans(n_clusters=k, n_init=50, random_state=seed).fit_predict(X))
         for k in ks},
        name="silhouette",
    )


# ---------------------------------------------------------------- 4. test
def permutation_test(clusters, true_labels, n_perm=10_000, seed=42):
    '''
    Adjusted Rand index (ARI) between clusters and the true labels, plus a
    permutation p-value: shuffle the true labels n_perm times and count how
    often random labels agree with the clusters at least as well.

    ARI: 1 = perfect agreement, ~0 = no better than chance.
    '''
    true_labels = pd.Series(true_labels).reindex(clusters.index)
    observed = adjusted_rand_score(true_labels, clusters)

    rng = np.random.default_rng(seed)
    y = true_labels.to_numpy()
    null = np.array([adjusted_rand_score(rng.permutation(y), clusters) for _ in range(n_perm)])
    p_value = (np.sum(null >= observed) + 1) / (n_perm + 1)

    return {"ari": observed, "p_value": p_value, "null_distribution": null}


def crosstab(clusters, true_labels):
    '''Cluster vs. label table: the easiest way to see which categories got "misclassified".'''
    true_labels = pd.Series(true_labels).reindex(clusters.index)
    return pd.crosstab(clusters, true_labels, rownames=["cluster"], colnames=["Bryan & Meyer"])
