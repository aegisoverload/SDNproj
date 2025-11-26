#!/usr/bin/env python3
"""
Simple Mininet topology for DDoS mitigation testing
Three hosts connected to one P4 switch

Topology:
    h1 (10.0.0.1) ----+
                      |
    h2 (10.0.0.2) ----+---- s1 (P4 Switch with DDoS mitigation)
                      |
    h3 (10.0.0.3) ----+
"""

from mininet.net import Mininet
from mininet.topo import Topo
from mininet.log import setLogLevel, info
from mininet.cli import CLI
from mininet.link import TCLink
import os
import sys
import subprocess
import time

def run_simple_switch(name, json_path, thrift_port):
    """Run simple_switch in the background"""
    cmd = [
        'simple_switch',
        '--device-id', '0',
        '-i', '1@s1-eth1',
        '-i', '2@s1-eth2', 
        '-i', '3@s1-eth3',
        '--thrift-port', str(thrift_port),
        '--log-console',
        json_path
    ]
    
    log_file = open('/tmp/%s.log' % name, 'w')
    return subprocess.Popen(cmd, stdout=log_file, stderr=log_file)

class SimpleTopo(Topo):
    """Simple star topology with 3 hosts and 1 P4 switch"""
    
    def __init__(self, **opts):
        Topo.__init__(self, **opts)
        
        # Add P4 switch
        s1 = self.addSwitch('s1')
        
        # Add hosts
        h1 = self.addHost('h1', 
                          ip='10.0.0.1/24',
                          mac='08:00:00:00:01:01')
        h2 = self.addHost('h2',
                          ip='10.0.0.2/24',
                          mac='08:00:00:00:02:02')
        h3 = self.addHost('h3',
                          ip='10.0.0.3/24',
                          mac='08:00:00:00:03:03')
        
        # Add links
        self.addLink(h1, s1, port2=1)
        self.addLink(h2, s1, port2=2)
        self.addLink(h3, s1, port2=3)

def configure_switch(thrift_port=9090):
    """Configure P4 switch forwarding rules"""
    info("*** Configuring P4 switch forwarding table\n")
    
    # Wait for switch to be ready
    time.sleep(2)
    
    # MAC forwarding rules using simple_switch_CLI
    commands = [
        # Forward to h1 (port 1)
        "table_add MyIngress.mac_exact MyIngress.forward 08:00:00:00:01:01 => 1",
        # Forward to h2 (port 2)
        "table_add MyIngress.mac_exact MyIngress.forward 08:00:00:00:02:02 => 2",
        # Forward to h3 (port 3)
        "table_add MyIngress.mac_exact MyIngress.forward 08:00:00:00:03:03 => 3",
    ]
    
    for cmd in commands:
        full_cmd = 'echo "%s" | simple_switch_CLI --thrift-port %d' % (cmd, thrift_port)
        info("  %s\n" % cmd)
        result = os.system(full_cmd)
        if result != 0:
            info("  Warning: Command may have failed\n")

def run_topology():
    """Start the network topology"""
    setLogLevel('info')
    
    # Check if JSON file exists
    if not os.path.exists('ddos_mitigation.json'):
        info("*** Error: ddos_mitigation.json not found!\n")
        info("*** Please run 'make compile' first\n")
        return
    
    # Create simple topology
    topo = SimpleTopo()
    net = Mininet(topo=topo, link=TCLink, controller=None)
    
    info("*** Starting network\n")
    net.start()
    
    # Disable checksum offloading on all hosts to fix TCP checksum issues
    info("*** Disabling checksum offloading on hosts...\n")
    for host in net.hosts:
        for intf in host.intfNames():
            if intf != 'lo':
                host.cmd('ethtool --offload %s rx off tx off' % intf)
    
    # Manually start P4 switch
    info("*** Starting P4 switch\n")
    s1 = net.get('s1')
    
    # Stop default switch behavior
    s1.cmd('ovs-vsctl del-br s1 2>/dev/null || true')
    
    # Start simple_switch
    thrift_port = 9090
    switch_proc = run_simple_switch('s1', 'ddos_mitigation.json', thrift_port)
    
    # Wait for switch to start
    info("*** Waiting for switch to initialize...\n")
    time.sleep(3)
    
    # Configure forwarding rules
    configure_switch(thrift_port)
    
    info("\n*** Network topology ready!\n")
    info("=" * 60 + "\n")
    info("Hosts:\n")
    info("  h1: 10.0.0.1 (Normal Client)\n")
    info("  h2: 10.0.0.2 (Victim Server)\n")
    info("  h3: 10.0.0.3 (Attacker)\n")
    info("\nTest Commands:\n")
    info("  1. Test connectivity: h1 ping -c 3 h2\n")
    info("  2. Open terminals: xterm h1 h2 h3\n")
    info("  3. On h2: python3 victim.py\n")
    info("  4. On h1: python3 client.py 10.0.0.2\n")
    info("  5. On h3: python3 attacker.py 10.0.0.2\n")
    info("  6. On h1 again: python3 client.py 10.0.0.2\n")
    info("=" * 60 + "\n\n")
    
    try:
        CLI(net)
    finally:
        info("*** Stopping network\n")
        switch_proc.terminate()
        switch_proc.wait()
        net.stop()

if __name__ == '__main__':
    run_topology()

