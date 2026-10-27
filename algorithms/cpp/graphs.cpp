/**
 * EvoCode AI - High-Performance C++ Baseline Algorithms
 * Graph shortest path: Dijkstra implementation using std::priority_queue.
 */

#include <iostream>
#include <vector>
#include <queue>
#include <limits>
#include <chrono>

namespace evocode {

struct Edge {
    int to;
    double weight;
};

std::vector<double> dijkstra(int n, int start, const std::vector<std::vector<Edge>>& adj) {
    std::vector<double> dist(n, std::numeric_limits<double>::infinity());
    dist[start] = 0.0;

    // min-heap pair: (distance, node)
    std::priority_queue<std::pair<double, int>,
                        std::vector<std::pair<double, int>>,
                        std::greater<std::pair<double, int>>> pq;
    pq.push({0.0, start});

    while (!pq.empty()) {
        auto [d, u] = pq.top();
        pq.pop();

        if (d > dist[u]) continue;

        for (const auto& edge : adj[u]) {
            if (dist[u] + edge.weight < dist[edge.to]) {
                dist[edge.to] = dist[u] + edge.weight;
                pq.push({dist[edge.to], edge.to});
            }
        }
    }

    return dist;
}

} // namespace evocode

int main() {
    int n = 1000;
    std::vector<std::vector<evocode::Edge>> adj(n);

    // Create a chain with random cross-edges
    for (int i = 0; i < n - 1; ++i) {
        adj[i].push_back({i + 1, 1.0});
        if (i + 5 < n) {
            adj[i].push_back({i + 5, 2.5});
        }
    }

    auto start = std::chrono::high_resolution_clock::now();
    auto dists = evocode::dijkstra(n, 0, adj);
    auto end = std::chrono::high_resolution_clock::now();

    double ms = std::chrono::duration<double, std::milli>(end - start).count();
    std::cout << "{\"nodes\": " << n << ", \"dest_dist\": " << dists[n - 1] << ", \"elapsed_ms\": " << ms << "}" << std::endl;

    return 0;
}
