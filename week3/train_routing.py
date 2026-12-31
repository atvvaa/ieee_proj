import sys
sys.path.append("given")
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import torch
from routing_env_given import RoutingEnv
from policy import FlowScorer, flow_features, sample_k

TRAIN_SEEDS = range(0, 1000)
TEST_SEEDS = range(10_000, 10_100)


def train(env, seeds, lr=1e-3, seed=0):
    torch.manual_seed(seed)
    scorer = FlowScorer()
    opt = torch.optim.Adam(scorer.parameters(), lr=lr)
    baseline, history = 0.0, []
    for s in seeds:
        env.reset(seed=s)
        idx, logp = sample_k(scorer(flow_features(env)), env.k)
        _, reward, *_ = env.step(idx)
        # TODO
        adv=reward-baseline
        loss=-(logp*adv)
        opt.zero_grad()
        loss.backward()
        opt.step()
        baseline=0.9*baseline+0.1*reward
        history.append(reward)
    return scorer, history


def evaluate(method, env, seeds, scorer=None):
    rows = []
    for s in seeds:
        env.reset(seed=s)
        # TODO
        if method=="ECMP":
            action=[]
        elif method=="random-K":
            action=env.np_random.choice(env.n,env.k,replace=False)
        elif method=="Top-K":
            demands=[]
            for _,_,d in env.flows:
                demands.append(d)
            action=np.argsort(demands)[-env.k:]
        else:
            with torch.no_grad():
                scores=scorer(flow_features(env))
            action=torch.topk(scores,env.k).indices.numpy()
        info=env.step(action)[-1]
        rows.append({"method": method, "tm_id": s, "mlu": info["mlu"], "rerouted_share": info["rerouted_share"]})
    return rows


if __name__ == "__main__":
    env = RoutingEnv()
    # TODO
    scorer,history=train(env,TRAIN_SEEDS)
    rows=[]
    for method in ["ECMP","random-K","Top-K","RL"]:
        rows+=evaluate(method,env,TEST_SEEDS,scorer)
    df=pd.DataFrame(rows)
    df.to_csv("results.csv",index=False)
    avg=df.groupby("method")["mlu"].mean()
    print(avg)
