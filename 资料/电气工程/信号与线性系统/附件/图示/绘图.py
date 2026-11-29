from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import rcParams
rcParams.update({'font.sans-serif':['Microsoft YaHei'],'axes.unicode_minus':False,'svg.fonttype':'none','font.size':13})
out=Path(__file__).parent
fig,ax=plt.subplots(1,2,figsize=(10,2.9),constrained_layout=True)
ax[0].plot([-3,-2,-2,0,2,3],[0,0,1,1,0,0],color='#006D77',lw=2);ax[0].set_title('原信号 f(t)');ax[0].set_xticks([-2,0,2]);ax[0].set_yticks([0,1]);ax[0].set_xlabel('时间 t')
ax[1].plot([-4,-3,-2,-1,-1,0],[0,0,1,1,0,0],color='#006D77',lw=2);ax[1].set_title('变换后 f(-2t-4)');ax[1].set_xticks([-3,-2,-1,0]);ax[1].set_yticks([0,1]);ax[1].set_xlabel('时间 t')
for a in ax:a.axhline(0,c='#1B365D',lw=.8);a.set_ylim(-.15,1.3);a.grid(alpha=.2);a.set_ylabel('幅值');a.spines[['top','right']].set_visible(False)
fig.savefig(out/'时域变换.svg');plt.close(fig)
fig,axs=plt.subplots(3,1,figsize=(10,4.2),constrained_layout=True)
for ax,ratio,label in zip(axs,[4,1.5,1],['采样角频率 = 4 倍原角频率','采样角频率 = 1.5 倍原角频率','采样角频率 = 1 倍原角频率']):
 n=np.arange(0,9);ys=np.cos(2*np.pi*n/ratio); ax.stem(n,ys,linefmt='#006D77',markerfmt='o',basefmt=' ');ax.axhline(0,c='#1B365D',lw=.8);ax.set_xticks(range(9));ax.set_yticks([-1,0,1]);ax.set_ylim(-1.25,1.4);ax.set_title(label,fontsize=13);ax.grid(alpha=.15);ax.set_ylabel('幅值 / A');ax.spines[['top','right']].set_visible(False)
axs[-1].set_xlabel('样本序号 n');fig.savefig(out/'采样样值比较.svg');plt.close(fig)
