import warnings

warnings.filterwarnings("ignore")


# ============================================================
# DATA
# ============================================================

from src.data_loader import download_prices


# ============================================================
# FEATURES
# ============================================================

from src.features import prepare_features


# ============================================================
# HMM
# ============================================================

from src.hmm_model import (
    train_hmm,
    get_state_statistics,
    label_2_state_model,
    label_3_state_model,
    print_hmm_report
)


# ============================================================
# PORTFOLIO ALLOCATION
# ============================================================

from src.allocation import (
    build_2_state_weights,
    build_3_state_weights
)


# ============================================================
# BACKTESTING
# ============================================================

from src.backtest import (
    backtest_strategy,
    benchmark_returns
)


# ============================================================
# MODEL SELECTION / PERFORMANCE
# ============================================================

from src.model_selection import (
    build_metrics_table,
    add_model_selection_score,
    print_best_model
)


# ============================================================
# VISUALIZATION
# ============================================================

from src.visualization import (
    plot_regime_probabilities,
    plot_weights,
    plot_strategy_comparison
)


# ============================================================
# MAIN
# ============================================================

def main():

    print("\n")
    print("=" * 90)
    print("REGIME-ADAPTIVE PORTFOLIO OPTIMIZATION")
    print("HMM + MEAN-VARIANCE OPTIMIZATION")
    print("=" * 90)

    print("\nStarting BTP system...")


    # ========================================================
    # 1. DOWNLOAD MARKET DATA
    # ========================================================

    print("\n" + "=" * 90)
    print("STEP 1: DOWNLOADING MARKET DATA")
    print("=" * 90)

    prices = download_prices()


    # ========================================================
    # 2. FEATURE ENGINEERING
    # ========================================================

    print("\n" + "=" * 90)
    print("STEP 2: FEATURE ENGINEERING")
    print("=" * 90)

    features, asset_returns = prepare_features(prices)

    print("\nFeature preparation completed.")
    print("Feature rows:", len(features))
    print("Feature columns:", list(features.columns))

    print("\nAsset return rows:", len(asset_returns))


    # ========================================================
    # SAFETY CHECK
    # ========================================================

    if features.empty:

        raise ValueError(
            "Feature dataset is empty. "
            "HMM cannot be trained."
        )

    if asset_returns.empty:

        raise ValueError(
            "Asset return dataset is empty. "
            "Portfolio optimization cannot be performed."
        )


    # ========================================================
    # 3. TWO-STATE HMM
    # ========================================================

    print("\n" + "=" * 90)
    print("STEP 3: TRAINING 2-STATE HMM")
    print("=" * 90)

    print("\nRegimes:")
    print("State 1 → Bull")
    print("State 2 → Bear")


    model_2, result_2 = train_hmm(
        features,
        n_states=2
    )


    # --------------------------------------------------------
    # State statistics
    # --------------------------------------------------------

    summary_2 = get_state_statistics(
        result_2
    )


    # --------------------------------------------------------
    # Label states
    # --------------------------------------------------------

    labels_2 = label_2_state_model(
        summary_2
    )


    # --------------------------------------------------------
    # Print HMM report
    # --------------------------------------------------------

    print_hmm_report(
        "2-State Gaussian HMM: Bull vs Bear",
        model_2,
        result_2,
        labels_2
    )


    # ========================================================
    # 4. 2-STATE MARKOWITZ ALLOCATION
    # ========================================================

    print("\n" + "=" * 90)
    print("STEP 4: 2-STATE MEAN-VARIANCE OPTIMIZATION")
    print("=" * 90)

    print(
        "\nHistorical observations from each regime "
        "are used to estimate:"
    )

    print("• Expected returns")
    print("• Covariance matrix")
    print("• Regime-specific optimal portfolio")


    weights_2 = build_2_state_weights(
        result_2,
        labels_2,
        asset_returns
    )


    print("\n2-State dynamic portfolio weights:")
    print(weights_2.head())


    # ========================================================
    # 5. 2-STATE BACKTEST
    # ========================================================

    print("\n" + "=" * 90)
    print("STEP 5: 2-STATE BACKTEST")
    print("=" * 90)

    returns_2, cumulative_2, turnover_2 = (
        backtest_strategy(
            asset_returns,
            weights_2
        )
    )


    print("\n2-State backtest completed.")
    print(
        "Final cumulative value:",
        round(cumulative_2.iloc[-1], 4)
    )


    # ========================================================
    # 6. THREE-STATE HMM
    # ========================================================

    print("\n" + "=" * 90)
    print("STEP 6: TRAINING 3-STATE HMM")
    print("=" * 90)

    print("\nRegimes:")
    print("State 1 → Bull")
    print("State 2 → Bear")
    print("State 3 → Crisis")


    model_3, result_3 = train_hmm(
        features,
        n_states=3
    )


    # --------------------------------------------------------
    # State statistics
    # --------------------------------------------------------

    summary_3 = get_state_statistics(
        result_3
    )


    # --------------------------------------------------------
    # Label states
    # --------------------------------------------------------

    labels_3 = label_3_state_model(
        summary_3
    )


    # --------------------------------------------------------
    # Print HMM report
    # --------------------------------------------------------

    print_hmm_report(
        "3-State Gaussian HMM: Bull vs Bear vs Crisis",
        model_3,
        result_3,
        labels_3
    )


    # ========================================================
    # 7. 3-STATE MARKOWITZ ALLOCATION
    # ========================================================

    print("\n" + "=" * 90)
    print("STEP 7: 3-STATE MEAN-VARIANCE OPTIMIZATION")
    print("=" * 90)

    print(
        "\nHistorical observations from Bull, Bear "
        "and Crisis regimes are used to estimate:"
    )

    print("• Expected returns")
    print("• Covariance matrix")
    print("• Regime-specific optimal portfolios")


    weights_3 = build_3_state_weights(
        result_3,
        labels_3,
        asset_returns
    )


    print("\n3-State dynamic portfolio weights:")
    print(weights_3.head())


    # ========================================================
    # 8. 3-STATE BACKTEST
    # ========================================================

    print("\n" + "=" * 90)
    print("STEP 8: 3-STATE BACKTEST")
    print("=" * 90)

    returns_3, cumulative_3, turnover_3 = (
        backtest_strategy(
            asset_returns,
            weights_3
        )
    )


    print("\n3-State backtest completed.")

    print(
        "Final cumulative value:",
        round(cumulative_3.iloc[-1], 4)
    )


    # ========================================================
    # 9. BENCHMARKS
    # ========================================================

    print("\n" + "=" * 90)
    print("STEP 9: BENCHMARK CALCULATION")
    print("=" * 90)

    print("\nBenchmarks:")
    print("• NIFTY Buy & Hold")
    print("• GOLD Buy & Hold")
    print("• Static 50-50 Portfolio")


    (
        benchmarks,
        static_returns,
        nifty_returns,
        gold_returns
    ) = benchmark_returns(
        asset_returns
    )


    # ========================================================
    # 10. ALIGN ALL RESULTS
    # ========================================================

    common_index = (
        cumulative_2.index
        .intersection(
            cumulative_3.index
        )
        .intersection(
            benchmarks.index
        )
    )


    # ========================================================
    # 11. CREATE RESULTS DICTIONARY
    # ========================================================

    results = {

        "2-State Confidence HMM": {

            "returns":
                returns_2.loc[
                    returns_2.index.intersection(
                        common_index
                    )
                ],

            "cumulative":
                cumulative_2.loc[
                    cumulative_2.index.intersection(
                        common_index
                    )
                ],

            "turnover":
                turnover_2.loc[
                    turnover_2.index.intersection(
                        common_index
                    )
                ]
        },


        "3-State Confidence HMM": {

            "returns":
                returns_3.loc[
                    returns_3.index.intersection(
                        common_index
                    )
                ],

            "cumulative":
                cumulative_3.loc[
                    cumulative_3.index.intersection(
                        common_index
                    )
                ],

            "turnover":
                turnover_3.loc[
                    turnover_3.index.intersection(
                        common_index
                    )
                ]
        },


        "Static 50-50": {

            "returns":
                static_returns.loc[
                    static_returns.index.intersection(
                        common_index
                    )
                ],

            "cumulative":
                benchmarks.loc[
                    common_index,
                    "Static 50-50"
                ]
        },


        "NIFTY Buy & Hold": {

            "returns":
                nifty_returns.loc[
                    nifty_returns.index.intersection(
                        common_index
                    )
                ],

            "cumulative":
                benchmarks.loc[
                    common_index,
                    "NIFTY Buy & Hold"
                ]
        },


        "GOLD Buy & Hold": {

            "returns":
                gold_returns.loc[
                    gold_returns.index.intersection(
                        common_index
                    )
                ],

            "cumulative":
                benchmarks.loc[
                    common_index,
                    "GOLD Buy & Hold"
                ]
        }
    }


    # ========================================================
    # 12. PERFORMANCE METRICS
    # ========================================================

    print("\n" + "=" * 90)
    print("STEP 10: PERFORMANCE EVALUATION")
    print("=" * 90)


    metrics = build_metrics_table(
        results
    )


    scored_metrics = add_model_selection_score(
        metrics
    )


    # ========================================================
    # 13. DISPLAY METRICS
    # ========================================================

    print("\n" + "=" * 90)
    print("PERFORMANCE METRICS")
    print("=" * 90)


    display_metrics = scored_metrics.copy()


    if "Annual Return" in display_metrics.columns:

        display_metrics[
            "Annual Return"
        ] = (
            display_metrics[
                "Annual Return"
            ] * 100
        ).round(2)


    if "Annual Volatility" in display_metrics.columns:

        display_metrics[
            "Annual Volatility"
        ] = (
            display_metrics[
                "Annual Volatility"
            ] * 100
        ).round(2)


    if "Sharpe Ratio" in display_metrics.columns:

        display_metrics[
            "Sharpe Ratio"
        ] = display_metrics[
            "Sharpe Ratio"
        ].round(3)


    if "Max Drawdown" in display_metrics.columns:

        display_metrics[
            "Max Drawdown"
        ] = (
            display_metrics[
                "Max Drawdown"
            ] * 100
        ).round(2)


    if "Annual Turnover" in display_metrics.columns:

        display_metrics[
            "Annual Turnover"
        ] = display_metrics[
            "Annual Turnover"
        ].round(3)


    if "Score" in display_metrics.columns:

        display_metrics[
            "Score"
        ] = display_metrics[
            "Score"
        ].round(4)


    print(
        display_metrics.to_string(
            index=False
        )
    )


    # ========================================================
    # 14. BEST MODEL
    # ========================================================

    print("\n" + "=" * 90)
    print("MODEL SELECTION")
    print("=" * 90)


    print_best_model(
        scored_metrics
    )


    # ========================================================
    # 15. SAVE RESULTS
    # ========================================================

    print("\n" + "=" * 90)
    print("SAVING OUTPUTS")
    print("=" * 90)


    scored_metrics.to_csv(
        "outputs/performance_metrics.csv",
        index=False
    )


    weights_2.to_csv(
        "outputs/weights_2_state.csv"
    )


    weights_3.to_csv(
        "outputs/weights_3_state.csv"
    )


    # ========================================================
    # 16. VISUALIZATION
    # ========================================================

    print("\n" + "=" * 90)
    print("GENERATING VISUALIZATIONS")
    print("=" * 90)


    # --------------------------------------------------------
    # 2-State probabilities
    # --------------------------------------------------------

    plot_regime_probabilities(
        result_2,
        labels_2,
        "2-State HMM Regime Probabilities",
        "2_state_probabilities.png"
    )


    # --------------------------------------------------------
    # 3-State probabilities
    # --------------------------------------------------------

    plot_regime_probabilities(
        result_3,
        labels_3,
        "3-State HMM Regime Probabilities",
        "3_state_probabilities.png"
    )


    # --------------------------------------------------------
    # 2-State weights
    # --------------------------------------------------------

    plot_weights(
        weights_2,
        "Confidence-Aware Markowitz Portfolio Weights: 2-State HMM",
        "2_state_weights.png"
    )


    # --------------------------------------------------------
    # 3-State weights
    # --------------------------------------------------------

    plot_weights(
        weights_3,
        "Confidence-Aware Markowitz Portfolio Weights: 3-State HMM",
        "3_state_weights.png"
    )


    # --------------------------------------------------------
    # Strategy comparison
    # --------------------------------------------------------

    plot_strategy_comparison(
        cumulative_2,
        cumulative_3,
        benchmarks,
        "strategy_comparison.png"
    )


    # ========================================================
    # 17. FINAL MESSAGE
    # ========================================================

    print("\n" + "=" * 90)
    print("BTP EXECUTION COMPLETED")
    print("=" * 90)

    print("\nOutputs saved inside:")
    print("outputs/")

    print("\nGenerated files include:")

    print("• performance_metrics.csv")
    print("• weights_2_state.csv")
    print("• weights_3_state.csv")
    print("• 2_state_probabilities.png")
    print("• 3_state_probabilities.png")
    print("• 2_state_weights.png")
    print("• 3_state_weights.png")
    print("• strategy_comparison.png")

    print("\nFinal pipeline:")
    print(
        "HMM → Regime Probabilities → "
        "Mean-Variance Optimization → "
        "Confidence Allocation → "
        "No-Trade Band → "
        "Transaction Costs → Backtesting"
    )

    print("\nDone!")


# ============================================================
# RUN PROGRAM
# ============================================================

if __name__ == "__main__":
    main()