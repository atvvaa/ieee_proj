"""GIVEN - do not edit. Per-flow scoring policy + sampling of K flows without replacement."""
import networkx as nx
import torch
import torch.nn as nn
from routing_env import edge_key


class FlowScorer(nn.Module):
    def __init__(self, feat_dim=3, hidden=64):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(feat_dim, hidden), nn.ReLU(), nn.Linear(hidden, 1))

    def forward(self, feats):  # (N, feat_dim) -> (N,)
        return self.net(feats).squeeze(-1)


def flow_features(env):
    """Per flow: demand/10, max ECMP utilization on its shortest paths, global ECMP MLU."""
    util = {e: u for e, u in zip(env.edges, env.util(env.ecmp))}
    rows = []
    for s, t, d in env.flows:
        edges = {edge_key(u, v) for p in nx.all_shortest_paths(env.G, s, t) for u, v in zip(p, p[1:])}
        rows.append([d / 10.0, max(float(util[e]) for e in edges), float(env.ecmp_mlu)])
    return torch.tensor(rows, dtype=torch.float32)


def sample_k(scores, k):
    """Returns (indices, summed log-prob). Plackett-Luce sampling."""
    mask = torch.zeros_like(scores, dtype=torch.bool)
    chosen, logp = [], 0.0
    for _ in range(k):
        dist = torch.distributions.Categorical(logits=scores.masked_fill(mask, -1e9))
        a = dist.sample()
        logp = logp + dist.log_prob(a)
        mask = mask.clone()
        mask[a] = True
        chosen.append(int(a))
    return chosen, logp
