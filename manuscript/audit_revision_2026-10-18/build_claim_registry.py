"""Build a bound claim inventory, not a completed scientific verification audit.

Uses only the standard library. Run again after editing any of the three sources.
Exact narrow rules below describe source inspection; all other support stays pending.
No inherited numerical-map or citation-index row identifiers are used.
"""
from pathlib import Path
import csv
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCUMENTS = ('ABCA4_manuscript.md', 'ABCA4_supplement.md', 'dome_summary_table.md')
FIELDS = (
    'claim_id', 'document', 'document_sha256', 'line', 'line_sha256',
    'sentence_index', 'text', 'text_sha256', 'section', 'claim_type',
    'evidence_paths', 'evidence_locators', 'assistant_verification_state',
    'verification_notes', 'human_verification_status', 'human_reviewer', 'human_review_date',
)


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def sentences(line):
    # Decimal points do not precede whitespace; et al., citations remain intact.
    # Captions may have a separate label sentence, retained as metadata below.
    return re.split(r'(?<=[.!?])\s+(?=[A-Z0-9“])|(?<=[.!?]\*\*)\s+(?=[A-Z0-9“])', line.strip())


def kind(text, section):
    if section.lower().startswith('references'):
        return 'bibliography'
    if text.startswith('|'):
        if re.fullmatch(r'[|:\-\s]+', text):
            return 'table_separator'
        if re.match(r'\| (Region|Metric|Procedure|Item|Comparator|Direction|Scope) \|', text):
            return 'table_header'
        return 'table_row'
    if text.startswith('!['):
        return 'asset_reference'
    if text.startswith('**Keywords:') or re.fullmatch(r'\*\*(Figure|Table) [\w.]+\.', text):
        return 'document_metadata'
    if re.search(r'\b(we asked|our aim|aim was|Independent evaluation (should|is needed)|If the pattern recurs|A temporal cohort requires)\b', text, re.I):
        return 'objective_or_future_work'
    if re.search(r'\b(not establish|cannot|does not|do not|not independent|unresolved|not verified|not recorded|not available|not been established|remain unknown|remains unknown|not prospectively|not calibrated|limitation|could not|not a representative|not interpreted|conditional|not confirmatory|not directly comparable|not head-to-head)\b', text, re.I):
        return 'limitation_or_interpretation'
    if re.search(r'\b(achieved|contained|retained|recovered|ranged|remained|was 0\.|were 0\.|median|17 distinct|35 of 40|32 of 197)\b', text):
        return 'study_result'
    if re.search(r'\bet al\.,?\s*(?:19|20)\d{2}|\band [A-Z][a-z]+, (?:19|20)\d{2}|\b(preprint|Published work)\b', text):
        return 'literature_attribution'
    if re.search(r'\b(used|defined|fitted|evaluated|excluded|selected|threshold|fold|bootstrap|imputation|procedure|search|candidate|cohort|descriptor|variant keys|Variant keys)\b', text, re.I):
        return 'study_method_or_definition'
    return 'prose_claim_pending_classification'


