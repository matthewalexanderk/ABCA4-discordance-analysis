"""Export saved summaries only: no models, selection or scientific re-estimation."""
from pathlib import Path
import csv
import hashlib
import html
import json
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def rows(path):
    with (ROOT / path).open(newline='') as stream:
        return list(csv.DictReader(stream))


def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    out = HERE / 'figures'
    out.mkdir(exist_ok=True)
    sources = ['report_ecd1_followup/directions_along_ecd1.csv',
               'report/performance.csv', 'report_extended/performance.csv',
               'report_penalised/penalised_performance.csv']
    bins = rows(sources[0])
    metrics = [next(r for r in rows(sources[i]) if r[''] == 'joint') for i in (1, 2)]
    metrics += rows(sources[3])
    assert len(bins) == 6 and len(metrics) == 4
    assert [int(r['am_only']) for r in bins] == [10, 14, 8, 1, 0, 2]
    assert sum(int(r['variants']) for r in bins) == 69
    labels = ['Subset search, 133', 'Subset search, 148 (primary)',
              'Penalised regression, 133', 'Penalised regression, 148']
    with plt.rc_context({'font.family': 'DejaVu Sans', 'font.size': 9,
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'pdf.fonttype': 42, 'svg.fonttype': 'none',
                         'savefig.facecolor': 'white'}):
        fig, ax = plt.subplots(figsize=(7.1, 2.9), layout='constrained')
        xs = list(range(6)); a = [int(r['am_only']) for r in bins]
        e = [int(r['esm1b_only']) for r in bins]
        ax.axvspan(-.6, 2.5, color='#edf2f6', zorder=0)
        ax.bar(xs, a, .66, color='#203c5a', edgecolor='#203c5a', label='AlphaMissense-only', zorder=2)
        ax.bar(xs, e, .66, bottom=a, color='#bcc7d3', edgecolor='#43566b',
               linewidth=1.1, label='ESM1b-only', zorder=2)
        for x, am, esm in zip(xs, a, e):
            if am == 1:
                ax.annotate('1', (x, .5), (x-.43, 2.6), ha='center',
                            arrowprops={'arrowstyle': '-', 'color': '#203c5a'})
            elif am:
                ax.text(x, am/2, str(am), ha='center', va='center', color='white')
            if esm == 1:
                ax.annotate('1', (x, am+.5), (x, am+2), ha='center',
                            arrowprops={'arrowstyle': '-', 'color': '#43566b'})
            elif esm:
                ax.text(x, am+esm/2, str(esm), ha='center', va='center', color='#253343')
        intervals = []
        for r in bins:
            start, end = map(int, re.findall(r'\d+', r['bin']))
            intervals.append(f'{start}-{end-1}')
        ax.axvline(2.5, color='#43566b', ls=':', lw=1)
        ax.text(1, 19.5, 'N-terminal half', ha='center')
        ax.text(4, 19.5, 'C-terminal half', ha='center')
        ax.set(xticks=xs, xticklabels=intervals, ylim=(0, 21), xlim=(-.6, 5.6),
               yticks=[0, 5, 10, 15, 20], xlabel='ECD1 residue interval',
               ylabel='Discordant variants (count)')
        ax.legend(frameon=False, ncol=2, loc='upper center', bbox_to_anchor=(.5, 1.23), fontsize=8.5)
        ax.grid(axis='y', color='#e6e6e6', zorder=0)
        for fmt in ('png', 'pdf', 'svg'):
            fig.savefig(out / f'ecd1_direction.{fmt}', dpi=300)
        plt.close(fig)
        fig, axes = plt.subplots(1, 2, figsize=(7.1, 3.1), sharey=True,
                                 gridspec_kw={'width_ratios': [1.15, 1]}, layout='constrained')
        y = list(range(4)); colours = ['#52697e', '#203c5a', '#52697e', '#52697e']
        for i, r in enumerate(metrics):
            axes[0].errorbar(float(r['ROC-AUC mean']), i, xerr=float(r['ROC-AUC SD']),
                             fmt='o', color=colours[i], capsize=3)
            axes[1].plot(float(r['AP']), i, 'o', color=colours[i])
        axes[0].set(yticks=y, yticklabels=labels, xlim=(.5, 1), xlabel='Mean outer-fold ROC-AUC')
        axes[0].invert_yaxis()
        axes[0].set_title('A  Mean and fold SD', loc='left', fontsize=10)
        axes[1].set(xlim=(0, 1), xlabel='Pooled average precision')
        axes[1].set_title('B  Pooled AP', loc='left', fontsize=10)
        axes[1].axvline(float(metrics[0]['prevalence']), color='#43566b', ls='--', label='Prevalence 0.169')
        axes[1].text(float(metrics[0]['prevalence'])+.02, 1.5,
                     'Prevalence\n0.169', fontsize=8, va='center')
        for ax in axes:
            ax.grid(axis='x', color='#e6e6e6')
        for fmt in ('png', 'pdf', 'svg'):
            fig.savefig(out / f'model_comparison.{fmt}', dpi=300)
        plt.close(fig)
    # Exact source values, semantic tables and descriptions accompany the images.
    with (HERE / 'figure2_data.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['procedure', 'ROC-AUC mean', 'ROC-AUC SD', 'AP', 'prevalence'])
        writer.writeheader()
        writer.writerows(dict(procedure=label, **{k: r[k] for k in writer.fieldnames[1:]})
                         for label, r in zip(labels, metrics))
    (HERE / 'figure1_data.csv').write_bytes((ROOT / sources[0]).read_bytes())
    text = (HERE / 'ABCA4_manuscript.md').read_text()
    descriptions = re.findall(r'!\[(.*?)\]\(', text)
    document = ['<!doctype html><html lang="en-GB"><meta charset="utf-8">',
                '<meta name="viewport" content="width=device-width, initial-scale=1">',
                '<title>ABCA4 figure descriptions and source summaries</title>',
                '<style>body{max-width:70rem;margin:2rem auto;padding:1rem;font:1rem/1.6 sans-serif;color:#172c40;background:white} img{max-width:100%}table{border-collapse:collapse}th,td{border:1px solid #43566b;padding:.5rem;text-align:left}</style><main>',
                '<h1>ABCA4 figure descriptions and source summaries</h1>',
                '<p>Draft for author review. These figures describe disagreement direction in a selected discordant cohort, not clinical accuracy. No model was refitted.</p>']
    for i, (stem, source_rows) in enumerate([('ecd1_direction', bins),
                                           ('model_comparison', rows_for_html(labels, metrics))], 1):
        document += [f'<section><h2>Figure {i}</h2>',
                     f'<p id="desc{i}">{html.escape(descriptions[i-1])}</p>',
                     f'<img src="figures/{stem}.svg" alt="{html.escape(descriptions[i-1], quote=True)}">',
                     f'<p><a href="figure{i}_data.csv">Download exact data as CSV</a></p>',
                     '<table><caption>Source values for Figure '+str(i)+'</caption><thead><tr>']
        document += ['<th scope="col">'+html.escape(k)+'</th>' for k in source_rows[0]]
        document += ['</tr></thead><tbody>']
        for row in source_rows:
            document.append('<tr>' + ''.join(('<th scope="row">' if j == 0 else '<td>') + html.escape(str(v)) + ('</th>' if j == 0 else '</td>') for j, v in enumerate(row.values())) + '</tr>')
        document += ['</tbody></table></section>']
    (HERE / 'figure_data.html').write_text('\n'.join(document)+'</main></html>\n')
    record = {'model_refits': 0, 'source_sha256': {p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sources},
              'exports': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir()},
              'note': 'New plotting recipes from unchanged saved summary tables; these are not byte-identical reproductions of the historical charts. SVG text requires DejaVu Sans; PDF fonts are embedded.'}
    (HERE / 'figure_manifest.json').write_text(json.dumps(record, indent=2)+'\n')


def rows_for_html(labels, metrics):
    return [dict(procedure=label, **{k: r[k] for k in ['ROC-AUC mean', 'ROC-AUC SD', 'AP', 'prevalence']}) for label, r in zip(labels, metrics)]


if __name__ == '__main__':
    main()
