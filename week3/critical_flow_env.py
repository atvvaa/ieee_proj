import numpy as np
import gymnasium as gym
from gymnasium import spaces
from stable_baselines3.common.env_checker import check_env


class CriticalFlowEnv(gym.Env):
    def __init__(self, n_flows=10, n_paths=3, k=3):
        super().__init__()
        self.n, self.p, self.k = n_flows, n_paths, k
        self.observation_space = spaces.Box(0, np.inf, shape=(n_flows + n_paths,), dtype=np.float32)
        self.action_space = spaces.MultiDiscrete([n_flows] * k)

    def _loads(self, assign):
        return np.array([self.demand[assign == j].sum() for j in range(self.p)], dtype=np.float32)

    def _obs(self):
        return np.concatenate([self.demand, self._loads(self.assign)]).astype(np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self.demand = self.np_random.uniform(0.05, 0.5, self.n).astype(np.float32)
        self.assign = self.np_random.integers(0, self.p, self.n)
        self.base_mlu = self._loads(self.assign).max()
        return self._obs(), {}

    def step(self, action):
        assign = self.assign.copy()
        for f in set(int(a) for a in action):
            # TODO
            assign[f]=-1
            L=[0,0,0]
            for flow in range(self.n):
                if assign[flow]==-1:
                    continue
                else:
                    L[assign[flow]]+=self.demand[flow]
            assign[f]=np.argmin(L)
        # TODO
        new_mlu=np.max(self._loads(assign))
        return self._obs(),float(self.base_mlu-new_mlu),True,False,{"mlu":float(new_mlu)}


def top_k_largest(env):
    # TODO
    return np.argsort(env.demand)[-env.k:]
    

def random_k(env):
    # TODO
    return env.np_random.choice(env.n,env.k,replace=False)


if __name__ == "__main__":
    env = CriticalFlowEnv()
    check_env(env)
    env.reset(seed=0)
    for (name,pick) in [("Top K", top_k_largest), ("Random",random_k)]:
        action=pick(env)
        _,reward,_,_,info=env.step(action)
        print("Name:",name,"| Action:",action,"| Base MLU:",env.base_mlu,info["mlu"],reward)
