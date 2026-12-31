import numpy as np
import gymnasium as gym
from gymnasium import spaces
from stable_baselines3 import PPO
from stable_baselines3.common.env_checker import check_env


class ToyGridEnv(gym.Env):
    def __init__(self, size=5, max_steps=50):
        super().__init__()
        self.size, self.max_steps = size, max_steps
        self.observation_space = spaces.Box(0, size - 1, shape=(2,), dtype=np.float32)
        self.action_space = spaces.Discrete(4)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        # TODO
        self.pos,self.t=(0,0),0
        return(np.array(self.pos,dtype=np.float32), {})

    def step(self, action):
        # TODO
        r,c=self.pos
        if action==0:
            r-=1
        elif action==1:
            r+=1
        elif action==2:
            c-=1
        else:
            c+=1
        r=max(0,min(r,self.size-1))
        c=max(0,min(c,self.size-1))
        self.pos=(r,c)
        if r==4 and c==4:
            reward=10
            terminated=True
        else:
            terminated=False
            reward=-1
        self.t+=1
        if self.t==50:
            truncated=True
        else:
            truncated=False
        return( np.array(self.pos,dtype=np.float32),reward,terminated,truncated, {})

    def render(self):
        pass


if __name__ == "__main__":
    env = ToyGridEnv()
    check_env(env)
    # TODO
    model=PPO("MlpPolicy",env,seed=0,verbose=0)
    model.learn(total_timesteps=20000)
    successes=0
    for ep in range(10):
        obs,_=env.reset()
        done=False
        while not done:
            action,_=model.predict(obs,deterministic=True)
            obs,r,terminated,truncated,_=env.step(action)
            done=terminated or truncated
        if terminated:
            successes+=1
    print("Success: ",successes/10)