def support(text, claim_type, sources):
    paths, locators = [], []
    state = 'pending_claim_level_verification'
    notes = ['Inventory entry only; no automatic scientific-support certification.']

    def candidate(path, locator):
        if not (ROOT / path).is_file():
            raise FileNotFoundError(path)
        paths.append(path)
        locators.append(locator)

    if claim_type in ('table_header', 'table_separator', 'document_metadata', 'asset_reference'):
        return [], [], 'not_a_scientific_claim', 'Structural/document metadata retained for coverage.'
    if claim_type == 'objective_or_future_work':
        return [], [], 'not_an_empirical_claim', 'Author objective or proposal; human review pending.'

    if 'Read-only inspection of 45 stored primary' in text:
        candidate(str((HERE / 'fit_exclusions.json').relative_to(ROOT)),
                  'outer_records=45; invalid_subset_setting_rows=3710; ranked_outer_refit_failures=0; per-fold messages')
        state = 'assistant_source_inspected'
        notes = ['Hash-checked cached-record summary; evaluation rows are not distinct optimiser calls. Human support review pending.']

    if 'All 11 occurred within residues 138-271' in text:
        candidate('revision/results/report_robustness_2026_10_16/coverage_removed.csv',
                  'Previously inspected archived ECD1 unresolved rows: positions 184, 205, 229, 230 and 241; all 11 AM-only. No new recount in this editorial pass.')
        state = 'assistant_source_inspected'
        notes = ['Archived pointer restored; human proposition-level verification remains pending.']

    if 'ABCA4 specificity was 100% among 22 evaluable benign-reference variants' in text:
        candidate(str((HERE/'sources.json').relative_to(ROOT)),
                  'lindquist2026: local PDF p2 Methods and p5 Table 1, ABCA4 row; ambiguous scores excluded, TN22/FP0, reported specificity interval85.1-100%.')
        state = 'assistant_source_inspected'
        notes = ['Targeted source passage checked; human proposition-level verification remains pending.']

    # Narrow checks performed directly against saved source records, no refitting.
    if '17 distinct features were retained, including ECD1' in text:
        candidate('report_extended/selection_frequencies.csv',
                  '17 rows with retained folds > 0, including ECD1_membership at line 41; Jaccard statistic requires separate verification')
        state = 'assistant_partially_checked'
        notes = ['Checked retained-feature count includes ECD1; any other statistic in this sentence remains pending.']
    if 'Threshold-based measures used a fixed model-score threshold of 0.5' in text:
        candidate('ABCA4_discordance_analysis_extended.ipynb',
                  'zero-based code cell 34, metrics(): calls = (p >= 0.5).astype(int)')
        state = 'assistant_partially_checked'
        notes = ['Inspected fixed threshold implementation; interpretation clauses not independently certified.']
    if ('fixed model-score threshold of 0.5 was used for calls' in text
            or 'fixed model-score threshold of 0.5' == text.strip('.')):
        candidate('ABCA4_discordance_analysis_extended.ipynb', 'zero-based code cell 34, metrics() threshold comparison')
        state = 'assistant_source_inspected'
        notes = ['Inspected threshold implementation; no rerun performed.']
    if '2.5th and 97.5th percentiles of 2,000 position-cluster bootstrap draws' in text:
        candidate('revision/run_robustness.py', 'contrast(), lines 116-151: position groups and independent region sampling with replacement')
        candidate('revision/robustness_parameters_2026-10-16.json', 'bootstrap.draws = 2000; bootstrap.seed = 42')
        state = 'assistant_source_inspected'
        notes = ['Inspected sampling algorithm and frozen draw count; no independent numerical recomputation.']
    if 'Position-bootstrap performance summaries used the 2.5th and 97.5th percentiles of 1,000 draws' in text:
        candidate('ABCA4_discordance_analysis_extended.ipynb', 'zero-based code cell 36, bootstrap_oof(draws=1000, seed=42), fixed prediction_map')
        candidate('revision/run_robustness.py', 'contrast(), lines 116-151, regional bootstrap implementation')
        candidate('revision/robustness_parameters_2026-10-16.json', 'bootstrap.draws = 2000')
        state = 'assistant_source_inspected'
        notes = ['Inspected fixed-prediction bootstrap function; regional 2000 draws additionally defined in robustness parameter JSON.']

    # These are precise candidate records, not broad section maps or checked claims.
    if not paths and ('0.867' in text or '0.535' in text):
        candidate('report_extended/performance.csv', 'row joint; verify every numeric clause separately')
    if not paths and ('0.886' in text or '0.672' in text) and 'penal' in text.lower():
        candidate('report_penalised/penalised_performance.csv', 'candidates = 133; verify all clauses and candidate count')
    if not paths and ('0.607' in text or '0.400 outside' in text):
        candidate('revision/results/report_robustness_2026_10_16/saved_primary_subgroups.csv', 'region-specific rows; pooled AUC, not mean-fold AUC')
    if not paths and '0.477' in text:
        candidate('revision/results/report_robustness_2026_10_16/contrasts.csv', 'scenario S04_B0_grid_0.564_-7.5, D_ECD1; confirm row keys and weighting')
    if not paths and 'ECD1' in text and ('35' in text or '34' in text) and claim_type != 'bibliography':
        candidate('revision/results/report_robustness_2026_10_16/regional_counts.csv', 'original-threshold primary-scope ECD1 rows; exact scenario and denominators pending review')
    if not paths and claim_type == 'study_method_or_definition' and 'bootstrap' in text.lower():
        candidate('revision/robustness_parameters_2026-10-16.json', 'bootstrap object; candidate for regional intervals only, not all bootstrap claims')

    # Match source records by explicit DOI or explicit cited author name, not old IDs.
    aliases = {'shrake1973': 'Shrake', 'kennedy': 'Brett-Kennedy',
               'jonsson2026': 'Jonsson', 'matarage2026': 'Matarage Don',
               'ddmut2023': 'Zhou', 'scientific_agent_skills2026': 'Kassis',
               'fawzy2025': 'Fawzy', 'davis2026': 'Davis',
               'varma2006': 'Varma', 'cawley2010': 'Cawley',
               'chen2020': 'Chen', 'lindquist2026': 'Lindquist',
               'liu2021': 'Liu', 'vesmviewer': 'viewer'}
    matches = []
    for source in sources:
        doi = source.get('doi')
        name = aliases.get(source['id'])
        year = re.search(r'(?:19|20)\d{2}$', source['id'])
        named_citation = False
        if name:
            pattern = r'\b' + re.escape(name) + r'\b'
            if year:
                pattern += r'(?: et al\.)?(?: and [A-Z][A-Za-z-]+)?,\s*' + year.group()
            named_citation = bool(re.search(pattern, text))
        url = source.get('url')
        if (doi and doi in text) or (url and url in text) or named_citation:
            matches.append(source['id'])
    if matches:
        candidate(str((HERE / 'sources.json').relative_to(ROOT)),
                  'sources IDs ' + ', '.join(matches) + '; targeted source checks have limited scopes; full sentence support pending')
        notes.append('Matched source IDs refer to targeted citation-agent records, not independent full-claim verification.')
    if re.search(r'\b(?:et al\.,?\s*|and [A-Z][A-Za-z-]+,?\s*)(?:19|20)\d{2}', text) and not matches:
        notes.append('Citation has no matching targeted sources.json record; claim support unresolved.')
    if paths and state == 'pending_claim_level_verification':
        notes.append('Evidence links are candidates only; existence does not establish support for every clause.')
    return paths, locators, state, ' '.join(notes)


