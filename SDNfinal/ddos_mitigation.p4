/* -*- P4_16 -*- */
#include <core.p4>
#include <v1model.p4>

/*************************************************************************
*********************** C O N S T A N T S ********************************
*************************************************************************/

const bit<16> TYPE_IPV4 = 0x0800;
const bit<8>  PROTO_TCP = 6;
const bit<6>  TCP_SYN   = 0x02;

#define SYN_FLOOD_THRESHOLD 100
#define BLACKLIST_SIZE 1024

/*************************************************************************
*********************** H E A D E R S  ***********************************
*************************************************************************/

typedef bit<9>  egressSpec_t;
typedef bit<48> macAddr_t;
typedef bit<32> ip4Addr_t;

header ethernet_t {
    macAddr_t dstAddr;
    macAddr_t srcAddr;
    bit<16>   etherType;
}

header ipv4_t {
    bit<4>    version;
    bit<4>    ihl;
    bit<8>    diffserv;
    bit<16>   totalLen;
    bit<16>   identification;
    bit<3>    flags;
    bit<13>   fragOffset;
    bit<8>    ttl;
    bit<8>    protocol;
    bit<16>   hdrChecksum;
    ip4Addr_t srcAddr;
    ip4Addr_t dstAddr;
}

header tcp_t {
    bit<16> srcPort;
    bit<16> dstPort;
    bit<32> seqNo;
    bit<32> ackNo;
    bit<4>  dataOffset;
    bit<3>  res;
    bit<3>  ecn;
    bit<6>  flags;
    bit<16> window;
    bit<16> checksum;
    bit<16> urgentPtr;
}

struct metadata {
    bit<32> hash_index;
    bit<1>  is_blacklisted;
}

struct headers {
    ethernet_t ethernet;
    ipv4_t     ipv4;
    tcp_t      tcp;
}

/*************************************************************************
*********************** P A R S E R  *************************************
*************************************************************************/

parser MyParser(packet_in packet,
                out headers hdr,
                inout metadata meta,
                inout standard_metadata_t standard_metadata) {

    state start {
        transition parse_ethernet;
    }

    state parse_ethernet {
        packet.extract(hdr.ethernet);
        transition select(hdr.ethernet.etherType) {
            TYPE_IPV4: parse_ipv4;
            default: accept;
        }
    }

    state parse_ipv4 {
        packet.extract(hdr.ipv4);
        transition select(hdr.ipv4.protocol) {
            PROTO_TCP: parse_tcp;
            default: accept;
        }
    }

    state parse_tcp {
        packet.extract(hdr.tcp);
        transition accept;
    }
}

/*************************************************************************
************   C H E C K S U M    V E R I F I C A T I O N   *************
*************************************************************************/

control MyVerifyChecksum(inout headers hdr, inout metadata meta) {
    apply { }
}

/*************************************************************************
**************  I N G R E S S   P R O C E S S I N G   *******************
*************************************************************************/

