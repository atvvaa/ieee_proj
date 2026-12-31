import itertools
import numpy as np
import networkx as nx
import gymnasium as gym
from gymnasium import spaces
from stable_baselines3.common.env_checker import check_env


def build_topology():
    G = nx.Graph()
    for u, v in [("R1", "R2"), ("R2", "R3"), ("R3", "R6"), ("R1", "R4"), ("R4", "R5"), ("R5", "R6"), ("R2", "R5")]:
        G.add_edge(u, v, capacity=10.0)
    return G


def edge_key(u, v):
    return tuple(sorted((u, v)))


def ecmp_loads(G, flows):
    loads = {edge_key(u, v): 0.0 for u, v in G.edges}
    for f in flows:
        a,b,demand=f
        paths=list(nx.all_shortest_paths(G,a,b))
        share=demand/len(paths)
        for p in paths:
            links=list(zip(p,p[1:]))
            for u,v in links:
                loads[edge_key(u,v)]+=share
    return loads

def mlu(G, loads):
    mlus=[]
    for u,v in loads:
        mlus.append(loads[(u,v)]/G.edges[u,v]["capacity"])
    return np.max(mlus)


def candidate_paths(G, s, t, k=3):
    return list(itertools.islice(nx.shortest_simple_paths(G, s, t), k))


class RoutingEnv(gym.Env):
    def __init__(self, k=3, lam=0.1, n_flows=8):
        super().__init__()
        self.G = build_topology()
        self.k, self.lam = k, lam
        nodes = list(self.G.nodes)
        pairs = [(a, b) for a in nodes for b in nodes if a != b][:n_flows]
        rng = np.random.default_rng(0)
        self.flows = [(a, b, float(rng.uniform(1, 5))) for a, b in pairs]
        n_links = self.G.number_of_edges()
        self.observation_space = spaces.Box(0, np.inf, shape=(len(self.flows) + n_links,), dtype=np.float32)
        self.action_space = spaces.MultiDiscrete([len(self.flows)] * k)

    def _obs(self, loads):
        # TODO
        demands=[]
        for f in self.flows:
            _,_,d=f
            demands.append(d)
        utils=[]
        for u,v in loads:
            utils.append(loads[(u,v)]/self.G.edges[u,v]["capacity"])
        return np.array(demands+utils,dtype=np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        # TODO
        new_flows=[]
        for a,b,demand in self.flows:
            new_flows.append((a,b,float(self.np_random.uniform(1,5))))
        self.flows=new_flows
        self.loads=ecmp_loads(self.G,self.flows)
        return self._obs(self.loads),{}

    def step(self, action):
        # TODO
        loads=dict(self.loads)
        moved=0.0
        for i in set(int(x) for x in action):
            a,b,demand=self.flows[i]
            own=ecmp_loads(self.G,[(a,b,demand)])
            for e in loads:
                loads[e]-=own[e]
            paths=candidate_paths(self.G,a,b,self.k)
            scores=[]
            for path in paths:
                links=[]
                for u,v in zip(path,path[1:]):
                    links.append(edge_key(u,v))
                u=[]
                for l in links:
                    u.append(loads[l]/self.G.edges[l]["capacity"])
                scores.append(np.max(u))
            best=paths[np.argmin(scores)]
            for u,v in zip(best,best[1:]):
                loads[edge_key(u,v)]+=demand
            moved+=demand
        new_mlu=mlu(self.G,loads)
        total=0
        for _,_,dem in self.flows:
            total+=dem
        reward= -new_mlu-self.lam*(moved/total)
        return self._obs(loads),float(reward),True,False,{"mlu": float(new_mlu), "rerouted_share":moved/total}
    

if __name__ == "__main__":
    check_env(RoutingEnv())
    # TODO
    env=RoutingEnv()
    print(mlu(env.G,ecmp_loads(env.G,[("R1","R6",6)])))
    env.reset(seed=0)
    print("ECMP MLU:",mlu(env.G,env.loads))
    _,reward,_,_,info=env.step([0,1,2])
    print(info,reward)

