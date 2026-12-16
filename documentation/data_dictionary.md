# Data dictionary workflow

Run `python profile_dataset.py` to create a measured inventory and column dictionary from every local CSV. Do not fill row counts or schema fields from online examples. The output records filename, column, inferred pandas dtype, missing count/percentage, and distinct non-null count. Candidate primary/foreign keys still require uniqueness and anti-join checks; data types are inferred from actual files.

Expected files are listed in the project README, but local headers are authoritative.
