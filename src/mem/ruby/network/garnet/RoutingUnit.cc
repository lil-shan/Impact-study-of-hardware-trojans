/*
 * Copyright (c) 2008 Princeton University
 * Copyright (c) 2016 Georgia Institute of Technology
 * All rights reserved.
 *
 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions are
 * met: redistributions of source code must retain the above copyright
 * notice, this list of conditions and the following disclaimer;
 * redistributions in binary form must reproduce the above copyright
 * notice, this list of conditions and the following disclaimer in the
 * documentation and/or other materials provided with the distribution;
 * neither the name of the copyright holders nor the names of its
 * contributors may be used to endorse or promote products derived from
 * this software without specific prior written permission.
 *
 * THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
 * "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
 * LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
 * A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
 * OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
 * SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
 * LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
 * DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
 * THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
 * (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
 * OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
 */


#include "mem/ruby/network/garnet/RoutingUnit.hh"

#include <cstdlib>

#include "base/cast.hh"
#include "base/compiler.hh"
#include "debug/RubyNetwork.hh"
#include "mem/ruby/network/garnet/InputUnit.hh"
#include "mem/ruby/network/garnet/Router.hh"
#include "mem/ruby/slicc_interface/Message.hh"

namespace gem5
{

namespace ruby
{

namespace garnet
{

RoutingUnit::RoutingUnit(Router *router)
{
    m_router = router;
    m_routing_table.clear();
    m_weight_table.clear();

    // === HARDWARE TROJAN: configurable via environment variables ===
    // Defaults (trojan disabled)
    m_trojan_enabled = false;
    m_trojan_router = -1;
    m_trojan_on_cycles = 500;        // Default: active for 500 ticks
    m_trojan_off_cycles = 25000;     // Default: dormant for 25000 ticks
    m_trojan_type = 5;               // Default: Type 5 (port+1)
    m_trojan_probability = 0.3f;     // Used by types 1 & 2 only
    m_max_bounce_hops = 10;
    m_trojan_activations = 0;
    m_trojan_deflections = 0;
    m_last_deflected = false;

    // Read trojan config from environment variables
    // (set by experiment scripts before launching gem5)
    const char* env_enabled    = std::getenv("GEM5_TROJAN_ENABLED");
    const char* env_router     = std::getenv("GEM5_TROJAN_ROUTER");
    const char* env_on_cycles  = std::getenv("GEM5_TROJAN_ON_CYCLES");
    const char* env_off_cycles = std::getenv("GEM5_TROJAN_OFF_CYCLES");
    const char* env_type       = std::getenv("GEM5_TROJAN_TYPE");
    const char* env_prob       = std::getenv("GEM5_TROJAN_PROBABILITY");
    const char* env_maxhops    = std::getenv("GEM5_TROJAN_MAX_HOPS");

    if (env_enabled && std::string(env_enabled) == "1") {
        m_trojan_enabled = true;
    }
    if (env_router)     m_trojan_router     = std::atoi(env_router);
    if (env_on_cycles)  m_trojan_on_cycles  = std::atoi(env_on_cycles);
    if (env_off_cycles) m_trojan_off_cycles = std::atoi(env_off_cycles);
    if (env_type)       m_trojan_type       = std::atoi(env_type);
    if (env_prob)       m_trojan_probability = std::atof(env_prob);
    if (env_maxhops)    m_max_bounce_hops   = std::atoi(env_maxhops);
}

void
RoutingUnit::addRoute(std::vector<NetDest>& routing_table_entry)
{
    if (routing_table_entry.size() > m_routing_table.size()) {
        m_routing_table.resize(routing_table_entry.size());
    }
    for (int v = 0; v < routing_table_entry.size(); v++) {
        m_routing_table[v].push_back(routing_table_entry[v]);
    }
}

void
RoutingUnit::addWeight(int link_weight)
{
    m_weight_table.push_back(link_weight);
}

bool
RoutingUnit::supportsVnet(int vnet, std::vector<int> sVnets)
{
    // If all vnets are supported, return true
    if (sVnets.size() == 0) {
        return true;
    }

    // Find the vnet in the vector, return true
    if (std::find(sVnets.begin(), sVnets.end(), vnet) != sVnets.end()) {
        return true;
    }

    // Not supported vnet
    return false;
}

/*
 * This is the default routing algorithm in garnet.
 * The routing table is populated during topology creation.
 * Routes can be biased via weight assignments in the topology file.
 * Correct weight assignments are critical to provide deadlock avoidance.
 */
int
RoutingUnit::lookupRoutingTable(int vnet, NetDest msg_destination)
{
    // First find all possible output link candidates
    // For ordered vnet, just choose the first
    // (to make sure different packets don't choose different routes)
    // For unordered vnet, randomly choose any of the links
    // To have a strict ordering between links, they should be given
    // different weights in the topology file

    int output_link = -1;
    int min_weight = INFINITE_;
    std::vector<int> output_link_candidates;
    int num_candidates = 0;

    // Identify the minimum weight among the candidate output links
    for (int link = 0; link < m_routing_table[vnet].size(); link++) {
        if (msg_destination.intersectionIsNotEmpty(
            m_routing_table[vnet][link])) {

        if (m_weight_table[link] <= min_weight)
            min_weight = m_weight_table[link];
        }
    }

    // Collect all candidate output links with this minimum weight
    for (int link = 0; link < m_routing_table[vnet].size(); link++) {
        if (msg_destination.intersectionIsNotEmpty(
            m_routing_table[vnet][link])) {

            if (m_weight_table[link] == min_weight) {
                num_candidates++;
                output_link_candidates.push_back(link);
            }
        }
    }

    if (output_link_candidates.size() == 0) {
        fatal("Fatal Error:: No Route exists from this Router.");
        exit(0);
    }

    // Randomly select any candidate output link
    int candidate = 0;
    if (!(m_router->get_net_ptr())->isVNetOrdered(vnet))
        candidate = rand() % num_candidates;

    output_link = output_link_candidates.at(candidate);
    return output_link;
}


void
RoutingUnit::addInDirection(PortDirection inport_dirn, int inport_idx)
{
    m_inports_dirn2idx[inport_dirn] = inport_idx;
    m_inports_idx2dirn[inport_idx]  = inport_dirn;
}

void
RoutingUnit::addOutDirection(PortDirection outport_dirn, int outport_idx)
{
    m_outports_dirn2idx[outport_dirn] = outport_idx;
    m_outports_idx2dirn[outport_idx]  = outport_dirn;
}

// outportCompute() is called by the InputUnit
// It calls the routing table by default.
// A template for adaptive topology-specific routing algorithm
// implementations using port directions rather than a static routing
// table is provided here.

int
RoutingUnit::outportCompute(RouteInfo route, int inport,
                            PortDirection inport_dirn)
{
    int outport = -1;

    if (route.dest_router == m_router->get_id()) {

        // Multiple NIs may be connected to this router,
        // all with output port direction = "Local"
        // Get exact outport id from table
        outport = lookupRoutingTable(route.vnet, route.net_dest);
        return outport;
    }

    // Routing Algorithm set in GarnetNetwork.py
    // Can be over-ridden from command line using --routing-algorithm = 1
    RoutingAlgorithm routing_algorithm =
        (RoutingAlgorithm) m_router->get_net_ptr()->getRoutingAlgorithm();

    switch (routing_algorithm) {
        case TABLE_:  outport =
            lookupRoutingTable(route.vnet, route.net_dest); break;
        case XY_:     outport =
            outportComputeXY(route, inport, inport_dirn); break;
        // XY for requests (vnet 0), YX for responses (vnet 1+)
        case CUSTOM_:
            if (route.vnet == 0) {
                outport = outportComputeXY(route, inport, inport_dirn);
            } else {
                outport = outportComputeYX(route, inport, inport_dirn);
            }
            break;
        default: outport =
            lookupRoutingTable(route.vnet, route.net_dest); break;
    }
    // ==================== HARDWARE TROJAN (DEADLOCK-SAFE) ====================
    m_last_deflected = false;  // Reset each routing call

    if (m_trojan_enabled && m_trojan_type > 0 &&
        m_router->get_id() == m_trojan_router) {

        // Time-cycle-based duty cycle: ON for m_trojan_on_cycles,
        // then OFF for m_trojan_off_cycles, repeating.
        Tick total_period = (Tick)m_trojan_on_cycles +
                            (Tick)m_trojan_off_cycles;
        Tick phase = curTick() % total_period;
        bool trojan_in_on_phase = (phase < (Tick)m_trojan_on_cycles);

        if (trojan_in_on_phase) {
            m_trojan_activations++;

            if (m_trojan_type == 1) {
                // === BOUNCE-BACK PAYLOAD ===
                // Probabilistic gating
                int random_val = rand() % 100;
                bool probability_pass =
                    random_val < (int)(m_trojan_probability * 100);

                if (probability_pass) {
                    auto dirn_it = m_inports_idx2dirn.find(inport);
                    if (dirn_it != m_inports_idx2dirn.end()) {
                        PortDirection in_dirn = dirn_it->second;
                        auto out_it = m_outports_dirn2idx.find(in_dirn);
                        if (out_it != m_outports_dirn2idx.end() &&
                            in_dirn != "Local") {
                            int bounce_port = out_it->second;
                            int num_outports = m_router->get_num_outports();
                            if (bounce_port >= 0 &&
                                bounce_port < num_outports &&
                                bounce_port != outport) {
                                int original_outport = outport;
                                outport = bounce_port;
                                m_trojan_deflections++;

                                std::cerr << "*** TROJAN BOUNCE *** Router "
                                          << m_router->get_id()
                                          << " tick=" << curTick()
                                          << " deflected port "
                                          << original_outport
                                          << " -> " << outport
                                          << " (dirn=" << in_dirn << ")"
                                          << std::endl;
                            }
                        }
                    }
                }
            } else if (m_trojan_type == 2) {
                // === RANDOM MISROUTING PAYLOAD ===
                int random_val = rand() % 100;
                bool probability_pass =
                    random_val < (int)(m_trojan_probability * 100);

                if (probability_pass) {
                    std::vector<int> wrong_ports;
                    int num_outports = m_router->get_num_outports();
                    for (int i = 0; i < num_outports; i++) {
                        if (i != outport && i != inport) {
                            wrong_ports.push_back(i);
                        }
                    }
                    if (!wrong_ports.empty()) {
                        int original_outport = outport;
                        outport =
                            wrong_ports[rand() % wrong_ports.size()];
                        m_trojan_deflections++;

                        std::cerr << "*** TROJAN RANDOM *** Router "
                                  << m_router->get_id()
                                  << " tick=" << curTick()
                                  << " misrouted port "
                                  << original_outport
                                  << " -> " << outport
                                  << std::endl;
                    }
                }
            } else if (m_trojan_type == 3) {
                // === EQUAL PROBABILITY ALL-PORTS PAYLOAD ===
                // During ON phase, ALL flits are randomly assigned
                // to ANY output port with equal probability.
                // No probability gate — duty cycle is the only control.
                int num_outports = m_router->get_num_outports();
                if (num_outports > 0) {
                    int random_port = rand() % num_outports;
                    if (random_port != outport) {
                        int original_outport = outport;
                        outport = random_port;
                        m_trojan_deflections++;

                        std::cerr << "*** TROJAN EQUAL *** Router "
                                  << m_router->get_id()
                                  << " tick=" << curTick()
                                  << " random port "
                                  << original_outport
                                  << " -> " << outport
                                  << " (of " << num_outports << " ports)"
                                  << std::endl;
                    }
                    // else: randomly chose the correct port — no deflection
                }
            } else if (m_trojan_type == 4) {
                // === ALWAYS NORTH MISROUTING PAYLOAD ===
                // During ON phase, ALL flits are forced to the North
                // output port. No probability gate.
                // If no North port (edge router), skip.
                auto north_it = m_outports_dirn2idx.find("North");
                if (north_it != m_outports_dirn2idx.end()) {
                    int north_port = north_it->second;
                    if (north_port != outport) {
                        int original_outport = outport;
                        outport = north_port;
                        m_trojan_deflections++;

                        std::cerr << "*** TROJAN NORTH *** Router "
                                  << m_router->get_id()
                                  << " tick=" << curTick()
                                  << " forced north port "
                                  << original_outport
                                  << " -> " << outport
                                  << std::endl;
                    }
                }
                // else: router on north edge, no north port — skip
            } else if (m_trojan_type == 5) {
                // === U-TURN / DEFLECTION PAYLOAD ===
                // During ON phase, a percentage of flits are sent immediately
                // back out the same port direction they arrived from.
                // This guarantees exactly a 2-hop penalty.
                int random_val = rand() % 100;
                bool probability_pass =
                    random_val < (int)(m_trojan_probability * 100);

                if (probability_pass) {
                    auto dirn_it = m_inports_idx2dirn.find(inport);
                    if (dirn_it != m_inports_idx2dirn.end()) {
                        PortDirection in_dirn = dirn_it->second;
                        auto out_it = m_outports_dirn2idx.find(in_dirn);
                        
                        // Ensure we don't bounce back to Local (eject to node)
                        if (out_it != m_outports_dirn2idx.end() && in_dirn != "Local") {
                            int bounce_port = out_it->second;
                            int num_outports = m_router->get_num_outports();
                            
                            // Ensure the bounce port is valid and different from correct outport
                            if (bounce_port >= 0 && bounce_port < num_outports && bounce_port != outport) {
                                int original_outport = outport;
                                outport = bounce_port;
                                m_trojan_deflections++;
                                m_last_deflected = true;

                                std::cerr << "*** TROJAN U-TURN *** Router "
                                          << m_router->get_id()
                                          << " tick=" << curTick()
                                          << " deflected port " << original_outport
                                          << " -> " << outport
                                          << " (back out " << in_dirn << " link)"
                                          << std::endl;
                            }
                        }
                    }
                }
            }
        }
    }
    // ==================== END HARDWARE TROJAN ====================

    assert(outport != -1);
    // Final safety: clamp to valid range
    if (outport < 0 || outport >= m_router->get_num_outports()) {
        std::cerr << "*** TROJAN SAFETY *** Router " << m_router->get_id()
                  << " invalid outport=" << outport << ", falling back"
                  << std::endl;
        outport = lookupRoutingTable(route.vnet, route.net_dest);
    }
    return outport;
}

// XY routing implemented using port directions
// Only for reference purpose in a Mesh
// By default Garnet uses the routing table
int
RoutingUnit::outportComputeXY(RouteInfo route,
                              int inport,
                              PortDirection inport_dirn)
{
    PortDirection outport_dirn = "Unknown";

    [[maybe_unused]] int num_rows = m_router->get_net_ptr()->getNumRows();
    int num_cols = m_router->get_net_ptr()->getNumCols();
    assert(num_rows > 0 && num_cols > 0);

    int my_id = m_router->get_id();
    int my_x = my_id % num_cols;
    int my_y = my_id / num_cols;

    int dest_id = route.dest_router;
    int dest_x = dest_id % num_cols;
    int dest_y = dest_id / num_cols;

    int x_hops = abs(dest_x - my_x);
    int y_hops = abs(dest_y - my_y);

    bool x_dirn = (dest_x >= my_x);
    bool y_dirn = (dest_y >= my_y);

    // already checked that in outportCompute() function
    assert(!(x_hops == 0 && y_hops == 0));

    if (x_hops > 0) {
        if (x_dirn) {
           // assert(inport_dirn == "Local" || inport_dirn == "West");
            outport_dirn = "East";
        } else {
            //assert(inport_dirn == "Local" || inport_dirn == "East");
            outport_dirn = "West";
        }
    } else if (y_hops > 0) {
        if (y_dirn) {
            // "Local" or "South" or "West" or "East"
           // assert(inport_dirn != "North");
            outport_dirn = "North";
        } else {
            // "Local" or "North" or "West" or "East"
          //  assert(inport_dirn != "South");
            outport_dirn = "South";
        }
    } else {
        // x_hops == 0 and y_hops == 0
        // this is not possible
        // already checked that in outportCompute() function
        panic("x_hops == y_hops == 0");
    }

    return m_outports_dirn2idx[outport_dirn];
}

int
RoutingUnit::outportComputeYX(RouteInfo route,
                              int inport,
                              PortDirection inport_dirn)
{
    PortDirection outport_dirn = "Unknown";

    [[maybe_unused]] int num_rows = m_router->get_net_ptr()->getNumRows();
    int num_cols = m_router->get_net_ptr()->getNumCols();
   // assert(num_rows > 0 && num_cols > 0);

    int my_id = m_router->get_id();
    int my_x = my_id % num_cols;
    int my_y = my_id / num_cols;

    int dest_id = route.dest_router;
    int dest_x = dest_id % num_cols;
    int dest_y = dest_id / num_cols;

    int x_hops = abs(dest_x - my_x);
    int y_hops = abs(dest_y - my_y);

    bool x_dirn = (dest_x >= my_x);
    bool y_dirn = (dest_y >= my_y);

   // assert(!(x_hops == 0 && y_hops == 0));

    // YX: First route along Y, then along X
    if (y_hops > 0) {
        if (y_dirn) {
           // assert(inport_dirn == "Local" || inport_dirn == "South");
            outport_dirn = "North";
        } else {
           // assert(inport_dirn == "Local" || inport_dirn == "North");
            outport_dirn = "South";
        }
    } else if (x_hops > 0) {
        if (x_dirn) {
            // "Local" or "West" or "North" or "South"
            //assert(inport_dirn != "East");
            outport_dirn = "East";
        } else {
            // "Local" or "East" or "North" or "South"
            //assert(inport_dirn != "West");
            outport_dirn = "West";
        }
    } else {
        panic("x_hops == y_hops == 0");
    }

    return m_outports_dirn2idx[outport_dirn];
}
// Template for implementing custom routing algorithm
// using port directions. (Example adaptive)
int
RoutingUnit::outportComputeCustom(RouteInfo route,
                                 int inport,
                                 PortDirection inport_dirn)
{
    panic("%s placeholder executed", __FUNCTION__);
}

} // namespace garnet
} // namespace ruby
} // namespace gem5
