import sys
import pandas as pd
import json
import re
from sqlalchemy import create_engine, text

# ── CONNECTION ────────────────────────────────────────────────────────────────
engine = create_engine(
    "postgresql+psycopg2://",
    connect_args={
        "host":     "localhost",
        "port":     5432,
        "dbname":   "question_bank",
        "user":     "postgres",
        "password": "Kushidhar@100"   # paste exact password here, @ symbol is fine now
    }
)
# ── YEAR EXTRACTION ───────────────────────────────────────────────────────────
def extract_year_from_source(s):
    if not isinstance(s, str):
        return None
    cleaned = re.sub(r'\b20\d{2}-20\d{2}\b', '', s)
    years = re.findall(r'\b(20\d{2})\b', cleaned)
    return int(max(years)) if years else None


def parse_exam_period(s):
    if not isinstance(s, str) or not s.strip():
        return None
    m = re.match(r'([A-Za-z]+)-(\d{2})$', s.strip())
    return (2000 + int(m.group(2))) if m else None


def extract_years_from_repeated_in(s):
    if not isinstance(s, str) or s.strip() in ('', 'nan'):
        return []
    parts = s.split(' | ')
    years = []
    for part in parts:
        y = extract_year_from_source(part.strip())
        if y:
            years.append(y)
    return sorted(set(years))


def get_best_year(row):
    y = parse_exam_period(str(row.get('exam_period', '') or ''))
    if y:
        return y
    date_str = str(row.get('date', '') or '')
    years = re.findall(r'\b(20\d{2})\b', date_str)
    if years:
        return int(max(years))
    return extract_year_from_source(str(row.get('source', '') or ''))


def build_repeat_profile(row):
    repeat_count = int(row.get('repeat_count', 1) or 1)
    years_from_history = extract_years_from_repeated_in(str(row.get('repeated_in', '') or ''))
    this_year = get_best_year(row)
    all_years = sorted(set(years_from_history + ([this_year] if this_year else [])))

    sources = []
    repeated_in = str(row.get('repeated_in', '') or '')
    if repeated_in and repeated_in != 'nan':
        sources = [p.strip() for p in repeated_in.split(' | ') if p.strip()]
    this_source = str(row.get('source', '') or '')
    if this_source and this_source not in sources:
        sources.append(this_source)

    return {
        'repeat_count':        repeat_count,
        'appeared_years':      json.dumps(all_years),
        'last_appeared_year':  max(all_years) if all_years else None,
        'first_appeared_year': min(all_years) if all_years else None,
        'appeared_sources':    json.dumps(sources),
    }


# ── CLEAN ─────────────────────────────────────────────────────────────────────
EXAM_TYPE_MAP = {
    'supplementary':             'Supplementary',
    'adv supplementary':         'Supplementary',
    'adv. supplementary':        'Supplementary',
    'regular':                   'Regular',
    'regular & supplementary':   'Regular & Supplementary',
    'regular and supplementary': 'Regular & Supplementary',
    'regular/supplementary':     'Regular & Supplementary',
    'regular/supple.':           'Regular & Supplementary',
    'regular & supple.':         'Regular & Supplementary',
    'regular and supple':        'Regular & Supplementary',
    'regular,supple.':           'Regular & Supplementary',
    'regular&supplementary':     'Regular & Supplementary',
}


def safe_str(val, default=None):
    if val is None:
        return default
    s = str(val).strip()
    return default if s in ('', 'nan', 'None') else s


def safe_float(val):
    try:
        f = float(val)
        return None if pd.isna(f) else f
    except:
        return None


def safe_int(val, default=1):
    try:
        return int(float(val))
    except:
        return default


