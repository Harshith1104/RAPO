# Offline research strategy architecture

Existing artifacts → exact input/public-manifest verification → dated strategy adapters → new deterministic JSON bundle → GET-only FastAPI → QuantLab React research entry.

`core.py` replays serialized Ridge arithmetic,uses existing `daily_mu`,`allocate`,`Constraints`,`target_turnover` and covariance validation,and projects stored HMM and RAMA-X evidence.`build.py` generates33 deterministic dated snapshots without training or performance backtesting.`strategy_manifest.json` binds every source byte,including the OFF controls/registry/genuine-ledger fingerprint supporting the displayed baseline state.If any bound artifact/control changes,the API returns503/NOT_ESTIMABLE rather than stale claims or replacement data.

The shared schema includes strategy ID,evaluation/information dates,comparison family,provenance/status,universe,weights/cash,expected risk,covariance when retained,target distance/concentration,cost arithmetic,selection reasons and unavailable-performance objects.S1-S3 share the Rank risk pool/date and constraints.S2/S3 share Ridge-calibrated means;only covariance changes.S4 uses its own stored40-name residual-target family and latest preceding actual archive date.Full cross-family performance comparison is explicitly unavailable.

The read-only factory in `paper_trading/strategy_demo_api.py` does not import/create an account engine,provider settings,recorder or scheduler.It serves only GET routes and static research assets;mutating methods are refused.No credentials are loaded.New HTML/TSX/Vite configuration reuses existing QuantLab Brand,GlassPanel,StatusBadge,icons,fonts and styles while leaving sealed application entries/API sources and their distribution unchanged.The optional dev Vite configuration is separate;the prepared demo needs only the single read-only server.

All additions are listed in `CHANGED_FILES.json`.Builds and test/browser receipts stay under this output directory.No existing implementation,model,protocol,registration or old report was edited.
