cmake_minimum_required(VERSION 3.20)
project(hft_engine VERSION 0.1.0 LANGUAGES CXX)

find_package(ZLIB REQUIRED)
find_package(OpenSSL REQUIRED COMPONENTS Crypto)

option(HFT_ENABLE_SANITIZERS "Enable Address/UndefinedBehavior sanitizers" OFF)
option(HFT_BUILD_BENCHMARKS "Build standalone benchmark" ON)

add_library(hft_engine
    src/orderbook/order_book.cpp
    src/accounting/account.cpp
    src/risk/risk_manager.cpp
    src/exchange/exchange.cpp
    src/market_data/nse_parser.cpp
    src/market_data/file_integrity.cpp
    src/historical/historical_book.cpp
    src/historical/replay.cpp
    src/dataset/catalogue.cpp
    src/execution/historical_execution.cpp
    src/microstructure/analytics.cpp
    src/research/microstructure_signals.cpp
    src/strategies/market_maker.cpp
    src/strategies/historical_market_maker.cpp)
target_include_directories(hft_engine PUBLIC include)
target_link_libraries(hft_engine PUBLIC ZLIB::ZLIB OpenSSL::Crypto)
target_compile_features(hft_engine PUBLIC cxx_std_20)
# __int128 is intentionally used as a GCC/Clang checked-arithmetic
# intermediate on Arch Linux; avoid -Wpedantic noise for that extension.
target_compile_options(hft_engine PRIVATE -Wall -Wextra -Wconversion -Wshadow)

if(HFT_ENABLE_SANITIZERS)
  target_compile_options(hft_engine PUBLIC -fsanitize=address,undefined -fno-omit-frame-pointer)
  target_link_options(hft_engine PUBLIC -fsanitize=address,undefined)
endif()

add_executable(demo_exchange apps/demo_exchange.cpp)
target_link_libraries(demo_exchange PRIVATE hft_engine)

add_executable(nse_historical_replay apps/nse_historical_replay.cpp)
target_link_libraries(nse_historical_replay PRIVATE hft_engine)

add_executable(nse_a3_execution_replay apps/nse_a3_execution_replay.cpp)
target_link_libraries(nse_a3_execution_replay PRIVATE hft_engine)

add_executable(nse_dataset_catalogue apps/nse_dataset_catalogue.cpp)
target_link_libraries(nse_dataset_catalogue PRIVATE hft_engine)

enable_testing()
add_executable(hft_tests tests/test_main.cpp)
target_link_libraries(hft_tests PRIVATE hft_engine)
add_test(NAME hft_tests COMMAND hft_tests)

add_executable(phase_a1_adversarial_regressions tests/phase_a1_adversarial_regressions.cpp)
target_link_libraries(phase_a1_adversarial_regressions PRIVATE hft_engine)
add_test(NAME phase_a1_adversarial_regressions COMMAND phase_a1_adversarial_regressions)

add_executable(nse_a2_tests tests/test_nse_a2.cpp)
target_link_libraries(nse_a2_tests PRIVATE hft_engine)
add_test(NAME nse_a2_tests COMMAND nse_a2_tests)

add_executable(nse_a3_1_tests tests/test_nse_a3_1.cpp)
target_link_libraries(nse_a3_1_tests PRIVATE hft_engine)
add_test(NAME nse_a3_1_tests COMMAND nse_a3_1_tests)

add_executable(nse_a3_2_tests tests/test_nse_a3_2.cpp)
target_link_libraries(nse_a3_2_tests PRIVATE hft_engine)
add_test(NAME nse_a3_2_tests COMMAND nse_a3_2_tests)

if(HFT_BUILD_BENCHMARKS)
  add_executable(orderbook_benchmark benchmarks/orderbook_benchmark.cpp)
  target_link_libraries(orderbook_benchmark PRIVATE hft_engine)
endif()

