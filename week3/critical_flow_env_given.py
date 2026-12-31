"""GIVEN - do not edit. Toy critical-flow Env.
N flows with demands sit on P parallel paths (one link each, capacity 1.0).
Action: K flow indices. Each selected flow moves to the currently least-loaded path.
Reward: old MLU - new MLU. One decision per episode."""
import numpy as np
import gymnasium as gym
from gymnasium import spaces


class CriticalFlowEnv(gym.Env):
    def __init__(self, n_flows=10, n_paths=3, k=3):
        super().__init__()
        self.n, self.p, self.k = n_flows, n_paths, k
        self.observation_space = spaces.Box(0, np.inf, shape=(n_flows + n_paths,), dtype=np.float32)
        self.action_space = spaces.MultiDiscrete([n_flows] * k)

    def loads(self, assign):
        return np.array([self.demand[assign == j].sum() for j in range(self.p)], dtype=np.float32)

    def _obs(self):
        return np.concatenate([self.demand, self.loads(self.assign)]).astype(np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self.demand = self.np_random.uniform(0.05, 0.5, self.n).astype(np.float32)
        self.assign = self.np_random.integers(0, self.p, self.n)
        self.base_mlu = float(self.loads(self.assign).max())
        return self._obs(), {}

    def step(self, action):
        assign = self.assign.copy()
        for f in set(int(a) for a in action):
            assign[f] = -1  # take the flow off its path
            assign[f] = int(np.argmin(self.loads(assign)))
        new_mlu = float(self.loads(assign).max())
        return self._obs(), self.base_mlu - new_mlu, True, False, {"mlu": new_mlu}


def top_k_largest(env):
    return list(np.argsort(-env.demand)[: env.k])


def random_k(env):
    return list(env.np_random.choice(env.n, env.k, replace=False))
