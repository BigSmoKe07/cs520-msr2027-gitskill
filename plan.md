Q1 TASKS
01 - Aidan Jiang
Data extraction and cleaning
Member 1
Build the foundational dataset with content hashes, repository IDs, and owner IDs.
Deliverable: One cleaned, deduplicated dataset

02
Reuse prevalence
Member 2
Calculate how many unique contents are reused and how many repositories and owners contain each.
Deliverable: Summary statistics and reuse distributions

03
Reuse concentration
Member 3
Calculate the top 1% share and analyze whether reuse is dominated by a few contents.
Deliverable: Concentration metrics and charts

04
Qualitative analysis
Member 4
Inspect highly reused skills to identify patterns such as templates, official examples, and catalog entries.
Deliverable: Classification table and example case studies

Q2 TASKS

Member
Task
Main responsibility
1
Description analysis
Analyze description length and readability
2
Skill structure analysis
Analyze body size and bundled scripts/reference files
3
Repository characteristics
Analyze stars, primary language, and repository age
4
Statistical modeling
Combine features and identify which properties are most strongly associated with reuse

2. Detailed responsibilities
   Member 1 — Description length and readability - Aidan Jiang
   Research question: Are skills with shorter, simpler descriptions reused more frequently?
   Tasks:
   Extract descriptions for each unique skill content.
   Calculate description length in words and characters.
   Calculate readability using a metric such as Flesch Reading Ease.
   Compare description properties with reuse counts.
   Example output:
   Content
   Word count
   Readability score
   Repo count
   AAA
   25
   85
   120
   BBB
   150
   40
   5
   CCC
   60
   70
   35

Possible visualization: scatterplot of description length versus repository count.
Deliverable: A feature table, two visualizations, and a short explanation of any observed associations.
Member 2 — Skill structure and bundled files
Research question: Are more complex skills, or skills containing additional resources, reused more frequently?
Tasks:
Measure skill body size (characters, words, or bytes).
Determine whether each skill includes bundled scripts.
Determine whether each skill includes reference files.
Compare reuse counts for skills with and without these resources.
Example:
Content
Body size
Has scripts
Has references
Repo count
AAA
2,500
Yes
Yes
80
BBB
500
No
No
10
CCC
4,000
Yes
No
45

Possible visualization: boxplots comparing reuse counts for skills with versus without scripts.
Deliverable: Structural feature table, comparison charts, and summary statistics.
One important limitation: if a content hash identifies only the main skill file, identical content hashes might have different bundled resources. You should verify the hash definition and decide how to aggregate bundled-file properties.
Member 3 — Repository-level characteristics
Research question: Are skills originating from popular, older, or particular types of repositories more widely reused?
Tasks:
Extract repository star counts.
Identify the primary programming language.
Calculate repository age from its creation date.
Compare these characteristics with skill reuse counts.
Example:
Content
Repo stars
Language
Repo age
Repo count
AAA
5,000
Python
4 years
120
BBB
20
JavaScript
1 year
5
CCC
800
TypeScript
2 years
35

Possible visualizations include star count versus reuse count and median reuse by programming language.
Important: A reused skill may appear in many repositories. You cannot automatically identify which repository originally created it. Rather than treating one repository as the source, use a consistent measure such as the median star count or maximum star count across repositories containing that content.
Deliverable: Repository feature table, visualizations, and a documented aggregation method.
Member 4 — Statistical analysis and modeling
Research question: Which properties have the strongest associations with reuse after considering other properties?
This person combines the features from Members 1–3.
Example combined dataset:
Content
Desc. length
Body size
Scripts
Stars
Repo count
AAA
25
2,500
Yes
5,000
120
BBB
150
500
No
20
5
CCC
60
4,000
Yes
800
35

Tasks:
Calculate Spearman correlations for numerical variables.
Compare reuse distributions across categorical features.
Fit a regression model to examine associations while controlling for other variables.
Interpret which properties have the strongest relationships with reuse.
For example, a negative Spearman correlation between description length and reuse count would suggest that shorter descriptions tend to be associated with higher reuse, though it would not establish causation.
Because copy counts are nonnegative integers and may be highly skewed, negative binomial regression is a reasonable candidate if the data exhibit overdispersion.
Deliverable: Correlation table, regression results, and an interpretation of the findings
