"""Objective 1 - Step 4b: render the SES (MCA) formulas as images for the report (matplotlib mathtext)."""
import json, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'mathtext.fontset': 'cm', 'font.family': 'DejaVu Serif'})
MI = json.load(open('out/ses_mca_info.json'))
Q, J, n = MI['n_items'], MI['n_categories'], MI['n_complete']
c = [f'{v:.3f}' for v in MI['cutpoints']]

EQ = {
 'EQ1': r'$z_{ij}=1\ \mathrm{if\ woman}\ i\ \mathrm{is\ in\ category}\ j,\ \mathrm{else}\ 0;\qquad \sum_{j=1}^{J} z_{ij}=Q,\quad Q=%d\ \mathrm{items},\ J=%d\ \mathrm{categories}$' % (Q, J),
 'EQ2': r'$p_{ij}=\frac{z_{ij}}{nQ},\qquad r_i=\sum_j p_{ij}=\frac{1}{n},\qquad c_j=\sum_i p_{ij}=\frac{n_j}{nQ}$',
 'EQ3': r'$s_{ij}=\frac{p_{ij}-r_i\,c_j}{\sqrt{r_i\,c_j}},\qquad \mathbf{S}=\mathbf{U}\,\mathbf{\Sigma}\,\mathbf{V}^{T},\qquad \lambda_k=\sigma_k^{2}$',
 'EQ4': r'$g_{j}=\frac{\sigma_1\,v_{j1}}{\sqrt{c_j}}\quad(\mathrm{principal\ coordinate}),\qquad a_{j}=\frac{g_j}{\sigma_1}=\frac{v_{j1}}{\sqrt{c_j}}\quad(\mathrm{weight\ =\ standard\ coordinate})$',
 'EQ5': r'$\mathrm{SES}_i=f_{i1}=\frac{\sigma_1\,u_{i1}}{\sqrt{r_i}}=\frac{1}{Q}\sum_{j=1}^{J} z_{ij}\,a_j=\frac{a_{\mathrm{education}(i)}+a_{\mathrm{income}(i)}+\cdots+a_{\mathrm{insurance}(i)}}{%d}$' % Q,
 'EQ6': r'$\lambda_k^{*}=\left[\frac{Q}{Q-1}\left(\lambda_k-\frac{1}{Q}\right)\right]^{2}\ \mathrm{for}\ \lambda_k>\frac{1}{Q},\qquad \tau_1=\frac{\lambda_1^{*}}{\sum_k \lambda_k^{*}}$',
 'EQ7': r'$\mathrm{ctr}_j=100\times\frac{c_j\,g_j^{2}}{\lambda_1}\ (\%),\qquad \sum_j \mathrm{ctr}_j=100\%$',
 'EQ8': (r'$\mathrm{SES\ quintile}_i=1+\sum_{k=1}^{4}\mathbf{1}\left[\mathrm{SES}_i>q_k\right],\qquad q_1=%s,\ q_2=%s,\ q_3=%s,\ q_4=%s$' % tuple(c)),
}
for k, tex in EQ.items():
    fig = plt.figure(figsize=(0.1, 0.1))
    fig.text(0, 0, tex, fontsize=15)
    fig.savefig(f'fig/{k}.png', dpi=300, bbox_inches='tight', pad_inches=0.06, facecolor='white')
    plt.close(fig)
print('equations written')
