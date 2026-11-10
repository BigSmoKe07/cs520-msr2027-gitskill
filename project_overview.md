CS 520 Final Project Plan: MSR 2027 Mining Challenge (GitSkills)
Team: GPT67 Members: Enling Cao, Pavithra Gurusamy, Guru Saran Kannan, Aidan Jiang

Dataset and Code repository:
We will use the GitSkills dataset from the MSR 2027 Mining Challenge, focusing primarily on the artifacts, repos, and artifact_siblings tables. We will use the GitHub sample for initial testing and conduct our main analysis using the Parquet mirror on Hugging Face. Since the mirror provides the data needed for our analysis, we do not plan to separately use the full Zenodo dataset. Our analysis code will be maintained in a public GitHub repository with instructions for reproduction.

Research Question:
RQ1 (Reuse prevalence and concentration): What proportion of distinct skill contents appear in more than one repository, and how concentrated is cross-repository reuse? Specifically, how much of all skill occurrences is accounted for by the top 1% most-copied contents?
RQ2 (Correlates of reuse): Which skill-level properties (description length and readability, body size, presence of bundled scripts or reference files) and repository-level properties (stars, primary language, age) are associated with a skill's copy count?
Experiments:
We define a skill content as reused if the same content (identified by content hash) appears in at least two distinct repositories; its reuse count is the number of repositories containing it. We also count distinct owner accounts, so that copies spread across a single owner's repositories do not inflate reuse. Only byte-identical copies are detected, so modified copies are outside our measurement. All analysis will be done in Python using DuckDB and pandas.
For Q1, we will group skill occurrences by content hash to measure the prevalence and distribution of reuse. We will calculate the proportion of reused contents and the share of occurrences represented by the top 1% most-reused contents. We will also examine highly reused contents to identify common types of reused skills (e.g., official examples, templates, catalog entries).
For Q2, we will analyze, at the level of distinct contents, whether skill- and repository-level properties are associated with reuse. We will use Spearman correlation and negative binomial regression to examine the relationship between reuse and properties such as skill size, description characteristics, bundled files, repository stars, and primary language. We will interpret results as associations rather than causal effects. We will also perform robustness checks, such as excluding extreme cases and forked repositories, and comparing results across alternative definitions of reuse.

Risks and Mitigation:
Dataset size and compute. The dataset contains millions of records, which may make analysis computationally expensive. We will develop and test on the provided sample and use only the necessary Parquet tables for the main analysis.
Limitations of reuse detection. Our content-hash approach detects only identical copies and may miss modified versions, which could underestimate reuse. We will state this limitation clearly and manually inspect highly reused contents to understand what they represent.
Data quality and metadata. Missing or imperfect repository metadata and invalid skill files may affect our analysis. Metadata is also stored only for one representative per content, which may not be the original source. We will report missing data, filter invalid records when appropriate, and treat repository-level results cautiously.
Skewed reuse counts. Forks and a small number of extremely popular skills may dominate the results. We will examine these cases separately and compare results with and without extreme cases.
Schedule. We will prioritize RQ1 before extending to RQ2 and narrow the set of RQ2 properties if time is limited.
