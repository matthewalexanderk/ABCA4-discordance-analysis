"""Execute the dated exploratory specification; never refit the primary search.

Run from a clean repository root: python revision/run_robustness.py
Outputs are additive. The JSON specification remains immutable after execution.
"""
from __future__ import annotations
import ast
import hashlib
import importlib.metadata
import json
import platform
import subprocess
import sys
import types
import warnings
from itertools import product
from pathlib import Path

import joblib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, confusion_matrix, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

CONFIG = 'revision/robustness_parameters_2026-10-16.json'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def scientific_namespace(root):
    nb = json.loads((root / 'ABCA4_discordance_analysis_combined.ipynb').read_text())
    module = types.ModuleType('frozen_scientific_source')
    sys.modules[module.__name__] = module
    sources = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code'
               and 'analysis-source' in c.get('metadata', {}).get('tags', [])]
    source_ast = json.dumps([ast.dump(node, include_attributes=False) for node in ast.parse('\n\n'.join(sources)).body], separators=(',', ':'))
    manifest = json.loads((root / 'results_extended/RUN_MANIFEST.json').read_text())
    assert hashlib.sha256(source_ast.encode()).hexdigest() == manifest['scientific_ast_sha256']
    for source in sources:
        exec(compile(source, 'frozen-notebook-source', 'exec'), module.__dict__)
    family_source = next(''.join(c['source']) for c in nb['cells']
                         if c['cell_type'] == 'code' and 'FAMILY_DEFINITIONS =' in ''.join(c['source']))
    exec(compile(family_source, 'frozen-family-definitions', 'exec'), module.__dict__)
    assert hashlib.sha256(json.dumps(module.FAMILY_ROWS, sort_keys=True, separators=(',', ':')).encode()).hexdigest() == '60b6b79cf10138e03979232909e1ad17bd948ead7119eb800daad5567429607b'
    return module


def scenarios(config):
    rows = []
    for scope in config['scopes']:
        for am, esm in product(config['threshold_grid']['am'], config['threshold_grid']['esm1b']):
            rows.append(dict(scope=scope['id'], kind='grid', am=am, esm=esm, ambiguous=False))
        for key, kind in [('ambiguous_exclusion', 'exclude_ambiguous'),
                          ('historical_esm1b_check', 'historical_ESM10')]:
            c = config[key]
            rows.append(dict(scope=scope['id'], kind=kind, am=c['am_threshold'],
                             esm=c['esm1b_threshold'], ambiguous=kind == 'exclude_ambiguous'))
    for i, row in enumerate(rows):
        row['scenario'] = f'S{i:02d}_{row["scope"]}_{row["kind"]}_{row["am"]}_{row["esm"]}'
    assert len(rows) == config['expected_scenarios']
    return rows


def select(data, scenario, config):
    scope = next(s for s in config['scopes'] if s['id'] == scenario['scope'])
    eligible = data.loc[data.Source != config['excluded_source_all_scopes']].copy()
    if not scope['include_gnomAD']:
        eligible = eligible.loc[eligible.Source != config['gnomAD_source_literal']].copy()
    if not scope['include_VUS']:
        eligible = eligible.loc[eligible.Significance != config['VUS_significance_literal']].copy()
    if scenario['ambiguous']:
        c = config['ambiguous_exclusion']
        eligible = eligible.loc[~eligible.am.between(c['am_lower_inclusive'],
                                                   c['am_upper_exclusive'], inclusive='left')].copy()
    eligible['am_call'] = eligible.am >= scenario['am']
    eligible['esm_call'] = eligible.esm1b <= scenario['esm']
    eligible['y'] = eligible.am_call.astype(int)
    discordant = eligible.loc[eligible.am_call != eligible.esm_call].copy()
    return eligible, discordant