def build():
    sources = json.loads((HERE / 'sources.json').read_text())['sources']
    reviews = json.loads((HERE / 'human_reviews.json').read_text())['reviews']
    rows = []
    for document in DOCUMENTS:
        raw = (HERE / document).read_text(encoding='utf-8')
        section = ''
        for number, line in enumerate(raw.splitlines(), 1):
            if not line.strip():
                continue
            if line.startswith('#'):
                section = line.lstrip('#').strip()
                continue
            chunks = [line.strip()] if line.startswith(('|', '![')) or section.lower().startswith('references') else sentences(line)
            for index, text in enumerate(chunks, 1):
                claim_type = kind(text, section)
                review = reviews.get(document + ':' + digest(text), {})
                status = review.get('status', 'pending')
                if status not in ('pending', 'verified', 'needs_revision', 'not_applicable'):
                    raise ValueError('Unknown human review status')
                if status != 'pending' and not all(review.get(k) for k in ('reviewer', 'date', 'rationale')):
                    raise ValueError('A completed review needs reviewer, date and rationale')
                if status == 'verified' and not review.get('evidence'):
                    raise ValueError('Verified review requires exact evidence locators')
                paths, locators, state, notes = support(text, claim_type, sources)
                rows.append(dict(zip(FIELDS, (
                    f'{document}:L{number}:S{index}', document, digest(raw), number,
                    digest(line), index, text, digest(text), section, claim_type,
                    json.dumps(paths, ensure_ascii=False), json.dumps(locators, ensure_ascii=False),
                    state, notes, status, review.get('reviewer', ''), review.get('date', ''),
                ))))
    with (HERE / 'claims.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({'inventory_status': 'pending claim-level and human review',
                      'documents': len(DOCUMENTS), 'entries': len(rows),
                      'human_verified_entries': sum(r['human_verification_status'] == 'verified' for r in rows)}, indent=2))


if __name__ == '__main__':
    build()
