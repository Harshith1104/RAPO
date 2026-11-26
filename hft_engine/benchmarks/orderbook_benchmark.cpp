#include "orderbook/order_book.hpp"
#include <algorithm>
#include <chrono>
#include <iostream>
#include <fstream>
#include <sstream>
#include <numeric>
#include <random>
#include <vector>

using namespace hft;

static std::string peak_memory_kib() {
    std::ifstream status("/proc/self/status"); std::string line;
    while(std::getline(status,line)) if(line.rfind("VmHWM:",0)==0) {
        std::istringstream values(line); std::string key,value,unit; values>>key>>value>>unit;
        return value;
    }
    return "unavailable";
}

int main(int argc,char** argv) {
    const std::size_t count=argc>1?static_cast<std::size_t>(std::stoull(argv[1])):200'000;
    std::vector<OrderRequest> requests; requests.reserve(count);
    std::mt19937_64 rng(42); std::uniform_int_distribution<int> offset(-20,20);
    for (std::size_t i=0;i<count;++i) {
        const Side side=i%2?Side::Buy:Side::Sell;
        const Price price=10'000+(side==Side::Buy?-25:25)+offset(rng);
        requests.push_back({i+1,1,static_cast<ParticipantId>(i%100+1),side,
                            OrderType::Limit,price,1,i+1});
    }
    OrderBook book(1); std::vector<double> latency; latency.reserve(count);
    const auto total_start=std::chrono::steady_clock::now();
    for (std::size_t i=0;i<count;++i) {
        const auto start=std::chrono::steady_clock::now();
        book.submit(requests[i],i+1);
        const auto end=std::chrono::steady_clock::now();
        latency.push_back(std::chrono::duration<double,std::nano>(end-start).count());
    }
    const auto total_end=std::chrono::steady_clock::now();
    std::sort(latency.begin(),latency.end());
    const double seconds=std::chrono::duration<double>(total_end-total_start).count();
    auto percentile=[&](double p){return latency[static_cast<std::size_t>(p*(latency.size()-1))];};
    const double mean=std::accumulate(latency.begin(),latency.end(),0.0)/latency.size();
    OrderBook match_book(2); std::uint64_t trade_count=0; Sequence sequence=1;
    const std::size_t pairs=count/2;
    const auto match_start=std::chrono::steady_clock::now();
    for(std::size_t i=0;i<pairs;++i) {
        match_book.submit({count+2*i+1,2,1,Side::Sell,OrderType::Limit,10'000,1,i+1},sequence++);
        auto result=match_book.submit({count+2*i+2,2,2,Side::Buy,OrderType::Market,0,1,i+1},sequence++);
        trade_count+=result.trades.size();
    }
    const double match_seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-match_start).count();
    std::cout << "workload_orders="<<count<<'\n'
              << "orders_per_second="<<count/seconds<<'\n'
              << "mean_ns="<<mean<<'\n'<<"p50_ns="<<percentile(.50)<<'\n'
              << "p95_ns="<<percentile(.95)<<'\n'<<"p99_ns="<<percentile(.99)<<'\n'
              << "matching_trades="<<trade_count<<'\n'
              << "matching_trades_per_second="<<trade_count/match_seconds<<'\n'
              << "peak_resident_kib="<<peak_memory_kib()<<'\n'
              << "note=local software processing latency; not exchange round-trip latency\n";
}
