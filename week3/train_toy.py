import sys
sys.path.append("given")
import numpy as np
import torch
import torch.nn as nn
import matplotlib.pyplot as plt
from critical_flow_env_given import CriticalFlowEnv, top_k_largest, random_k


class FlowScorer(nn.Module):
    def __init__(self, feat_dim=3, hidden=64):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(feat_dim, hidden), nn.ReLU(), nn.Linear(hidden, 1))

    def forward(self, feats):
        return self.net(feats).squeeze(-1)


def flow_features(env):
    # TODO
    L=env.loads(env.assign)
    rows=[]
    for f in range(env.n):
        rows.append([env.demand[f],L[env.assign[f]],env.base_mlu])
    return torch.tensor(np.array(rows), dtype=torch.float32)


def sample_k(scores, k):
    mask = torch.zeros_like(scores, dtype=torch.bool)
    chosen, logp = [], 0.0
    masked=scores.clone()
    for _ in range(k):
        # TODO
        masked=masked.clone()
        for f in range(len(scores)):
            if mask[f]==True:
                masked[f]=float("-inf")
        dist=torch.distributions.Categorical(logits=masked)
        i=dist.sample()
        logp=logp+dist.log_prob(i)
        mask=mask.clone()
        mask[i]=True
        chosen.append(i.item())
    return chosen, logp


def train(episodes=2000, lr=1e-3, seed=0):
    torch.manual_seed(seed)
    env = CriticalFlowEnv()
    scorer = FlowScorer()
    opt = torch.optim.Adam(scorer.parameters(), lr=lr)
    baseline, history = 0.0, []
    for ep in range(episodes):
        env.reset(seed=seed + ep)
        scores = scorer(flow_features(env))
        idx, logp = sample_k(scores, env.k)
        _, reward, *_ = env.step(np.array(idx))
        # TODO
        adv=reward-baseline
        loss=-(logp*adv)
        opt.zero_grad()
        loss.backward()
        opt.step()
        baseline=0.9*baseline+0.1*reward
        history.append(reward)
    return scorer, history


if __name__ == "__main__":
    scorer, history = train()
    env=CriticalFlowEnv()
    results={"Using RL":[],"Top-K":[],"Random":[]}
    for seed in range(30_000,30_200):
        env.reset(seed=seed)
        with torch.no_grad():
            scores=scorer(flow_features(env))
        rl_action=torch.topk(scores,env.k,largest=True).indices.numpy()

        for name,action in [("Using RL",rl_action), ("Top-K",top_k_largest(env)),("Random",random_k(env))]:
            info=env.step(action)[-1]
            results[name].append(info["mlu"])

    for name in results:
        print(name, np.mean(results[name]))
    avg=np.convolve(history,np.ones(100)/100,mode="valid")
    plt.plot(avg)
    plt.xlabel("Episode")
    plt.ylabel("Reward")
    plt.savefig("task4_graph.png")