control MyIngress(inout headers hdr,
                  inout metadata meta,
                  inout standard_metadata_t standard_metadata) {

    // DDoS Mitigation: Stateful registers
    register<bit<32>>(BLACKLIST_SIZE) syn_counter;
    register<bit<1>>(BLACKLIST_SIZE) blacklist;

    /*************************************************************************
    ************************ DDoS Mitigation Logic ***************************
    *************************************************************************/

    action compute_hash() {
        meta.hash_index = (bit<32>)(hdr.ipv4.srcAddr & 0x3FF);
    }

    action check_blacklist() {
        blacklist.read(meta.is_blacklisted, meta.hash_index);
    }

    action count_syn() {
        bit<32> current_count;
        syn_counter.read(current_count, meta.hash_index);
        current_count = current_count + 1;
        syn_counter.write(meta.hash_index, current_count);
        
        // If threshold exceeded, add to blacklist
        if (current_count > SYN_FLOOD_THRESHOLD) {
            blacklist.write(meta.hash_index, 1);
        }
    }

    action drop() {
        mark_to_drop(standard_metadata);
    }

    /*************************************************************************
    ************************ L2 Forwarding Logic *****************************
    *************************************************************************/

    action forward(egressSpec_t port) {
        standard_metadata.egress_spec = port;
    }

    action learn_mac() {
        // This action is a placeholder for learning, but we will use a table
    }

    table learn_table {
        key = {
            hdr.ethernet.srcAddr: exact;
        }
        actions = {
            learn_mac;
            NoAction;
        }
        size = 1024;
        default_action = learn_mac;
    }

    table mac_exact {
        key = {
            hdr.ethernet.dstAddr: exact;
        }
        actions = {
            forward;
            NoAction; // Changed from mac_learn to NoAction
        }
        size = 1024;
        default_action = NoAction;
    }

    /*************************************************************************
    *************************** Apply Block **********************************
    *************************************************************************/

    apply {
        // First, learn the source MAC address
        learn_table.apply();

        // Only process IPv4 packets for DDoS mitigation
        if (hdr.ipv4.isValid()) {
            // Compute hash of source IP
            compute_hash();
            
            // Check if source IP is blacklisted
            check_blacklist();
            
            if (meta.is_blacklisted == 1) {
                // Drop packet from blacklisted source
                drop();
                return;
            }
            
            // If packet is TCP SYN, count it
            if (hdr.tcp.isValid() && (hdr.tcp.flags) == TCP_SYN) {
                count_syn();
            }
        }
        
        // L2 forwarding
        if (mac_exact.apply().hit) {
            // Hit: forward to the specified port
        } else {
            // Table miss (e.g. Broadcast ARP)
            // Simplified flooding logic for Star Topology
            // h1(1), h2(2), h3(3)
            
            if (standard_metadata.ingress_port == 1) {
                // h1 -> h2 (Server)
                standard_metadata.egress_spec = 2;
            } else if (standard_metadata.ingress_port == 3) {
                // h3 -> h2 (Server)
                standard_metadata.egress_spec = 2;
            } else {
                // h2 -> h1 (Default)
                standard_metadata.egress_spec = 1;
            }
        }
    }
}

/*************************************************************************
****************  E G R E S S   P R O C E S S I N G   *******************
*************************************************************************/

control MyEgress(inout headers hdr,
                 inout metadata meta,
                 inout standard_metadata_t standard_metadata) {
    apply {
        // No egress processing needed for this simple implementation
    }
}

/*************************************************************************
*************   C H E C K S U M    C O M P U T A T I O N   **************
*************************************************************************/

control MyComputeChecksum(inout headers hdr, inout metadata meta) {
    apply {
        update_checksum(
            hdr.ipv4.isValid(),
            {
                hdr.ipv4.version,
                hdr.ipv4.ihl,
                hdr.ipv4.diffserv,
                hdr.ipv4.totalLen,
                hdr.ipv4.identification,
                hdr.ipv4.flags,
                hdr.ipv4.fragOffset,
                hdr.ipv4.ttl,
                hdr.ipv4.protocol,
                hdr.ipv4.srcAddr,
                hdr.ipv4.dstAddr
            },
            hdr.ipv4.hdrChecksum,
            HashAlgorithm.csum16
        );
    }
}

/*************************************************************************
***********************  D E P A R S E R  ********************************
*************************************************************************/

control MyDeparser(packet_out packet, in headers hdr) {
    apply {
        packet.emit(hdr.ethernet);
        packet.emit(hdr.ipv4);
        packet.emit(hdr.tcp);
    }
}

/*************************************************************************
***********************  S W I T C H  ************************************
*************************************************************************/

V1Switch(
    MyParser(),
    MyVerifyChecksum(),
    MyIngress(),
    MyEgress(),
    MyComputeChecksum(),
    MyDeparser()
) main;

