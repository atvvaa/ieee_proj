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
};

vector<Link> links;
double measurementStart = 0.0;
double measurementEnd = 0.0;

void
CountTxBytes(uint32_t index, Ptr<const Packet> packet)
{
    double now = Simulator::Now().GetSeconds();
    if (now >= measurementStart && now < measurementEnd)
    {
        links[index].txBytes += packet->GetSize();
    }
}

int
main(int argc, char* argv[])
{
    // TODO 1: Make start and duration configurable.
    double start = 1.0;
    double duration = 9.0;
    string link0Rate = "5Mbps";
    string link1Rate = "10Mbps";
    string linkDelay = "2ms";
    string offeredRate = "4Mbps";
    uint32_t packetSize = 1024;
    bool csv = false;

    CommandLine command(__FILE__);
    command.AddValue("link0Rate", "Capacity of link n0-n1", link0Rate);
    command.AddValue("link1Rate", "Capacity of link n1-n2", link1Rate);
    command.AddValue("delay", "Delay on both links", linkDelay);
    command.AddValue("dataRate", "Offered UDP rate", offeredRate);
    command.AddValue("packetSize", "UDP payload size", packetSize);
    command.AddValue("csv", "Print CSV row only", csv);
    command.Parse(argc, argv);

    measurementStart = start;
    measurementEnd = start + duration;

    // TODO 2: Add a queue-size option and configure both point-to-point queues.
    // TODO 3: Add a seed option and set it with RngSeedManager.
    NodeContainer nodes;
    nodes.Create(3);

    PointToPointHelper link0;
    link0.SetDeviceAttribute("DataRate", StringValue(link0Rate));
    link0.SetChannelAttribute("Delay", StringValue(linkDelay));

    // TODO 4: Allow link0Delay and link1Delay to be configured independently.
    PointToPointHelper link1;
    link1.SetDeviceAttribute("DataRate", StringValue(link1Rate));
    link1.SetChannelAttribute("Delay", StringValue(linkDelay));

    NetDeviceContainer devices0 = link0.Install(nodes.Get(0), nodes.Get(1));
    NetDeviceContainer devices1 = link1.Install(nodes.Get(1), nodes.Get(2));

    InternetStackHelper stack;
    stack.Install(nodes);

    Ipv4AddressHelper address;
    address.SetBase("10.1.1.0", "255.255.255.0");
    address.Assign(devices0);

    address.SetBase("10.1.2.0", "255.255.255.0");
    Ipv4InterfaceContainer addresses1 = address.Assign(devices1);

    Ipv4GlobalRoutingHelper::PopulateRoutingTables();

    // TODO 5: Add sequence numbers or a packet counter to measure packet loss.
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

    links = {
        {"n0->n1", link0Capacity, 0},
        {"n1->n2", link1Capacity, 0}
    };

    // TODO 6: Register both directions of both links and count queue drops.
    devices0.Get(0)->TraceConnectWithoutContext(
        "PhyTxEnd", MakeBoundCallback(&CountTxBytes, 0));
    devices1.Get(0)->TraceConnectWithoutContext(
        "PhyTxEnd", MakeBoundCallback(&CountTxBytes, 1));

    Simulator::Stop(Seconds(start + duration + 2));
    Simulator::Run();

    double link0Mbps =
        links[0].txBytes * 8.0 / (duration * 1000000.0);
    double link1Mbps =
        links[1].txBytes * 8.0 / (duration * 1000000.0);
    double goodputMbps =
        receiver->GetTotalRx() * 8.0 / (duration * 1000000.0);
    double link0Util = link0Mbps / link0Capacity;
    double link1Util = link1Mbps / link1Capacity;
    double mlu = max(link0Util, link1Util);

    if (csv)
    {
        // TODO 7: Extend this row with loss, utilization, MLU, and drop counts.
        cout << DataRate(offeredRate).GetBitRate() / 1000000.0 << ","
             << link0Mbps << "," << link1Mbps << "," << goodputMbps << "\n";
    }
    else
    {
        cout << "Link\tCapacity\tThroughput\tUtilization\n";
        cout << "n0->n1\t" << link0Capacity << " Mbps\t"
             << link0Mbps << " Mbps\t" << link0Util << "\n";
        cout << "n1->n2\t" << link1Capacity << " Mbps\t"
             << link1Mbps << " Mbps\t" << link1Util << "\n";
        cout << "MLU=" << mlu << "  Goodput=" << goodputMbps << " Mbps\n";
    }

    Simulator::Destroy();
    return 0;
}
