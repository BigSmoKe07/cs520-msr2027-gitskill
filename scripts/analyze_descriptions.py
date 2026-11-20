"""RQ2 Member 1: description features and descriptive associations.

Run from the project root: .venv/bin/python scripts/analyze_descriptions.py
No network or language corpora are required after installing requirements.txt.
"""

import csv
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import re
import tempfile

import duckdb
import pyphen

os.environ.setdefault('MPLCONFIGDIR', str(Path(tempfile.gettempdir()) / 'gitskills-matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
WORDS = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*", re.UNICODE)
HYPHENATOR = pyphen.Pyphen(lang='en_US')


@lru_cache(maxsize=200_000)
def syllables(word):
    # Hyphenation boundaries approximate syllable boundaries; not a dictionary count.
    return len(HYPHENATOR.positions(word.lower())) + 1


def features(description):
    if description is None or not description.strip():
        return (False, None, None, None, None, False, None)
    text = description.strip()
    words = WORDS.findall(text)
    letters = [c for c in text if c.isalpha()]
    ascii_share = sum(c.isascii() for c in letters) / len(letters) if letters else 0.0
    # This is a script filter, NOT English language identification.
    eligible = len(words) >= 3 and ascii_share >= .9
    sentences = max(1, sum(bool(WORDS.search(part)) for part in re.split(r'[.!?。！？]+', text)))
    score = (206.835 - 1.015 * len(words) / sentences
             - 84.6 * sum(syllables(w) for w in words) / len(words)) if eligible else None
    return (True, len(text), len(words), sentences, ascii_share, eligible, score)


def write_csv(path, columns, rows):
    with path.open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(columns)
        writer.writerows(rows)


def main():
    out = ROOT / 'data/analysis'
    out.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.read_parquet(str(ROOT / 'data/processed/rq1_skill_repository_owners.parquet')).create_view('pairs')
    con.execute('''CREATE TEMP TABLE counts AS SELECT content_hash,
        count(DISTINCT repository_id) AS repo_count,
        count(DISTINCT owner_id) AS owner_count FROM pairs GROUP BY 1''')
    con.execute(f'''CREATE TABLE descriptions AS
        SELECT file_sha AS content_hash, description, frontmatter_valid
        FROM read_parquet('{ROOT}/data/raw/artifacts/*.parquet') WHERE dedup_primary=1''')
    n = con.execute('SELECT count(*) FROM counts').fetchall()[0][0]
    assert con.execute('SELECT count(*),count(DISTINCT content_hash) FROM descriptions').fetchall()[0] == (n, n)
    assert con.execute('SELECT count(*) FROM counts ANTI JOIN descriptions USING(content_hash)').fetchall()[0][0] == 0
    con.execute('''CREATE TEMP TABLE measured (
        description VARCHAR, description_present BOOLEAN, description_chars BIGINT,
        description_words BIGINT, description_sentences BIGINT, ascii_letter_share DOUBLE,
        readability_eligible BOOLEAN, flesch_reading_ease DOUBLE)''')
    reader = con.cursor()
    reader.execute("SELECT DISTINCT coalesce(description, '') AS description FROM descriptions")
    processed = 0
    while batch := reader.fetchmany(10_000):
        rows = [(d, *features(d)) for (d,) in batch]
        # CSV bulk import avoids millions of per-row Python-to-DuckDB inserts.
        with tempfile.TemporaryDirectory() as tmp:
            stage = Path(tmp) / 'features.csv'
            write_csv(stage, ['description', 'description_present', 'description_chars',
                'description_words', 'description_sentences', 'ascii_letter_share',
                'readability_eligible', 'flesch_reading_ease'], rows)
            con.execute("INSERT INTO measured SELECT * FROM read_csv(?, header=true, auto_detect=false, force_not_null=['description'], columns={\n"
                "'description':'VARCHAR','description_present':'BOOLEAN','description_chars':'BIGINT',"
                "'description_words':'BIGINT','description_sentences':'BIGINT','ascii_letter_share':'DOUBLE',"
                "'readability_eligible':'BOOLEAN','flesch_reading_ease':'DOUBLE'})", [str(stage)])
        processed += len(batch)
        if processed % 100_000 == 0:
            print(f'Measured {processed:,} distinct descriptions', flush=True)
    reader.close()
    con.execute('''CREATE TEMP TABLE result AS SELECT c.*, d.description, d.frontmatter_valid,
        m.* EXCLUDE(description) FROM counts c JOIN descriptions d USING(content_hash)
        JOIN measured m ON m.description = coalesce(d.description, '')''')
    assert con.execute('SELECT count(*), count(DISTINCT content_hash) FROM result').fetchall()[0] == (n, n)
    assert con.execute('''SELECT count(*) FROM result WHERE repo_count<1 OR owner_count>repo_count
        OR (NOT description_present AND (description_words IS NOT NULL OR flesch_reading_ease IS NOT NULL))
        OR (readability_eligible AND NOT isfinite(flesch_reading_ease))''').fetchall()[0][0] == 0
    target = ROOT / 'data/processed/rq2_description_features.parquet'
    con.sql('SELECT * FROM result ORDER BY content_hash').write_parquet(str(target), compression='zstd')
    con.read_parquet(str(target)).create_view('saved')
    assert con.execute('SELECT count(*) FROM ((SELECT * FROM result EXCEPT SELECT * FROM saved) UNION ALL (SELECT * FROM saved EXCEPT SELECT * FROM result))').fetchall()[0][0] == 0
    con.sql('SELECT * FROM result ORDER BY content_hash LIMIT 20').write_csv(str(out / 'description_features_preview.csv'), header=True)

    metrics = dict(zip(['unique_contents', 'with_description', 'missing_description',
        'readability_eligible', 'descriptions_under_3_words', 'descriptions_below_ascii_threshold',
        'median_description_words', 'median_description_chars', 'median_flesch',
        'reuse_rate_with_description', 'reuse_rate_without_description'], con.execute('''SELECT
        count(*),count(*) FILTER(WHERE description_present),count(*) FILTER(WHERE NOT description_present),
        count(*) FILTER(WHERE readability_eligible),count(*) FILTER(WHERE description_present AND description_words<3),
        count(*) FILTER(WHERE description_present AND ascii_letter_share<.9),
        median(description_words),median(description_chars),median(flesch_reading_ease),
        avg((repo_count>=2)::INT) FILTER(WHERE description_present),
        avg((repo_count>=2)::INT) FILTER(WHERE NOT description_present) FROM result''').fetchall()[0]))
    correlations = []
    p99 = con.execute('SELECT quantile_cont(repo_count,.99) FROM result').fetchall()[0][0]
    scopes = {'all_available': 'true', 'reused_only': 'repo_count>=2',
              'at_least_30_words': 'description_words>=30',
              'excluding_above_p99_reuse': f'repo_count<={p99}',
              'valid_frontmatter': 'frontmatter_valid=1'}
    for feature in ['description_words', 'description_chars', 'flesch_reading_ease']:
        for scope, predicate in scopes.items():
            count, rho_repo, rho_owner = con.execute(f'''WITH ranked AS (
                SELECT rank() OVER(ORDER BY {feature})+(count(*) OVER(PARTITION BY {feature})-1)/2.0 AS x,
                rank() OVER(ORDER BY repo_count)+(count(*) OVER(PARTITION BY repo_count)-1)/2.0 AS y,
                rank() OVER(ORDER BY owner_count)+(count(*) OVER(PARTITION BY owner_count)-1)/2.0 AS z
                FROM result WHERE {feature} IS NOT NULL AND ({predicate}))
                SELECT count(*),corr(x,y),corr(x,z) FROM ranked''').fetchall()[0]
            correlations.append((feature, scope, count, rho_repo, rho_owner))
    write_csv(out / 'description_correlations.csv', ['feature', 'scope', 'n_contents', 'spearman_repo_count', 'spearman_owner_count'], correlations)

    bins = []
    configurations = [
        ('description_words', [0, 5, 10, 20, 40, 80, 160, 320, math.inf], 'Description length in words', 'description_length_reuse.png'),
        ('flesch_reading_ease', [-math.inf, 0, 30, 50, 60, 70, 80, 90, 100, math.inf], 'Estimated Flesch Reading Ease (higher means easier)', 'description_readability_reuse.png')]
    for feature, edges, xlabel, filename in configurations:
        groups = []
        for lo, hi in zip(edges, edges[1:]):
            condition = f'{feature} IS NOT NULL'
            if math.isfinite(lo):
                condition += f' AND {feature}>={lo}'
            if math.isfinite(hi):
                condition += f' AND {feature}<{hi}'
            label = f'<{hi:g}' if not math.isfinite(lo) else (f'{lo:g}+' if not math.isfinite(hi) else f'{lo:g}–<{hi:g}')
            row = con.execute(f'''SELECT count(*),avg((repo_count>=2)::INT),avg(repo_count),median(repo_count)
                FROM result WHERE {condition}''').fetchall()[0]
            bins.append((feature, label, *row))
            groups.append((label, *row))
        fig, ax = plt.subplots(figsize=(11, 6))
        ax.bar(range(len(groups)), [g[2]*100 if g[2] is not None else 0 for g in groups], color='#3974a5')
        ax.set_xticks(range(len(groups)), [f'{g[0]}\nn={g[1]:,}' for g in groups], fontsize=9)
        ax.set_ylabel('Contents appearing in 2+ repositories (%)')
        ax.set_xlabel(xlabel)
        ax.set_title('Description length and reuse' if feature=='description_words' else 'Estimated description readability and reuse')
        ax.grid(axis='y', alpha=.2)
        ax.set_axisbelow(True)
        for i, g in enumerate(groups):
            if g[2] is not None:
                ax.annotate(f'{g[2]*100:.1f}%', (i,g[2]*100), xytext=(0,4),textcoords='offset points',ha='center',fontsize=9)
        ax.set_ylim(0, max(g[2]*100 for g in groups if g[2] is not None)*1.18)
        fig.text(.5,.015,'One observation per unique content; exact-file reuse. Group boundaries are fixed, not quantiles.',ha='center',fontsize=9)
        fig.tight_layout(rect=(0,.04,1,1))
        fig.savefig(out / filename, dpi=180)
        plt.close(fig)
    write_csv(out / 'description_groups.csv', ['feature','bin','n_contents','reuse_prevalence','mean_repo_count','median_repo_count'], bins)
    metrics.update(validation_status='passed', p99_repo_count=p99,
        feature_table=str(target.relative_to(ROOT)), pyphen_version=pyphen.__version__)
    (out / 'description_summary.json').write_text(json.dumps(metrics, indent=2)+'\n')
    print(json.dumps(metrics, indent=2), flush=True)
    print('Correlations:', correlations, flush=True)


if __name__ == '__main__':
    main()
