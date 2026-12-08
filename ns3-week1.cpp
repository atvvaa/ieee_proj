/*
 * Week 1 starter:
 * n0 ---- link0 ---- n1 ---- link1 ---- n2
 *
 * Copy to ns-3/scratch/per_link_throughput.cc, then run:
 *   ./ns3 run "scratch/per_link_throughput --dataRate=4Mbps"
 */

#include "ns3/applications-module.h"
#include "ns3/core-module.h"
#include "ns3/internet-module.h"
#include "ns3/network-module.h"
#include "ns3/point-to-point-module.h"
#include "ns3/traffic-control-module.h"

#include <algorithm>
#include <iostream>
#include <string>
#include <vector>

using namespace ns3;
using namespace std;

struct Link
{
    string name;
    double capacityMbps;
    uint64_t txBytes = 0;
    uint64_t drops=0;
};

vector<Link> links;
uint64_t PacketsSent=0;
uint64_t PacketsReceived=0;
double measurementStart = 0.0;
double measurementEnd = 0.0;
uint64_t enqueued0 = 0;
void CountEnq(Ptr<const Packet> packet) {
     enqueued0++; 
}

void
CountTxBytes(uint32_t index, Ptr<const Packet> packet)
{
    double now = Simulator::Now().GetSeconds();
    if (now >= measurementStart && now < measurementEnd)
    {
        links[index].txBytes += packet->GetSize();
    }
}
void OnSent(Ptr<const Packet> packet){
    PacketsSent++;
}
void OnReceived(Ptr<const Packet> packet, const Address& from){
    PacketsReceived++;
}

void CountDrops(uint32_t index, Ptr<const QueueDiscItem> packet){
    links[index].drops++;
}


