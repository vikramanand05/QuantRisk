# Execution and storage boundaries

QuantRisk runs three independent studies in one repository. All commands use the checkout as the working directory. Python reads raw bytes through quantrisk.data.download, validates them in prepare and writes typed Parquet panels. The UCI study reads only uci.parquet. The econometric study reads only us.parquet. The annual simulator reads a generated book. Its scenario adapter reads the supervisory paths, with baseline-relative shocks.

* src/quantrisk owns calculations, data, calibration, optimization and exports. Every calculation can be run without starting a web server.
* cpp owns the native Eigen library, OpenMP loops, binding and GoogleTest cases. Its only inputs are numerical vectors and scalar controls. Thresholds are computed in SciPy, avoiding two inverse-normal implementations.
* apps/api queues immutable experiment specifications and returns IDs. Each worker uses its own DB transactions and artifact directory. Job result JSON and state survive a normal restart. Files and database must be backed up together.
* apps/dashboard reads the reference results directly and recomputes experiments on form submission. It requires no running API. It caches by the simulation arguments. The API's separate experiments are available through their own IDs.
* reports preserves aggregate measurement snapshots. artifacts contains local, regenerable working files. The dashboard exports only aggregate research summaries.

## Operational assumptions

Default local storage uses SQLAlchemy and SQLite. PostgreSQL requires Alembic before startup. The bounded in-process executor is designed for one API process. A crash can strand queued or running records. Resubmit those jobs after checking logs. Use a durable external queue, process isolation, per-user authorization, storage quotas and retention controls before any shared deployment.

Never load untrusted joblib files. There is no artifact upload route. IDs are generated server-side, request models forbid extra fields, simulation controls are bounded, and deployment examples publish loopback ports only. Keep secrets outside Git. Metadata logging excludes request payloads.
