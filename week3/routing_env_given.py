"""GIVEN - do not edit. Routing Env on a 6-router topology (placeholder: replace
build_topology() with your real topology if you like; nothing else needs to change).
reset(seed) draws a random traffic matrix. Action: K flow indices to reroute. Rerouted
flows take the least-utilized of their 3 shortest candidate paths; others stay on ECMP.
Reward: -MLU - lam * rerouted_demand / total_demand."""
import itertools
import numpy as np
import networkx as nx
import gymnasium as gym
from gymnasium import spaces


def build_topology():
    G = nx.Graph()
    for u, v in [("R1", "R2"), ("R2", "R3"), ("R3", "R6"), ("R1", "R4"), ("R4", "R5"), ("R5", "R6"), ("R2", "R5")]:
        G.add_edge(u, v, capacity=10.0)
    return G


def edge_key(u, v):
    return tuple(sorted((u, v)))


def ecmp_loads(G, flows):
    loads = {edge_key(u, v): 0.0 for u, v in G.edges}
    for s, t, d in flows:
        paths = list(nx.all_shortest_paths(G, s, t))
        for p in paths:
            for u, v in zip(p, p[1:]):
                loads[edge_key(u, v)] += d / len(paths)
    return loads


def mlu(G, loads):
    return max(loads[edge_key(u, v)] / G[u][v]["capacity"] for u, v in G.edges)


def candidate_paths(G, s, t, k=3):
    return list(itertools.islice(nx.shortest_simple_paths(G, s, t), k))


class RoutingEnv(gym.Env):
    def __init__(self, k=3, lam=0.1, n_flows=10, load_scale=1.0):
        super().__init__()
        self.G = build_topology()
        self.k, self.lam, self.load_scale = k, lam, load_scale
        self.edges = [edge_key(u, v) for u, v in self.G.edges]
        nodes = list(self.G.nodes)
        all_pairs = [(a, b) for a in nodes for b in nodes if a != b]
        pick = np.random.default_rng(0).choice(len(all_pairs), n_flows, replace=False)
        self.pairs = [all_pairs[i] for i in pick]
        self.n = n_flows
        self.observation_space = spaces.Box(0, np.inf, shape=(self.n + len(self.edges),), dtype=np.float32)
        self.action_space = spaces.MultiDiscrete([self.n] * k)

    def util(self, loads):
        return np.array([loads[e] / self.G[e[0]][e[1]]["capacity"] for e in self.edges], dtype=np.float32)

    def _obs(self):
        d = np.array([f[2] for f in self.flows], dtype=np.float32)
        return np.concatenate([d, self.util(self.ecmp)]).astype(np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        demands = self.np_random.uniform(1, 5, self.n) * self.load_scale
        self.flows = [(s, t, float(d)) for (s, t), d in zip(self.pairs, demands)]
        self.ecmp = ecmp_loads(self.G, self.flows)
        self.ecmp_mlu = mlu(self.G, self.ecmp)
        return self._obs(), {}

    def step(self, action):
        loads = dict(self.ecmp)
        rerouted = 0.0
        for f in set(int(a) for a in action):
            s, t, d = self.flows[f]
            paths = list(nx.all_shortest_paths(self.G, s, t))
            for p in paths:  # remove this flow's ECMP share
                for u, v in zip(p[:-1], p[1:]):
                    loads[edge_key(u, v)] -= d / len(paths)

            def cost(path):
                return max((loads[edge_key(u, v)] + d) / self.G[u][v]["capacity"] for u, v in zip(path, path[1:]))

            best = min(candidate_paths(self.G, s, t), key=cost)
            for u, v in zip(best, best[1:]):
                loads[edge_key(u, v)] += d
            rerouted += d
        total = sum(f[2] for f in self.flows)
        m = mlu(self.G, loads)
        info = {"mlu": m, "ecmp_mlu": self.ecmp_mlu, "rerouted_share": rerouted / total}
        return self._obs(), -m - self.lam * rerouted / total, True, False, info