int
main(int argc, char* argv[])
{
    double start = 1.0;
    double duration = 9.0;
    string link0Rate = "5Mbps";
    string link1Rate = "10Mbps";
    //string linkDelay = "2ms";
    string link1Delay="2ms";
    string link0Delay="2ms";
    string offeredRate = "4Mbps";
    string QueueSize="100p";
    uint32_t packetSize = 1024;
    uint32_t seed=1;
    bool csv = false;

    CommandLine command(__FILE__);
    command.AddValue("link0Rate", "Capacity of link n0-n1", link0Rate);
    command.AddValue("link1Rate", "Capacity of link n1-n2", link1Rate);
    //command.AddValue("delay", "Delay on both links", linkDelay);
    command.AddValue("dataRate", "Offered UDP rate", offeredRate);
    command.AddValue("packetSize", "UDP payload size", packetSize);

    command.AddValue("link0Delay","Delay of link 0",link0Delay);
    command.AddValue("link1Delay","Delay of link 1",link1Delay);

    command.AddValue("csv", "Print CSV row only", csv);
    command.AddValue("QueueSize","Change queue size", QueueSize);

    // TODO 1: Make start and duration configurable.
    command.AddValue("start","Starting time of simulator",start);
    command.AddValue("duration","Duration of simulation",duration);

    command.AddValue("seed","Seed value of simulator",seed);
    command.Parse(argc, argv);

    // TODO 3: Add a seed option and set it with RngSeedManager.
    RngSeedManager::SetSeed(seed);

    measurementStart = start;
    measurementEnd = start + duration;

    NodeContainer nodes;
    nodes.Create(3);

    // TODO 4: Allow link0Delay and link1Delay to be configured independently.
    PointToPointHelper link0;
    link0.SetDeviceAttribute("DataRate", StringValue(link0Rate));
    link0.SetChannelAttribute("Delay", StringValue(link0Delay));

    PointToPointHelper link1;
    link1.SetDeviceAttribute("DataRate", StringValue(link1Rate));
    link1.SetChannelAttribute("Delay", StringValue(link1Delay));

    // TODO 2: Add a queue-size option and configure both point-to-point queues.
    link0.SetQueue("ns3::DropTailQueue<Packet>", "MaxSize", StringValue("1p"));
    link1.SetQueue("ns3::DropTailQueue<Packet>", "MaxSize",StringValue("1p"));

    NetDeviceContainer devices0 = link0.Install(nodes.Get(0), nodes.Get(1));
    NetDeviceContainer devices1 = link1.Install(nodes.Get(1), nodes.Get(2));

    InternetStackHelper stack;
    stack.Install(nodes);

    Ipv4AddressHelper address;
    address.SetBase("10.1.1.0", "255.255.255.0");
    address.Assign(devices0);

    address.SetBase("10.1.2.0", "255.255.255.0");
    Ipv4InterfaceContainer addresses1 = address.Assign(devices1);
    TrafficControlHelper tch;
    tch.Uninstall(devices0);
    tch.Uninstall(devices1);
    tch.SetRootQueueDisc("ns3::FifoQueueDisc", "MaxSize", StringValue(QueueSize));
    QueueDiscContainer q0 = tch.Install(devices0);
    QueueDiscContainer q1 = tch.Install(devices1);

    Ipv4GlobalRoutingHelper::PopulateRoutingTables();

    uint16_t port = 9;
    PacketSinkHelper sink("ns3::UdpSocketFactory",
                          InetSocketAddress(Ipv4Address::GetAny(), port));
    ApplicationContainer sinkApp = sink.Install(nodes.Get(2));
    sinkApp.Start(Seconds(0));
    sinkApp.Stop(Seconds(start + duration + 1.0));

    Ptr<PacketSink> receiver = sinkApp.Get(0)->GetObject<PacketSink>();

    OnOffHelper udp("ns3::UdpSocketFactory",
                    InetSocketAddress(addresses1.GetAddress(1), port));
    udp.SetConstantRate(DataRate(offeredRate), packetSize);

    ApplicationContainer sourceApp = udp.Install(nodes.Get(0));
    sourceApp.Start(Seconds(start));
    sourceApp.Stop(Seconds(start + duration));

    double link0Capacity =
        DataRate(link0Rate).GetBitRate() / 1000000.0;
    double link1Capacity =
        DataRate(link1Rate).GetBitRate() / 1000000.0;

    sourceApp.Get(0)->TraceConnectWithoutContext("Tx", MakeCallback(&OnSent));
    sinkApp.Get(0)->TraceConnectWithoutContext("Rx",MakeCallback(&OnReceived));

    q0.Get(0)->TraceConnectWithoutContext("Drop", MakeBoundCallback(&CountDrops, 0));
    q1.Get(0)->TraceConnectWithoutContext("Drop", MakeBoundCallback(&CountDrops, 1));
    q0.Get(1)->TraceConnectWithoutContext("Drop", MakeBoundCallback(&CountDrops, 2));
    q1.Get(1)->TraceConnectWithoutContext("Drop", MakeBoundCallback(&CountDrops, 3));
    // Ptr<PointToPointNetDevice> dev = DynamicCast<PointToPointNetDevice>(devices0.Get(0));
    // dev->GetQueue()->TraceConnectWithoutContext("Drop", MakeBoundCallback(&CountDrops, 0));

    // Ptr<PointToPointNetDevice> dev1 = DynamicCast<PointToPointNetDevice>(devices1.Get(0));
    // dev1->GetQueue()->TraceConnectWithoutContext("Drop", MakeBoundCallback(&CountDrops, 1));

    // Ptr<PointToPointNetDevice> dev2 = DynamicCast<PointToPointNetDevice>(devices0.Get(1));
    // dev2->GetQueue()->TraceConnectWithoutContext("Drop", MakeBoundCallback(&CountDrops, 2));

    // Ptr<PointToPointNetDevice> dev3 = DynamicCast<PointToPointNetDevice>(devices1.Get(1));
    // dev3->GetQueue()->TraceConnectWithoutContext("Drop", MakeBoundCallback(&CountDrops, 3));

    //dev->GetQueue()->TraceConnectWithoutContext("Enqueue", MakeCallback(&CountEnq));

    links = {
        {"n0->n1", link0Capacity, 0},
        {"n1->n2", link1Capacity, 0},
        {"n1->n0",link0Capacity,0},
        {"n2->n1",link1Capacity,0}
    };

    // TODO 6: Register both directions of both links and count queue drops.
    devices0.Get(0)->TraceConnectWithoutContext(
        "PhyTxEnd", MakeBoundCallback(&CountTxBytes, 0));
    devices1.Get(0)->TraceConnectWithoutContext(
        "PhyTxEnd", MakeBoundCallback(&CountTxBytes, 1));
    devices0.Get(1)->TraceConnectWithoutContext("PhyTxEnd",MakeBoundCallback(&CountTxBytes,2));
    devices1.Get(1)->TraceConnectWithoutContext("PhyTxEnd",MakeBoundCallback(&CountTxBytes,3));
    

    Simulator::Stop(Seconds(start + duration + 2));
    Simulator::Run();

    double link0Mbps =
        links[0].txBytes * 8.0 / (duration * 1000000.0);
    double link1Mbps =
        links[1].txBytes * 8.0 / (duration * 1000000.0);
    double link2Mbps =
        links[2].txBytes * 8.0 / (duration * 1000000.0);
    double link3Mbps =
        links[3].txBytes * 8.0 / (duration * 1000000.0);
    double goodputMbps =
        receiver->GetTotalRx() * 8.0 / (duration * 1000000.0);
    double link0Util = link0Mbps / link0Capacity;
    double link1Util = link1Mbps / link1Capacity;
    double link2Util = link2Mbps / link0Capacity;
    double link3Util = link3Mbps / link1Capacity;
    double mlu = max(link0Util, link1Util);

    // TODO 5: Add sequence numbers or a packet counter to measure packet loss.
    double loss=(PacketsSent>0)?(double)(PacketsSent-PacketsReceived)/PacketsSent:0.0;

    if (csv)
    {
        // TODO 7: Extend this row with loss, utilization, MLU, and drop counts.
        cout << DataRate(offeredRate).GetBitRate() / 1000000.0 << ","
             << link0Mbps << "," << link1Mbps << "," << goodputMbps <<","<<loss<<","<<link0Util<<","<<link1Util<<","<<mlu<<","<<links[0].drops<<"\n";
    }
    else
    {
        cout << "Link\tCapacity\tThroughput\tUtilization\tDrops\n";
        cout << "n0->n1\t" << link0Capacity << " Mbps\t"
             << link0Mbps << " Mbps\t" << link0Util <<"\t"<< links[0].drops<<"\n";
        cout << "n1->n2\t" << link1Capacity << " Mbps\t"
             << link1Mbps << " Mbps\t" << link1Util << "\t"<<links[1].drops<<"\n";
        cout << "n1->n0\t" << link0Capacity << " Mbps\t"
             << link2Mbps << " Mbps\t" << link2Util <<"\t"<<links[2].drops<< "\n";
        cout << "n2->n1\t" << link1Capacity << " Mbps\t"
             << link3Mbps << " Mbps\t" << link3Util <<"\t"<<links[3].drops<< "\n";
        cout << "MLU=" << mlu << "  Goodput=" << goodputMbps << " Mbps\n";
        cout<<"Loss="<<loss<<"\n";
        cout<< "n1->n0 bytes="<<links[2].txBytes<<"  n2->n1 bytes="<<links[3].txBytes <<"\n";
        cout<<"Packets Sent="<<PacketsSent<<"\n";
        cout<<"Packets Received="<<PacketsReceived<<"\n";
        

    }

    Simulator::Destroy();
    return 0;
}
