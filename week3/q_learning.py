import numpy as np
import gymnasium as gym
import matplotlib.pyplot as plt

SEED = 0
rng = np.random.default_rng(SEED)


class GridWorld:
    MOVES = {0: (-1, 0), 1: (1, 0), 2: (0, -1), 3: (0, 1)}

    def __init__(self, size=5, max_steps=50):
        self.size, self.max_steps = size, max_steps

    def reset(self):
        self.pos, self.t = (0, 0), 0
        return self.pos

    def step(self, action):
        # TODO
        delta_r,delta_c=self.MOVES[action]
        r,c=self.pos
        new_r=max(0,min(r+delta_r,4))
        new_c=max(0,min(c+delta_c,4))
        self.pos=new_r,new_c
        self.t+=1
        at_goal= self.pos==(4,4)
        if at_goal==True:
            reward=10
        else:
            reward=-1
        if at_goal==True or self.t==50:
            done=True
        else:
            done=False
        return self.pos,reward,done


def random_agent(episodes=100):
    env = GridWorld()
    total_r,total_s,success=0,0,0
    # TODO
    for ep in range(episodes):
        env.reset()
        done=False
        while done==False:
            a=rng.integers(4)
            pos,reward,done=env.step(a)
            total_r+=reward
        total_s+=env.t
        if env.pos==(4,4):
            success+=1
    print(total_r/episodes,total_s/episodes,success/episodes)        



def train(episodes=1000, alpha=0.1, gamma=0.99, eps_start=1.0, eps_end=0.01):
    env = gym.make("FrozenLake-v1", is_slippery=False)
    Q = np.zeros((env.observation_space.n, env.action_space.n))
    rewards = []
    eps = eps_start
    dec= 0.00099
    for ep in range(episodes):
        s, _ = env.reset(seed=SEED + ep)
        done, total = False, 0.0
        while not done:
            x=rng.random()
            if x<eps:
                a=rng.integers(4)
            else:
                a=np.argmax(Q[s])
            s2,r,terminated,truncated,_=env.step(a)
            done= terminated or truncated
            if terminated and s2!=15:
                r-=0.01
            elif terminated:
                best_next=0
            else:
                best_next=np.max(Q[s2])
            Q[s,a]+=alpha * ((r + gamma * best_next) - Q[s, a])
            s=s2
            total+=r
        eps-=dec
        rewards.append(total)
    return Q, rewards
    

def test(Q, episodes=100):
    # TODO
    env=gym.make("FrozenLake-v1",is_slippery=False)
    successes=0
    for ep in range(episodes):
        s,_=env.reset()
        done=False
        while done==False:
            a=np.argmax(Q[s])
            s,r,terminated,truncated,_=env.step(a)
            done=terminated or truncated
        if r==1:
            successes+=1
    return successes/episodes



def plot(Q, rewards, window=50):
    avg = np.convolve(rewards, np.ones(window) / window, mode="valid")
    plt.figure()
    plt.plot(avg)
    plt.xlabel("Episodes")
    plt.ylabel("Average Reward")
    plt.title("Graph-1")
    plt.savefig("G1.png")
    plt.figure()
    plt.imshow(Q,aspect="auto")
    plt.colorbar()
    plt.xlabel("Moves")
    plt.ylabel("Squares")
    plt.title("Graph 2")
    plt.savefig("G2.png")



if __name__ == "__main__":
    random_agent()
    Q, rewards = train()
    print(sum(rewards[-100:])/100)
    plot(Q, rewards)
    print("test success rate:", test(Q))
