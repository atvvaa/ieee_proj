import gymnasium as gym
import numpy as np
import torch
import torch.nn as nn
import matplotlib.pyplot as plt


class Policy(nn.Module):
    def __init__(self, obs_dim, n_actions, hidden=64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(obs_dim, hidden), nn.ReLU(), nn.Linear(hidden, n_actions)
        )

    def forward(self, obs):
        return torch.distributions.Categorical(logits=self.net(obs))


def run_episode(env, policy, seed=None):
    obs, _ = env.reset(seed=seed)
    log_probs, entropies, rewards, done = [], [], [], False
    while not done:
        dist = policy(torch.as_tensor(obs, dtype=torch.float32))
        action = dist.sample()
        log_probs.append(dist.log_prob(action))
        entropies.append(dist.entropy())
        obs, r, terminated, truncated, _ = env.step(action.item())
        rewards.append(r)
        done = terminated or truncated
    return log_probs, entropies, rewards


def returns_to_go(rewards, gamma=0.99):
    G=0.0
    out=[]
    for r in reversed(rewards):
        G=r+gamma*G
        out.append(G)
    out.reverse()
    return torch.tensor(out, dtype=torch.float32)


def train(use_baseline, seed, episodes=500, lr=1e-2, ent_coef=0.0):
    torch.manual_seed(seed)
    np.random.seed(seed)
    env = gym.make("CartPole-v1")
    policy = Policy(env.observation_space.shape[0], env.action_space.n)
    opt = torch.optim.Adam(policy.parameters(), lr=lr)
    baseline, history = 0.0, []
    for ep in range(episodes):
        log_probs, entropies, rewards = run_episode(env, policy, seed=seed + ep)
        G = returns_to_go(rewards)
        # TODO
        log_prob=torch.stack(log_probs)
        ent=torch.stack(entropies)
        if(use_baseline):
            b=baseline
        else:
            b=0
        adv=G-b
        loss= -(log_prob*adv).mean() - ent_coef*ent.mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
        baseline=0.9*baseline+0.1*G.mean().item()
        history.append(sum(rewards))
    return history


if __name__ == "__main__":
    # TODO
    for use_baseline in [True,False]:
        if(use_baseline):
            lb="With baseline"
        else:
            lb="Without baseline"
        runs=[]
        for seed in range(3):
            history=train(use_baseline,seed=seed)
            runs.append(history)
        mean=np.mean(runs,axis=0)
        print(lb,np.mean(mean[-100:]))
        plt.plot(mean,label=lb)
    plt.xlabel("Number of episodes")
    plt.ylabel("Return")
    plt.legend()
    plt.savefig("task-2.png")

