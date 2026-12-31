import gymnasium as gym
import numpy as np
import matplotlib.pyplot as plt
from stable_baselines3 import PPO
from stable_baselines3.common.monitor import Monitor


def random_agent_average(episodes=20):
    env = gym.make("CartPole-v1")
    # TODO
    avg=0
    for ep in range(episodes):
        env.reset()
        rewards=0
        done=False
        while not done:
            action=env.action_space.sample()
            observations,reward,terminated,truncated,_=env.step(action)
            done=terminated or truncated
            rewards+=reward
        avg=(avg*(ep)+rewards)/(ep+1)
    print("Random agent average: ",avg)
    return avg

env = Monitor(gym.make("CartPole-v1"))
model = PPO("MlpPolicy", env, seed=0, verbose=0)
model.learn(total_timesteps=50_000)

ep_returns = env.get_episode_rewards()
ep_steps = np.cumsum(env.get_episode_lengths())

# TODO
def main():
    avg=random_agent_average()
    smooth=np.convolve(ep_returns,np.ones(10)/10,mode="valid")
    x=ep_steps[9:]
    plt.figure()
    plt.plot(x,smooth,label="PPO")
    plt.axhline(avg,color="cyan",label="Random Agent")
    plt.xlabel("Environment Steps")
    plt.ylabel("Episode returns")
    plt.legend()
    plt.savefig("ppo_cartpole.png")
    print("Last 10 PPO avg: ",np.mean(ep_returns[-10:]))

if __name__=="__main__":
    main()