def masks(frame, config):
    p = frame.Position
    regions = config['regions']
    result = {name: p.between(*regions[name]) for name in
              ['ECD1', 'ECD1_N_terminal', 'ECD1_C_terminal']}
    result['outside_ECD1'] = ~result['ECD1']
    result.update({f'ECD1_bin_{a}_{b}': p.between(a, b) for a, b in regions['ECD1_bins']})
    result['all'] = pd.Series(True, index=frame.index)
    return result


def counts(frame):
    return dict(variants=len(frame), positions=frame.Position.nunique(),
                am_only=int(frame.y.sum()), esm_only=int(len(frame)-frame.y.sum()),
                am_only_positions=frame.loc[frame.y == 1, 'Position'].nunique(),
                esm_only_positions=frame.loc[frame.y == 0, 'Position'].nunique(),
                mixed_positions=int((frame.groupby('Position').y.nunique() == 2).sum()),
                variant_share=frame.y.mean(), position_share=frame.groupby('Position').y.mean().mean())


def odds_ratio(a, b, c, d):
    numerator, denominator = a*d, b*c
    return numerator/denominator if denominator else (np.inf if numerator else np.nan)


def contrast(first, second, config, bootstrap=True):
    f, s = counts(first), counts(second)
    row = {'first_'+k: v for k, v in f.items()}
    row.update({'second_'+k: v for k, v in s.items()})
    row.update(variant_difference=f['variant_share']-s['variant_share'],
               position_difference=f['position_share']-s['position_share'],
               odds_ratio=odds_ratio(f['am_only'], f['esm_only'], s['am_only'], s['esm_only']))
    b = config['bootstrap']
    both = pd.concat([first, second])
    sparse = (min(f['positions'], s['positions']) < b['min_positions_per_region_for_interval']
              or min(both.loc[both.y == y, 'Position'].nunique() for y in [0, 1])
              < b['min_positions_per_outcome_across_contrast_for_interval'])
    row.update(interval_status='sparse_withheld' if sparse else 'not_requested',
               draws_requested=b['draws'] if bootstrap else 0, draws_usable=0,
               variant_ci_low=np.nan, variant_ci_high=np.nan,
               position_ci_low=np.nan, position_ci_high=np.nan,
               variant_interval_degenerate=False, position_interval_degenerate=False)
    if sparse or not bootstrap:
        return row
    rng = np.random.default_rng(b['seed'])
    samples = []
    for frame in [first, second]:
        groups = frame.groupby('Position').y.agg(['sum', 'size'])
        # Each index is a position occurrence, including repeated occurrences.
        indices = rng.integers(0, len(groups), size=(b['draws'], len(groups)))
        k, n = groups['sum'].to_numpy(), groups['size'].to_numpy()
        samples.append((k[indices].sum(axis=1)/n[indices].sum(axis=1),
                        (k/n)[indices].mean(axis=1)))
    usable = np.isfinite(samples[0][0]-samples[1][0]) & np.isfinite(samples[0][1]-samples[1][1])
    row.update(interval_status='computed', draws_usable=int(usable.sum()))
    for j, weight in enumerate(['variant', 'position']):
        values = (samples[0][j]-samples[1][j])[usable]
        lo, hi = np.quantile(values, b['percentiles'])
        row.update({f'{weight}_ci_low': lo, f'{weight}_ci_high': hi,
                    f'{weight}_interval_degenerate': bool(lo == hi)})
    return row


def metrics(y, score):
    if len(y) == 0 or len(np.unique(y)) != 2:
        return dict(auc=np.nan, ap=np.nan, prevalence=np.mean(y) if len(y) else np.nan,
                    metric_status='one_class_or_empty')
    return dict(auc=roc_auc_score(y, score), ap=average_precision_score(y, score),
                prevalence=np.mean(y), metric_status='computed')


