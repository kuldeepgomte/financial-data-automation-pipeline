"""Run a financial data ingestion pipeline and export operational dashboards."""
import argparse
from pathlib import Path
from collections import Counter
from pipeline import seed,ingest,read_reports
from reporting import *
ROOT=Path(__file__).resolve().parent
def run(path,out,db,repeat=False):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);db=Path(db);db.parent.mkdir(parents=True,exist_ok=True)
    first=ingest(path,db)
    if repeat:ingest(path,db)
    daily,channels,runs,rejects=read_reports(db);total=sum(r["transactions"] for r in daily);amount=sum(r["settled_paise"] for r in daily)/100
    m=[("Unique records",f"{total:,}","Stored in SQLite"),
       ("Latest batch inserted",f'{runs[-1]["inserted"]:,}',f'Run #{runs[-1]["id"]}'),
       ("Settled volume",f'₹{amount/1e6:.2f}m',"Excludes pending/reversed"),
       ("Latest-batch rejects",runs[-1]["rejected"],"Quarantined with reason")]
    subtitle="CSV validation  →  SQLite  →  operational reporting  |  INR / synthetic transactions"
    fig=page("Financial data automation",subtitle,m)
    ax=panel(fig,[.075,.17,.52,.43],"Daily settled volume","INR lakh")
    xs=list(range(len(daily)));vals=[d["settled_paise"]/1e7 for d in daily]
    ax.plot(xs,vals,marker="o",color=BLUE,lw=2.5);ax.fill_between(xs,vals,color="#c8e5ed",alpha=.6)
    ax.set_xticks(xs[::2],[daily[i]["date"][5:] for i in xs[::2]],rotation=35,ha="right")
    ax=panel(fig,[.67,.17,.25,.43],"Records by channel","Count")
    labels=[x["channel"] for x in channels];counts=[x["transactions"] for x in channels]
    ax.bar(labels,counts,color=[TEAL,BLUE,GOLD][:len(labels)]);ax.set_ylim(0,max([1]+counts)*1.22)
    for i,n in enumerate(counts):ax.text(i,n+max([1]+counts)*.025,str(n),ha="center",weight="bold")
    save(fig,out/"dashboard.png")
    latest=runs[-1]
    fig=page("Data quality & run audit",f"{latest['source']}  |  Latest run #{latest['id']}  |  SHA-256 prefix {latest['sha256'][:12]}",
             [("Input rows",latest["input_count"],"Latest run"),("Exact duplicates",latest["duplicates"],"Skipped, not reinserted"),("Rejected rows",latest["rejected"],"Source row recorded"),("Runs",len(runs),"Database audit trail")])
    ax=panel(fig,[.075,.17,.40,.43],"Batch outcomes","Rows")
    latest_runs=runs[-6:];xx=list(range(len(latest_runs)));bottom=[0]*len(xx)
    for key,col,label in [("inserted",TEAL,"Inserted"),("duplicates",GOLD,"Exact duplicate"),("rejected",RED,"Rejected")]:
        v=[r[key] for r in latest_runs];ax.bar(xx,v,bottom=bottom,label=label,color=col,width=.55);bottom=[a+b for a,b in zip(bottom,v)]
    ax.set_xticks(xx,[f"Run {r['id']}" for r in latest_runs]);ax.legend(loc="upper center",bbox_to_anchor=(.5,-.1),ncol=3,fontsize=8,frameon=False)
    ax=fig.add_axes([.55,.17,.38,.43]);ax.axis("off");ax.set_title("Latest-run quarantine reasons",loc="left",pad=12)
    c=Counter(r["reason"] for r in rejects if r["run_id"]==latest["id"])
    table=ax.table(cellText=[[k,n] for k,n in c.items()] or [["None",0]],colLabels=["Reason","Rows"],colWidths=[.82,.18],
                   cellLoc="left",bbox=[0,.17,1,.76]);table.auto_set_font_size(False);table.set_fontsize(8.5)
    for (i,j),cell in table.get_celld().items():
        cell.set_edgecolor(GRID);cell.set_facecolor("#e2edf4" if i==0 else "white" if i%2 else "#f8fafc")
        if i==0:cell.set_text_props(weight="bold")
    ax.text(0,.06,"Control: input = inserted + duplicates + rejected",transform=ax.transAxes,fontsize=9,color=MUTED)
    save(fig,out/"data-quality.png")
    csv_file(out/"daily_report.csv",[{**r,"settled_inr":r["settled_paise"]/100} for r in daily],["date","transactions","settled_inr"])
    csv_file(out/"channel_report.csv",[{**r,"settled_inr":r["settled_paise"]/100} for r in channels],["channel","transactions","settled_inr"])
    csv_file(out/"run_log.csv",runs);csv_file(out/"quarantine.csv",rejects,["run_id","row_number","transaction_id","reason"])
    json_file(out/"summary.json",dict(unique_records=total,settled_volume_inr=amount,latest_run=latest))
    html_report(out,"Financial data automation pipeline",subtitle,m,[("Daily volume and channel metrics","dashboard.png"),("Data-quality and audit trail","data-quality.png")],["daily_report.csv","channel_report.csv","run_log.csv","quarantine.csv","summary.json"],"The transaction ID is unique; exact replays are skipped and conflicting IDs are quarantined. Amounts are stored as integer paise. No bank APIs or credentials are used.")
    return first
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--input",type=Path,default=ROOT/"data/payments.csv");p.add_argument("--out",type=Path,default=ROOT/"output");p.add_argument("--db",type=Path);p.add_argument("--generate",action="store_true",help="Regenerate the synthetic CSV");p.add_argument("--replay",action="store_true",help="Run the exact file twice")
    x=p.parse_args()
    if x.generate:seed(x.input)
    r=run(x.input,x.out,x.db or x.out/"payments.sqlite3",x.replay);print(f"Run {r['run_id']}: {r['inserted']} inserted, {r['duplicates']} duplicates, {r['rejected']} rejected. Reports: {x.out}")
