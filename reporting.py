"""Presentation helpers shared by the two report views of this project."""
import csv
import json
from pathlib import Path
from html import escape
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import MaxNLocator
BG="#f0f4f8"; INK="#10243a"; MUTED="#536779"; BLUE="#16688c"; TEAL="#087e77"; GOLD="#d18a27"; RED="#b34e50"; GRID="#dce5ec"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"text.color":INK,
                     "axes.labelcolor":MUTED,"xtick.color":MUTED,"ytick.color":MUTED,
                     "axes.edgecolor":GRID,"axes.titleweight":"bold","axes.titlesize":12})
def page(title,subtitle,metrics=()):
    fig=plt.figure(figsize=(13.5,8),facecolor=BG)
    fig.text(.055,.928,title,fontsize=23,weight="bold")
    fig.text(.055,.882,subtitle,fontsize=11,color=MUTED)
    if metrics:
        n=len(metrics); width=.89/n
        for i,(label,value,detail) in enumerate(metrics):
            x=.055+i*width
            box=FancyBboxPatch((x,.70),width-.013,.135,boxstyle="round,pad=0.008,rounding_size=.012",
                               transform=fig.transFigure,facecolor="white",edgecolor=GRID,lw=.9)
            fig.add_artist(box)
            fig.text(x+.015,.80,label,fontsize=10,color=MUTED)
            fig.text(x+.015,.753,str(value),fontsize=21,weight="bold")
            fig.text(x+.015,.718,detail,fontsize=9,color=MUTED)
    fig.text(.055,.045,"Synthetic data • Educational portfolio demonstration",fontsize=9,color=MUTED)
    return fig
def panel(fig,rect,title,ylabel=""):
    ax=fig.add_axes(rect,facecolor="white")
    ax.set_title(title,loc="left",pad=12)
    ax.set_ylabel(ylabel); ax.grid(axis="y",color=GRID,alpha=.65); ax.set_axisbelow(True)
    ax.spines[["top","right"]].set_visible(False)
    return ax
def save(fig,path):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(path,dpi=115,facecolor=BG);plt.close(fig)
def csv_file(path,rows,fields=None):
    rows=list(rows);path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fields=fields or list(rows[0]) if rows else fields or []
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(rows)
def json_file(path,obj):
    Path(path).write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n",encoding="utf-8")
def html_report(out,title,subtitle,metrics,views,files,notes):
    # Self-contained layout with actual report images plus downloadable generated files.
    cards="".join('<div class="metric"><small>'+escape(str(k))+'</small><strong>'+escape(str(v))+'</strong><span>'+escape(str(d))+'</span></div>' for k,v,d in metrics)
    pictures="".join('<section><h2>'+escape(label)+'</h2><a href="'+escape(name,quote=True)+'"><img src="'+escape(name,quote=True)+'" alt="'+escape(label,quote=True)+'"></a></section>' for label,name in views)
    links="".join('<a class="download" href="'+escape(f,quote=True)+'" download>'+escape(f)+'</a>' for f in files)
    content='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'''+escape(title)+'''</title><style>
    *{box-sizing:border-box} body{margin:0;background:#f0f4f8;color:#10243a;font:15px system-ui,sans-serif} header{background:#10243a;color:white;padding:28px 6vw} main{max-width:1240px;margin:auto;padding:26px} h1{margin:0 0 8px;font-size:28px} p{line-height:1.55;color:#536779} header p{color:#dce5ec;margin:0} .metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px} .metric,section{background:white;border:1px solid #dce5ec;border-radius:12px;padding:18px} .metric small,.metric span{display:block;color:#536779}.metric strong{display:block;font-size:25px;margin:7px 0} section{margin-top:22px} h2{font-size:19px;margin-top:0} img{width:100%;display:block;border-radius:6px} .download{display:inline-block;margin:0 10px 10px 0;padding:9px 12px;background:#e1f1f5;color:#125a71;border-radius:7px;text-decoration:none;font-weight:600} footer{margin-top:25px;padding:16px 0;color:#536779;font-size:13px}
    </style></head><body><header><h1>'''+escape(title)+'''</h1><p>'''+escape(subtitle)+'''</p></header><main><div class="metrics">'''+cards+'''</div>'''+pictures+'''<section><h2>Report downloads</h2>'''+links+'''<p>'''+escape(notes)+'''</p></section><footer>All examples use synthetic data. Educational demonstration only.</footer></main></body></html>'''
    (Path(out)/"index.html").write_text(content,encoding="utf-8")
