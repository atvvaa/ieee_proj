# Week 2 Runbook

## Source and Changes
Upstream: https://github.com/alejandrogomez314/network-simulator.git
The changes include one path fix, and size reduction of two files owing to device limitations. Changes can be found in week2/changes/

## Setup

### First we clone the SEI repo to a folder called sei_tutorial
`git clone https://github.com/alejandrogomez314/network-simulator.git sei_tutorial`

`cd sei_tutorial`

### To use the same version of the repo everytime, since we cloned it and used it
`git checkout 1a5032936ec4e9559db99b1709a6c16d51d864a6`

### To use the modified versions of some files that have been changed from the cloned repo to account for device limitations
`cp -r ~/Projects/ieee_proj/week2/changes/scenarios/. scenarios/`

### To build the ns3-lena image and run the hello-world test
`sudo docker compose -f scenarios/hello-slim.yaml up --build`

### To close the hello-world test container, but the ns3-lena image is retained
`sudo docker compose -f scenarios/hello-slim.yaml down`

### Building the images for left and right which will later be  used in our simulation. The image is named 'ubuntu-net' and its Dockerfile is named ueDevice.Dockerfile in the images folder
`sudo docker build -t ubuntu-net -f scenarios/images/ueDevice.Dockerfile scenarios/images`


### Installing ifconfig tool for network interfaces
`sudo apt install net-tools`

### This simulation requires the firewall to be turned off. This command loads the kernet part so that the next command can turn the firewall off.
`sudo modprobe br_netfilter`

### Turning off the firewall, creating the bridges, taps, veths and starting containers
`sudo bash scripts/setup.sh`

### Confirming if the containers are indeed running
`sudo docker ps`
You should be able to see the three running containers: left,right and ns-3.

## Run Commands

### Starting the simulation process inside the ns-3 container (Terminal 1)
`sudo docker exec -it ns-3 ./ns3 run scratch/tap-csma-scenario`

### Checking whether connection has been successfully established by making 'right' container ping the 'left' container (Terminal 2)
`sudo docker exec right ping -c 5 10.0.0.1`
Runs the ping process on the right container. The `-c` means 'count', and `-c 5` means 5 packets are to be sent to the IP address 10.0.0.1 which has been assigned to 'left'.

### Running netcat process on 'left' container in 'listen' mode (Terminal 3)
`sudo docker exec left nc -l -p 5000`
`-l` means the process is 'listening' or waiting for a packet on port number 5000 (`-p 5000`).

### Sending a message from 'right' to see if the connection is indeed working (Terminal 2)
`sudo docker exec right bash -c 'echo "hello from the other side" | nc -q 1 10.0.0.1 5000'`
Runs the command 'echo "hello from the other side" | nc -q 1 10.0.0.1 5000' inside a bash shell inside 'right'. The echo command outputs the string and the pipe feeds it to netcat (nc) which is running in client mode since there is no `-l`. Netcat sends the message to destination address 10.0.0.1 on port 5000, which is the port the netcat on container 'left' is listening at.

### Rerunning the simulation with modified Delay value
First stop the current running ns-3 container by using Ctrl+C on Terminal 1 (the terminal in which the ns-3 container was running).

Next restart ns-3 with modified Delay value
`sudo docker exec -it ns-3 ./ns3 run "scratch/tap-csma-scenario --ns3::CsmaChannel::Delay=50ms"`
Now, the Delay has been set to 50 ms.

Run ping on 'right' to see the new values
`sudo docker exec right ping -c 5 10.0.0.1`


## Teardown Commands

### Stopping the ns-3 container
Press `Ctrl+C` in the terminal running ns-3.

Then run-
`sudo bash scripts/teardown.sh`

Then run-
`sudo docker ps -a`
To confirm that all the containers have been removed.


## Before and After Comparison of Changed Link Property

### Before
Packet loss- 0%
Time- 4109 ms
Min Round Trip-Time (rtt)- 0.580 ms
Avg Round Trip-Time (rtt)- 0.853 ms
Max Round Trip-Time (rtt)- 1.053 ms

### After
Packet loss- 0%
Time- 4006 ms
Min Round Trip-Time (rtt)- 101.033 ms
Avg Round Trip-Time (rtt)- 101.239 ms
Max Round Trip-Time (rtt)- 101.426 ms

The difference between avg rtt in the before and after scenarios, which is of about 100 ms, can be explained by the effect that a Delay of 50ms was added in the 'After' scenario in the ns-3 channel, as a result of which each round-trip saw an increment of about 50+50=100 ms.

## Versions
Ubuntu 26.04.1 LTS
7.0.0-48-generic
Docker version 29.10.2, build 57d3ebd
Docker Compose version v5.8.1

## Troubleshooting

- NS-3 image build occupied a lot of space, pushing available space to <1GB: Fixed by discarding unwanted modules and building a slimmer version of the same image
- `setup.sh` stopped with "/proc/sys/net/bridge: No such file or directory", the br_netfilter module wasn't loaded:  Fixed with `sudo modprobe br_netfilter` before setup.
- The .yaml compose file used ${PWD} to access tap-csma-scenario.cc which would fail if the command was run from sei_tutorial: Fixed by changing the .yaml file to use ./ to search for the same file.

## Individual Note

### Packet Path
right->veth->r-bridge->r-tap->ns-3->l-tap->l-bridge->veth->left

We use Docker compose to run 3 containers, left, right and ns-3. We use veth (virtual ethernet) to connect right with a bridge (r-bridge), and the bridge connects to a tap which connects to ns-3 ( A tap is a virtual network interface on linux that connects to a program instead of a cable), allowing for the real data to be transmitted through a simulated network using the ns-3 container. On the other side, ns-3 again connects to a tap bridge which is connected to left (the destination container) using veth. Left uses the same route to send packets to right.
