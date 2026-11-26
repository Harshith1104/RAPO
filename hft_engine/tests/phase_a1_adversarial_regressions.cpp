// Standalone adversarial regression checks for the C++20 Phase A1 engine.
// Intentional behavior: the vulnerable original code prints three FAILs and exits 1.
// After patching, compile and run again; all three checks should PASS.
#include "exchange/exchange.hpp"
#include <iostream>
using namespace hft;
int main() {
  int failures=0;
  auto check=[&](bool ok, const char* name){std::cout << (ok ? "PASS: " : "FAIL: ") << name << '\n'; if (!ok) ++failures;};
  {
    SimulatedExchange ex; ex.add_instrument({1,"X",1,1});
    RiskLimits lim{100,100,100000,100,true};
    ex.add_participant(1,1000,lim); ex.add_participant(2,1000,lim);
    auto one=ex.submit({1,1,1,Side::Buy,OrderType::Limit,100,8,1});
    auto unauthorized=ex.replace(1,2,100,8,2);
    auto two=ex.submit({2,1,1,Side::Buy,OrderType::Limit,100,3,3});
    check(one.accepted && !unauthorized.accepted && !two.accepted,
          "Unauthorized replace cannot erase cash reservation");
  }
  {
    SimulatedExchange ex; ex.add_instrument({1,"Y",1,1});
    RiskLimits lim{10,10,1000000,10,false};
    ex.add_participant(1,100000,lim);
    auto b1=ex.submit({1,1,1,Side::Buy,OrderType::Limit,90,10,1});
    auto s1=ex.submit({2,1,1,Side::Sell,OrderType::Limit,110,10,2});
    auto b2=ex.submit({3,1,1,Side::Buy,OrderType::Limit,80,10,3});
    check(b1.accepted && s1.accepted && !b2.accepted,
          "Opposite resting orders cannot conceal maximum possible long inventory");
  }
  {
    SimulatedExchange ex; ex.add_instrument({1,"Z",1,1});
    RiskLimits lim{10,10,1000000,10,true};
    ex.add_participant(1,1000,lim,{0,1000}); ex.add_participant(2,1000,lim);
    auto ask=ex.submit({1,1,2,Side::Sell,OrderType::Limit,1000,1,1});
    auto buyer=ex.submit({2,1,1,Side::Buy,OrderType::Market,0,1,2});
    check(ask.accepted && ex.account(1).cash()>=0 && (!buyer.accepted || buyer.trades.empty()),
          "Cash-constrained market buy must reserve fees and never overdraw");
  }
  std::cout << "Adversarial checks failed: " << failures << "/3\n";
  return failures ? 1 : 0;
}
