# Notebook workflow

The reproducible analysis is currently implemented in `../run_analysis.py` so it can be run in one step.
You can create Jupyter notebooks for explaining the same stages:
1. 01_data_exploration.ipynb – inspect columns, missing values, statuses, cities and timestamp sources.
2. 02_data_cleaning.ipynb – document deduplication, city standardisation, IST conversion, test/refund handling.
3. 03_business_analysis.ipynb – answer Q1–Q11 and build unit economics.
4. 04_experiment_analysis.ipynb – randomisation balance, treatment effects, confidence intervals and weekly novelty analysis.

To open Jupyter from VS Code terminal: `jupyter notebook`.