# ── UPSERT SQL ─────────────────────────────────────────────────────────────────
UPSERT_SQL = """
INSERT INTO questions (
    question, q_no, bloom, bloom_label, bloom_source,
    difficulty, marks, max_marks, section, co,
    code, subject, subject_code,
    exam_type, year, semester, department,
    date, session, exam_period, source,
    repeat_count, appeared_years, last_appeared_year,
    first_appeared_year, appeared_sources
) VALUES (
    :question, :q_no, :bloom, :bloom_label, :bloom_source,
    :difficulty, :marks, :max_marks, :section, :co,
    :code, :subject, :subject_code,
    :exam_type, :year, :semester, :department,
    :date, :session, :exam_period, :source,
    :repeat_count, :appeared_years, :last_appeared_year,
    :first_appeared_year, :appeared_sources
)
ON CONFLICT (question, code, section, marks) DO UPDATE SET
    repeat_count        = GREATEST(questions.repeat_count, excluded.repeat_count),
    last_appeared_year  = GREATEST(
                            COALESCE(questions.last_appeared_year, 0),
                            COALESCE(excluded.last_appeared_year, 0)
                          ),
    first_appeared_year = LEAST(
                            COALESCE(questions.first_appeared_year, 9999),
                            COALESCE(excluded.first_appeared_year, 9999)
                          ),
    appeared_years      = excluded.appeared_years,
    appeared_sources    = excluded.appeared_sources,
    bloom               = CASE WHEN questions.bloom IN ('Unknown', '')
                               THEN excluded.bloom
                               ELSE questions.bloom END,
    bloom_label         = CASE WHEN questions.bloom_label IN ('Unknown', '')
                               THEN excluded.bloom_label
                               ELSE questions.bloom_label END,
    updated_at          = CURRENT_TIMESTAMP
"""


# ── MAIN LOAD ─────────────────────────────────────────────────────────────────
def load(filepath):
    print("Reading CSV...")
    df = pd.read_csv(filepath, low_memory=False, dtype={
        'q_no': str, 'co': str, 'subject': str, 'subject_code': str,
        'session': str, 'exam_period': str, 'year': str,
        'semester': str, 'department': str, 'repeated_in': str,
    })
    print(f"  Total rows: {len(df):,}")

    df = df.sort_values('repeat_count', ascending=False)
    df = df.drop_duplicates(subset=['question', 'code', 'section', 'marks'], keep='first')
    df = df.reset_index(drop=True)
    print(f"  After dedup: {len(df):,} unique records")
    engine = create_engine(
    "postgresql+psycopg2://",
    connect_args={
        "host":     "localhost",
        "port":     5432,
        "dbname":   "question_bank",
        "user":     "postgres",
        "password": "Kushidhar@100"   # paste exact password here, @ symbol is fine now
    }
)
    inserted = 0
    failed = 0
    BATCH = 500

    records = []
    for _, row in df.iterrows():
        try:
            profile = build_repeat_profile(row)
            exam_type_raw = safe_str(row.get('exam_type'), 'Other')
            exam_type = EXAM_TYPE_MAP.get(
                exam_type_raw.lower().strip() if exam_type_raw else '',
                exam_type_raw or 'Other'
            )
            record = {
                'question':      safe_str(row['question']),
                'q_no':          safe_str(row.get('q_no')),
                'bloom':         safe_str(row.get('bloom'), 'Unknown'),
                'bloom_label':   safe_str(row.get('bloom_label'), 'Unknown'),
                'bloom_source':  safe_str(row.get('bloom_source'), 'none'),
                'difficulty':    safe_str(row.get('difficulty'), 'Unknown'),
                'marks':         safe_float(row.get('marks')),
                'max_marks':     safe_float(row.get('max_marks')),
                'section':       safe_str(row.get('section'), 'Unknown'),
                'co':            safe_str(row.get('co')),
                'code':          safe_str(row.get('code'), ''),
                'subject':       safe_str(row.get('subject')),
                'subject_code':  safe_str(row.get('subject_code')),
                'exam_type':     exam_type,
                'year':          safe_str(row.get('year'), ''),
                'semester':      safe_str(row.get('semester')),
                'department':    safe_str(row.get('department')),
                'date':          safe_str(row.get('date'), ''),
                'session':       safe_str(row.get('session')),
                'exam_period':   safe_str(row.get('exam_period')),
                'source':        safe_str(row.get('source'), ''),
                **profile,
            }
            if record['question']:
                records.append(record)
        except Exception as e:
            failed += 1
            print(f"  Row build error: {e}")

    print(f"  Built {len(records):,} records, starting DB insert...")

    inserted = 0
    failed = 0
    BATCH = 500

    for i in range(0, len(records), BATCH):
        batch = records[i:i+BATCH]
        try:
            with engine.begin() as conn:
                conn.execute(text(UPSERT_SQL), batch)
            inserted += len(batch)
            print(f"  Inserted batch {i//BATCH + 1} — {inserted:,} done", end='\r')
        except Exception as e:
            failed += len(batch)
            print(f"\n  Batch {i//BATCH + 1} failed: {e}")

    print(f"\n\n=== COMPLETE ===")
    print(f"  Inserted/updated : {inserted:,}")
    print(f"  Failed           : {failed:,}")


if __name__ == '__main__':
    load(sys.argv[1] if len(sys.argv) > 1 else 'dataset_clean.csv')