def blocked_models(anchor, config, output):
    gv, mc = config['grouped_validation'], config['simple_regional_model']
    X = masks(anchor, config)['ECD1'].astype(float).to_numpy().reshape(-1, 1)
    y = anchor.y.to_numpy()
    run_rows, fold_rows, predictions, fitted = [], [], [], {}
    for offset in [None]+gv['offsets']:
        name = 'exact_position' if offset is None else f'block_{offset:02d}'
        groups = (anchor.Position.to_numpy() if offset is None else
                  (anchor.Position.to_numpy()-1+offset)//gv['block_size'])
        split = StratifiedGroupKFold(n_splits=gv['folds'], shuffle=gv['shuffle'], random_state=gv['seed'])
        scores = np.full(len(anchor), np.nan)
        aucs, models, reasons = [], [], []
        for fold, (train, test) in enumerate(split.split(X, y, groups)):
            assert not set(groups[train]) & set(groups[test])
            row = dict(run=name, offset=offset, fold=fold, train_groups=len(np.unique(groups[train])),
                       test_groups=len(np.unique(groups[test])), train_n=len(train), test_n=len(test),
                       train_am=int(y[train].sum()), test_am=int(y[test].sum()),
                       train_esm=int(len(train)-y[train].sum()), test_esm=int(len(test)-y[test].sum()))
            problem = None
            if len(np.unique(y[train])) < 2 or len(np.unique(y[test])) < 2:
                problem = 'one_class_train_or_test'
            elif len(np.unique(X[train])) < 2:
                problem = 'constant_training_indicator'
            if problem is None:
                model = make_pipeline(StandardScaler(), LogisticRegression(
                    C=mc['C'], l1_ratio=0.0, fit_intercept=mc['fit_intercept'],
                    class_weight=mc['class_weight'], solver=mc['solver'],
                    max_iter=mc['max_iter'], tol=mc['tol'], random_state=mc['seed']))
                try:
                    with warnings.catch_warnings():
                        warnings.simplefilter('error', ConvergenceWarning)
                        model.fit(X[train], y[train])
                    pred = model.predict_proba(X[test])[:, 1]
                    assert np.isfinite(pred).all()
                    scores[test] = pred
                    m = metrics(y[test], pred)
                    aucs.append(m['auc'])
                    row.update(m)
                    tn, fp, fn, tp = confusion_matrix(y[test], pred >= gv['probability_call_threshold'], labels=[0, 1]).ravel()
                    row.update(tn=int(tn), fp=int(fp), fn=int(fn), tp=int(tp))
                    models.append(model)
                    predictions.extend(dict(run=name, fold=fold, Variant=anchor.iloc[k].Variant,
                                            Position=int(anchor.iloc[k].Position), group=int(groups[k]),
                                            outcome=int(y[k]), probability=float(p)) for k, p in zip(test, pred))
                except (ConvergenceWarning, ValueError, FloatingPointError) as exc:
                    problem = f'{type(exc).__name__}: {exc}'
            row['status'] = problem or 'feasible'
            fold_rows.append(row)
            if problem:
                reasons.append(f'fold_{fold}:{problem}')
        feasible = not reasons and np.isfinite(scores).all()
        rr = dict(run=name, offset=offset, feasible=feasible, reasons=';'.join(reasons),
                  feasible_folds=len(aucs), mean_fold_auc=np.mean(aucs) if feasible else np.nan,
                  sd_fold_auc=np.std(aucs, ddof=1) if feasible else np.nan)
        if feasible:
            rr.update(metrics(y, scores))
            fitted[name] = models
        run_rows.append(rr)
    joblib.dump(fitted, output/'simple_regional_models.joblib')
    return pd.DataFrame(run_rows), pd.DataFrame(fold_rows), pd.DataFrame(predictions)


def main():
    root = Path.cwd()
    config = json.loads((root/CONFIG).read_text())
    report = root/config['outputs']['report']
    result = root/config['outputs']['simple_model_results']
    if report.exists() or result.exists():
        raise RuntimeError('Output directories already exist; use a clean checkout to avoid overwriting results')
    report.mkdir(); result.mkdir()
    write = lambda rows, name: pd.DataFrame(rows).to_csv(report/name, index=False)
    initial = {p: digest(root/p) for p in config['input_files'] + [CONFIG, 'ABCA4_discordance_analysis_combined.ipynb']}
    historical = json.loads((root/'results_extended/RUN_MANIFEST.json').read_text())
    for p, sha in historical['input_hashes'].items():
        assert initial['inputs/'+p] == sha, p
    contact_prov = json.loads((root/'inputs/ecd1_contacts_by_position.provenance.json').read_text())
    assert initial['inputs/ecd1_contacts_by_position.csv'] == contact_prov['output_sha256']
    audit_files = [str(p.relative_to(root)) for p in sorted((root/'inputs').rglob('*.provenance.json'))]
    audit_files += [str(p.relative_to(root)) for p in sorted((root/'inputs').rglob('provenance.json'))]
    audit_files += ['add_domain_mtr3d_features.py', 'add_structure_features.py', 'ecd1_contacts.py', 'README.md']
    audit_hashes = {p: digest(root/p) for p in audit_files}
    source = scientific_namespace(root)
    loaded = source.load_data(root/'inputs')
    data = loaded['data']
    assert len(data) == config['anchor']['annotated_variants']
    assert set(data.Significance) <= set(config['labelled_significance_literals']+[config['VUS_significance_literal']])
    assert set(data.Source) <= {'ClinVar', 'gnomAD', 'COSMIC', 'Cornelis et al., 2022', 'LOVD'}, set(data.Source)
    ss = scenarios(config)
    anchor_s = next(s for s in ss if s['scope'] == 'B0' and s['kind'] == 'grid'
                    and s['am'] == config['anchor']['am_threshold'] and s['esm'] == config['anchor']['esm1b_threshold'])
    _, anchor = select(data, anchor_s, config)
    oof = pd.read_csv(root/'report_extended/out_of_fold_predictions.csv')
    assert not oof.Variant.duplicated().any()
    pd.testing.assert_frame_equal(anchor[['Variant', 'Position', 'y']].sort_values('Variant').reset_index(drop=True),
                                  oof.rename(columns={'outcome': 'y'})[['Variant', 'Position', 'y']].sort_values('Variant').reset_index(drop=True))
    assert (len(anchor), anchor.Position.nunique(), int(anchor.y.sum())) == (
        config['anchor']['discordant_variants'], config['anchor']['positions'], config['anchor']['am_only'])
    anchor = anchor.merge(oof[['Variant', 'joint']], on='Variant', validate='1:1')
    anchor_ids = set(anchor.Variant)
    scenario_rows, region_rows, contrast_rows, inventory, position_rows, eligible_rows = [], [], [], [], [], []
    membership_rows = []
    for scenario in ss:
        eligible, frame = select(data, scenario, config)
        ids = set(frame.Variant)
        membership_rows.extend(dict(scenario=scenario['scenario'], Variant=v, in_anchor=v in anchor_ids, in_scenario=v in ids,
                                    membership='retained' if v in ids & anchor_ids else ('gained' if v in ids else 'lost'))
                               for v in sorted(ids | anchor_ids))
        row = {**scenario, **counts(frame), **metrics(frame.y, masks(frame, config)['ECD1'].astype(int))}
        row.update(eligible_variants=len(eligible), eligible_positions=eligible.Position.nunique(),
                   retained_anchor=len(ids & anchor_ids), gained=len(ids-anchor_ids), lost=len(anchor_ids-ids),
                   eligible_am_call_rate=eligible.am_call.mean(), eligible_esm_call_rate=eligible.esm_call.mean())
        scenario_rows.append(row)
        for am_call, esm_call in product([False, True], repeat=2):
            joint = eligible.loc[(eligible.am_call == am_call) & (eligible.esm_call == esm_call)]
            eligible_rows.append(dict(scenario=scenario['scenario'], am_call=am_call, esm_call=esm_call,
                                      variants=len(joint), positions=joint.Position.nunique(),
                                      eligible_variants=len(eligible), fraction=len(joint)/len(eligible)))
        mm = masks(frame, config)
        for name, mask in mm.items():
            region_rows.append(dict(scenario=scenario['scenario'], region=name, **counts(frame.loc[mask]),
                                    resolved=int(frame.loc[mask, config['structural_coverage']['resolved_column']].notna().sum())))
        for spec in config['contrasts']:
            contrast_rows.append(dict(scenario=scenario['scenario'], contrast=spec['id'],
                                      **contrast(frame.loc[mm[spec['first']]], frame.loc[mm[spec['second']]], config)))
        inv = frame[['Variant', 'Position', 'Source', 'Significance', 'am', 'esm1b', 'y']].copy()
        inv['scenario'] = scenario['scenario']; inv['in_ECD1'] = mm['ECD1']
        inv['resolved_7E7I'] = frame[config['structural_coverage']['resolved_column']].notna()
        inv['anchor_membership'] = inv.Variant.isin(anchor_ids)
        inventory.append(inv)
        pos = frame.groupby('Position').y.agg(['sum', 'size', 'mean']).reset_index()
        pos['scenario'] = scenario['scenario']; pos['in_ECD1'] = masks(pos, config)['ECD1']
        position_rows.append(pos)
    tables = {'scenarios.csv': scenario_rows, 'regional_counts.csv': region_rows,
              'contrasts.csv': contrast_rows, 'eligible_joint_calls.csv': eligible_rows}
    for name, rows in tables.items(): write(rows, name)
    write(membership_rows, 'cohort_membership.csv')
    pd.concat(inventory).to_csv(report/'variant_inventory.csv', index=False)
    pd.concat(position_rows).to_csv(report/'position_inventory.csv', index=False)
    # Saved primary predictions remain attached only to original outcomes/cohort.
    subgroup = []
    for name in ['all', 'ECD1', 'outside_ECD1']:
        frame = anchor.loc[masks(anchor, config)[name]]
        cc = counts(frame)
        sparse = (cc['positions'] < config['bootstrap']['min_positions_per_region_for_interval'] or
                  min(cc['am_only_positions'], cc['esm_only_positions']) < config['bootstrap']['min_positions_per_outcome_across_contrast_for_interval'])
        subgroup.append(dict(region=name, **cc, **metrics(frame.y, frame.joint), sparse_positions=sparse,
                             constant_regional_auc=.5 if name != 'all' and frame.y.nunique() == 2 else np.nan,
                             constant_regional_ap=frame.y.mean() if name != 'all' and frame.y.nunique() == 2 else np.nan))
    write(subgroup, 'saved_primary_subgroups.csv')
    # Fixed-prediction influence, no refits.
    def influence_values(frame):
        mm = masks(frame, config)
        return {**{s['id']+suffix: contrast(frame.loc[mm[s['first']]], frame.loc[mm[s['second']]], config, False)[weight+'_difference']
                   for s in config['contrasts'] for weight, suffix in [('variant', ''), ('position', '_position_equal')]},
                **{'pooled_'+k: v for k, v in metrics(frame.y, frame.joint).items() if k in ['auc', 'ap']}}
    baseline = influence_values(anchor)
    influence = []
    for position in sorted(anchor.Position.unique()):
        values = influence_values(anchor.loc[anchor.Position != position])
        influence.append(dict(Position=position, removed_variants=int((anchor.Position == position).sum()),
                              **values, **{k+'_delta': v-baseline[k] for k, v in values.items()}))
    influence = pd.DataFrame(influence)
    influence.to_csv(report/'position_influence.csv', index=False)
    top = []
    for k in baseline:
        ranked = influence.assign(abs_delta=influence[k+'_delta'].abs()).sort_values(['abs_delta', 'Position'], ascending=[False, True]).head(config['position_influence']['highlight_top_n'])
        top.extend(dict(estimand=k, rank=j+1, Position=r.Position, value=r[k], delta=r[k+'_delta']) for j, (_, r) in enumerate(ranked.iterrows()))
    write(top, 'position_influence_top.csv')
    runs, folds, pred = blocked_models(anchor, config, result)
    runs.to_csv(report/'block_runs.csv', index=False); folds.to_csv(report/'block_folds.csv', index=False)
    pred.to_csv(report/'simple_model_oof.csv', index=False)
    # Coverage audit compares contact missingness with RSA inside ECD1 only.
    contacts = pd.read_csv(root/'inputs/ecd1_contacts_by_position.csv')
    assert not contacts.Position.duplicated().any()
    coverage = anchor[['Variant', 'Position', 'y', config['structural_coverage']['resolved_column']]].merge(contacts, on='Position', validate='m:1')
    coverage['resolved'] = coverage[config['structural_coverage']['resolved_column']].notna()
    coverage['in_ECD1'] = masks(coverage, config)['ECD1']
    contact_cols = [c for c in contacts if c != 'Position' and '7E7I' in c]
    assert contact_cols
    coverage['contact_resolved'] = coverage[contact_cols].notna().all(axis=1)
    discrepancies = coverage.loc[coverage.in_ECD1 & (coverage.resolved != coverage.contact_resolved)]
    discrepancies.to_csv(report/'coverage_discrepancies.csv', index=False)
    assert discrepancies.empty, 'Investigate structural-coverage discrepancies before interpretation'
    coverage.to_csv(report/'coverage_inventory.csv', index=False)
    coverage.groupby(['in_ECD1', 'y', 'resolved']).agg(variants=('Variant', 'size'), positions=('Position', 'nunique')).reset_index().to_csv(report/'coverage_counts.csv', index=False)
    coverage.loc[~coverage.resolved].to_csv(report/'coverage_removed.csv', index=False)
    resolved = anchor.loc[anchor[config['structural_coverage']['resolved_column']].notna()]
    mm = masks(resolved, config)
    write([dict(contrast=s['id'], **contrast(resolved.loc[mm[s['first']]], resolved.loc[mm[s['second']]], config)) for s in config['contrasts']], 'resolved_contrasts.csv')
    # Conservative per-feature provenance: never infer undocumented generators/signs.
    X, families = source.build_candidates(anchor, source.families)
    feature_rows = []
    for name in X:
        row = dict(feature=name, family=families.loc[name, 'family'], rationale=families.loc[name, 'rationale'],
                   origin='supplied annotated input column', generator_version_parameters='unknown; requires generator records',
                   score_direction='unknown; no inference from fitted coefficient')
        if name == 'ECD1_membership':
            row.update(origin='derived from canonical position and UniProt P78363 topology',
                       generator_version_parameters='inclusive residues 43-646; frozen notebook scientific source',
                       score_direction='1 inside ECD1; 0 outside')
        if name.endswith('_membership'):
            row.update(origin='canonical UniProt region membership; add_domain_mtr3d_features.py',
                       generator_version_parameters='UniProt 2026_03; entry 229; exact helix/domain bounds in input provenance',
                       score_direction='1 inside annotated region; 0 outside')
        if name == 'MTR3D_14A':
            row.update(origin='MTR3D-AF2, P78363, ENST00000370225; add_domain_mtr3d_features.py',
                       generator_version_parameters='14 Angstrom; Kovacs et al. 2024, doi:10.1002/pro.5112; saved provenance',
                       score_direction='missense tolerance ratio; smaller denotes greater depletion')
        structure_directions = {
            'NRPE_dist_7E7O': 'minimum heavy-atom distance in Angstrom; lower means nearer NRPE',
            'NRPE_site_7E7O': '1 within 5 Angstrom of NRPE; 0 otherwise',
            'ATP_dist_7E7Q': 'minimum heavy-atom distance in Angstrom; lower means nearer ATP',
            'ATP_site_7E7Q': '1 within 5 Angstrom of ATP; 0 otherwise',
            'RSA_unbound_7E7I': 'relative solvent accessibility; higher means more exposed',
            'RSA_change_ATP': 'RSA in 7E7Q minus RSA in 7E7I',
            'CA_shift_ATP': 'C-alpha displacement in Angstrom after region-specific superposition',
            'local_change_ATP': 'mean absolute local C-alpha distance change in Angstrom',
            'ECD_interface_7E7I': '1 for ECD1/ECD2 interdomain proximity within 5 Angstrom; 0 otherwise',
        }
        if name in structure_directions:
            row.update(origin='add_structure_features.py; 7E7I/7E7O/7E7Q structures',
                       generator_version_parameters='repository script hash in execution manifest; saved coordinate hashes and sequence checks; RSA Shrake-Rupley/Tien 2013',
                       score_direction=structure_directions[name])
        for region in ['all', 'ECD1', 'outside_ECD1']:
            all_values = (masks(data, config)['ECD1'].astype(float) if name == 'ECD1_membership' else data[name])
            row['missing_fraction_all_input_'+region] = all_values.loc[masks(data, config)[region]].isna().mean()
            values = X.loc[masks(anchor, config)[region], name]
            row['missing_fraction_'+region] = values.isna().mean()
        feature_rows.append(row)
    assert len(feature_rows) == 148
    write(feature_rows, 'feature_provenance.csv')
    data.groupby(['Source', 'Significance'], dropna=False).agg(variants=('Variant', 'size'), positions=('Position', 'nunique')).reset_index().to_csv(report/'source_label_inventory.csv', index=False)
    # Complete fixed-scale local grids; every scope shown, with cohort sizes.
    summaries = pd.DataFrame(scenario_rows)
    effects = pd.DataFrame(contrast_rows)
    for con in config['contrasts']:
        fig, axes = plt.subplots(1, len(config['scopes']), figsize=(15, 4.3), constrained_layout=True)
        for ax, scope in zip(axes, config['scopes']):
            rr = summaries.loc[(summaries.scope == scope['id']) & (summaries.kind == 'grid')]
            cells = rr.merge(effects.loc[effects.contrast == con['id'], ['scenario', 'variant_difference']], on='scenario')
            matrix = cells.pivot(index='am', columns='esm', values='variant_difference').reindex(index=config['threshold_grid']['am'], columns=config['threshold_grid']['esm1b'])
            ax.imshow(matrix, vmin=-1, vmax=1, cmap='coolwarm')
            for i, am in enumerate(matrix.index):
                for j, esm in enumerate(matrix.columns):
                    r = cells.loc[(cells.am == am) & (cells.esm == esm)].iloc[0]
                    ax.text(j, i, f'{r.variant_difference:.2f}\nn={r.variants}', ha='center', va='center', fontsize=9)
            ax.set(xticks=range(len(matrix.columns)), xticklabels=matrix.columns,
                   yticks=range(len(matrix.index)), yticklabels=matrix.index,
                   xlabel='ESM1b threshold', ylabel='AlphaMissense threshold', title=scope['id'])
        fig.suptitle(con['id']+'; variant-weighted share difference; fixed scale [-1,1]')
        fig.savefig(report/(con['id']+'_threshold_grid.png'), dpi=160); plt.close(fig)
    # Full 44-scenario effects with uncertainty; no cherry-picked panels.
    fig, axes = plt.subplots(1, 2, figsize=(12, 12), constrained_layout=True)
    for ax, contrast_id in zip(axes, [s['id'] for s in config['contrasts']]):
        subset = effects.loc[effects.contrast == contrast_id].reset_index(drop=True)
        for i, r in subset.iterrows():
            ax.plot([r.variant_ci_low, r.variant_ci_high], [i, i], color='steelblue')
            ax.plot(r.variant_difference, i, 'o', color='black', markersize=3)
        ax.axvline(0, color='grey', lw=.7)
        ax.set(xlim=(-1, 1), yticks=range(len(subset)), yticklabels=subset.scenario,
               title=contrast_id, xlabel='Variant-weighted difference (position bootstrap interval)')
        ax.tick_params(axis='y', labelsize=6)
    fig.savefig(report/'all_scenarios.png', dpi=160); plt.close(fig)
    block = runs.loc[runs.run != 'exact_position']
    feasible = block.loc[block.feasible]
    block_summary = {'offsets_requested': len(config['grouped_validation']['offsets']),
                     'offsets_feasible': len(feasible),
                     'aggregate_conclusion_allowed': len(feasible) >= config['grouped_validation']['min_feasible_offsets_for_aggregate_conclusion'],
                     'scope': 'fixed simple regional model only'}
    if block_summary['aggregate_conclusion_allowed']:
        block_summary['mean_fold_auc'] = {'median': feasible.mean_fold_auc.median(), 'minimum': feasible.mean_fold_auc.min(), 'maximum': feasible.mean_fold_auc.max()}
        block_summary['pooled_ap'] = {'median': feasible.ap.median(), 'minimum': feasible.ap.min(), 'maximum': feasible.ap.max()}
    (report/'block_summary.json').write_text(json.dumps(block_summary, indent=2)+'\n')
    note = '''# Provenance and external evaluation feasibility\n\nThe input contains 3,915 supplied ABCA4 variant records. Source and significance are record labels, not independently re-adjudicated truth. Source assignment criteria, clinical evidence, true dataset freeze/export dates and complete upstream generator/version records have not been established from these inputs. The UniProt annotation filename identifies a saved release, not a clinical cohort freeze date. DDMut sign convention remains unknown. Per-feature missingness and source/label counts accompany this note. Saved generator scripts/provenance establish the added region, MTR3D-AF2 and structure features; the inventory records their definitions and documented directions. Older supplied feature generators, including DDMut, remain incompletely documented. UniProt release 2026_03, MTR3D-AF2 access date 2026-10-15 and structure acquisition dates 2026-10-14 document annotations, not clinical dataset freeze dates. ClinVar, LOVD and Cornelis et al., 2022 source literals do not establish record-level accession, review status, evidence or reassessment dates. No source assignment or reference label was independently reconstructed.\n\nNo external variants were scored. Independence, later classification dates and predictor training overlap cannot be established from these records. A later dated cohort must be checked against every prior input record and split into unseen substitutions at known positions and unseen positions. A separate eligibility specification is needed before inspecting its directions. No external validation, clinical calibration, causal mechanism or independent functional replication is claimed.\n\nThese analyses are exploratory and conditional on prior ECD1 selection. Cluster intervals omit design-selection uncertainty. Saved-prediction position influence is not a model refit. Sequence-block results concern a fixed one-feature model, not the primary selection pipeline, and do not eliminate three-dimensional dependence. No permutation or association p-values were computed.\n'''
    (report/'provenance_and_external_feasibility.md').write_text(note)
    unchanged = {p: digest(root/p) == sha for p, sha in initial.items()}
    assert all(unchanged.values())
    assert all(digest(root/p) == sha for p, sha in audit_hashes.items())
    try: commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], stderr=subprocess.DEVNULL).decode().strip()
    except subprocess.CalledProcessError: commit = None
    manifest = dict(status='completed', specification=CONFIG, specification_sha256=initial[CONFIG],
                    source_commit=commit, python=platform.python_version(),
                    packages={p: importlib.metadata.version(p) for p in ['numpy', 'pandas', 'scikit-learn', 'scipy', 'matplotlib', 'joblib']},
                    code_sha256=digest(Path(__file__)), input_hashes=initial, additional_provenance_hashes=audit_hashes,
                    anchor_identity_match=True, scenarios_executed=len(summaries), inputs_unchanged=unchanged,
                    deviations=['Local Python patch differs from specified 3.12.11'] if platform.python_version() != config['environment']['python'] else [],
                    block_summary=block_summary,
                    output_hashes={str(p.relative_to(root)): digest(p) for directory in [report, result] for p in sorted(directory.rglob('*')) if p.is_file()})
    (report/'execution_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print(json.dumps({'status': manifest['status'], 'scenarios': len(summaries), 'block_summary': block_summary}, indent=2))

if __name__ == '__main__':
    main()
