# How to audit this work
## Ten-minute review
1. Read pages 2 and 3 of the report. From 2,183 observations, the 24-hour lookback excludes the first 24 and the clock gap excludes another 21 observed rows. That leaves 2,138. Of these, 720 supply the initial training window, 696 are February scoring labels, and 722 are March scoring labels.
2. Run python3 tests/audit.py from the extracted project. It uses only Python's standard library. It checks all 11,344 saved predictions and all 40 model-fold metric triples against the development meter labels. The calculator also checks clock-based persistence and recovers the selection from February errors.
3. Open evidence/fold_scores.csv. Find the March rows for Persistence, Tree / calendar and Tree / history. Their MAEs are 38.0935, 36.1530 and 35.7680 kW. The evidence/summary.json selection field holds pooled February scores. The calendar tree earned the February choice. Selecting the history tree after viewing March answers a different question.
4. On report page 4, explain why one OLS equation may still be useful when the errors have a heavy upper tail. Inspect the residual-versus-fitted and Q–Q plots. Across four February fits the history OLS lag-one slope ranged from 0.569 to 0.586. Its January–February refit is 0.579. In that equation a 10 kW increase at lag 1 corresponds to about 5.79 kW higher prediction, holding other lags fixed.
5. In the workbench choose History and calendar comparison. After the result appears, open the residual diagnostics and reload. The same run ID should remain available. Try Demand history only. It produces five configurations rather than eight. The Java service enforces the date boundary before invoking Python.
## Coverage against the supplied AAT
| Requirement | Review location |
|---|---|
| Problem, objectives, dataset and SDG | Report pp. 1–2 and 6, data/PROVENANCE.md |
| Descriptive statistics, plots and correlations | Report p. 2, evidence/descriptive.csv and correlations.csv |
| Simple and multiple OLS, coefficient interpretation | Report pp. 3–4, evidence/coefficients.csv |
| Linearity, error distribution, variance, independence, collinearity | Report p. 4, training_residuals.csv, summary.json and diagnostic figure |
| Estimator stability | Four forward February folds, per-fold slopes and score tables, report pp. 3–4 |
| Feature selection, regularization, ML | Report p. 3, engine/study.py, evidence/feature_selection.csv |
| Performance, comparison and model selection | Report p. 5, predictions.csv, fold_scores.csv, tests/audit.py |
| Application, SDG justification, report, presentation and supporting code | Report p. 6, editable presentation, notebook and three implementation directories |
| Additional Java and full-stack objective | Spring Boot + real PostgreSQL + React/TypeScript + Python, live checks below |
## Executed checks
- Matched the complete publisher file to its MD5. Verified the packaged extract's SHA-256. Hashed the whole public file, parsed only the permitted development extract for analysis.
- Refit independently via the Python notebook cells, standalone engine and Java-launched worker. Result stored by PostgreSQL after browser submission matched the direct full comparison summary.
- Independently recomputed target eligibility, common masks, actual readings, persistence, MAE, RMSE, R² and February selection from exported records. Timing test perturbs future readings and verifies that earlier features, training feature selection and Ridge alpha stay fixed.
- Built the frontend with TypeScript and Vite. Compiled the Java 21 Spring Boot JAR with Maven and ran it against PostgreSQL 16.4. The real HTTP service accepted valid configurations, rejected excluded dates and unknown modes, returned 404 for absent runs, reused duplicate submissions and rejected conflicting reuse of a run ID.
- A real Chromium session clicked Run comparison, displayed all eight configurations, verified the selected result and diagnostic rows, reloaded it and checked a 390-pixel viewport for horizontal overflow. No JavaScript page error was recorded.
- Restarted the Java application and compared the PostgreSQL run history before and after. Retrieved the latest completed result and compared every JSON field with the standalone output. See evidence/acceptance.txt.
- Rendered the six-page PDF and the eight-slide editable deck. The notebook cells executed in order. The Mac Docker Desktop bootstrap requires a local smoke test. The packaged application was tested against native PostgreSQL on Linux.
## Research decisions and open items
The AAT uses a small, documented lag set, forward validation and a depth-four tree. It adds a new comparison to the existing project. The historical C0 ridge has a different feature contract and a previously reported March MAE of 32.724 kW. Only the previous-hour baseline was cross-checked against the published project summaries in this run.
A useful next mini-project experiment is a development-only comparison with the original C0 feature builder loaded from the research checkout, exporting predictions on identical timestamps and comparing errors per time block. This would show whether a model-class difference persists under the same information. Passing these checks does not establish causation, verified fault recall, savings or KMF transfer.
The faculty cover still needs registered student/section details, signature and valuation. Shared statistical evidence and the run schema are suitable for consideration by Schlanke KI after a real use case is identified.
