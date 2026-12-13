import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
# (nome, settimane al primo euro, probabilita % di 1000 EUR in 3 mesi, consigliato)
dati = [
 ("Editing / clip a pagamento\nper creator", 2, 55, True),
 ("Bot Discord e plugin\nMinecraft su commissione", 3, 45, True),
 ("Miniature YouTube\na pagamento", 2, 40, False),
 ("Siti web per attività\n(contatti solo online)", 4, 35, False),
 ("Vendere usato\n(Vinted)", 1, 25, False),
 ("Prodotti digitali\nsu Etsy", 5, 20, False),
 ("Campagne pagate a views\n(Content Rewards)", 4, 18, False),
 ("Canale YouTube\nfaceless (video lunghi)", 12, 8, False),
 ("Roblox\n(UGC / giochi)", 12, 5, False),
 ("Shorts / TikTok\npagati dalla piattaforma", 13, 3, False),
 ("Sondaggi e app\n\"guadagna giocando\"", 1, 2, False),
]
off = {"Vendere usato\n(Vinted)":(10,-4),"Sondaggi e app\n\"guadagna giocando\"":(10,0),
 "Miniature YouTube\na pagamento":(-12,-26),"Editing / clip a pagamento\nper creator":(12,-6),
 "Bot Discord e plugin\nMinecraft su commissione":(12,-4),"Siti web per attività\n(contatti solo online)":(12,-6),
 "Campagne pagate a views\n(Content Rewards)":(12,-14),"Prodotti digitali\nsu Etsy":(12,0),
 "Canale YouTube\nfaceless (video lunghi)":(-150,4),"Roblox\n(UGC / giochi)":(-82,0),
 "Shorts / TikTok\npagati dalla piattaforma":(12,0)}
plt.rcParams.update({"font.family":"Inter","font.size":10})
fig, ax = plt.subplots(figsize=(10,6.6), dpi=200)
ax.axhspan(30,62,color="#efefef",zorder=0)
ax.text(17.6,60,"zona buona: probabile entro 3 mesi",ha="right",va="top",color="#666666",fontsize=9)
for n,x,y,c in dati:
    ax.scatter(x,y,s=110,color="#f47230" if c else "#257de0",edgecolor="white",linewidth=2,zorder=3)
    dx,dy = off.get(n,(10,0))
    ax.annotate(n,(x,y),xytext=(dx,dy),textcoords="offset points",fontsize=8.5,color="#191919",
                fontweight="bold" if c else "normal",va="center")
ax.scatter([],[],s=80,color="#f47230",label="consigliato (io scrivo codice/strumenti)")
ax.scatter([],[],s=80,color="#257de0",label="altre strade")
ax.legend(loc="upper right",bbox_to_anchor=(1,0.86),frameon=False,fontsize=9)
ax.set_xlim(0,18); ax.set_ylim(0,62)
ax.set_xlabel("Settimane prima del primo euro",color="#666666")
ax.set_ylabel("Probabilità di arrivare a 1.000 € in 3 mesi (%)",color="#666666")
ax.set_title("Quale strada rende di più, con più probabilità?\nminorenne · tutto online e anonimo · 0 € di spese · pagamenti a un adulto",
             loc="left",fontsize=12,color="#191919")
for s in ["top","right"]: ax.spines[s].set_visible(False)
for s in ["left","bottom"]: ax.spines[s].set_color("#cccccc")
ax.tick_params(colors="#666666"); ax.grid(axis="y",color="#eeeeee",zorder=0)
fig.text(0.01,0.01,"Stime di Claude da ricerche web (dic 2026): guide, listini Fiverr/Upwork/BuiltByBit, dati RPM, regole Etsy/Roblox/Content Rewards. Non sono dati misurati.",fontsize=7,color="#666666")
plt.tight_layout(rect=(0,0.03,1,1))
plt.savefig("/home/user/Post/ricerca/grafico-guadagni.png")
