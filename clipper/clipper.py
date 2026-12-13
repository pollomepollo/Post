#!/usr/bin/env python3
"""
Clipper gratuito: da un video lungo (YouTube, Twitch o file) a Shorts verticali.

  1. scarica il video (yt-dlp)
  2. trascrive l'audio sul tuo computer (Whisper, gratis e offline)
  3. trova i momenti migliori (volume, urla/risate, parole forti, ritmo)
  4. crea Shorts 1080x1920 con sfondo sfocato, titolo e sottotitoli parola per parola

Uso veloce:
  python clipper.py "https://www.twitch.tv/videos/123456789" --streamer Tumblurr
  python clipper.py video_lungo.mp4 --clip 8 --modello small

Poi, se vuoi cambiare titoli o tagli: modifica il file progetto.json creato
nella cartella di output e lancia
  python clipper.py --rigenera output/NOME/progetto.json
"""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# ---------------------------------------------------------------- parole forti
# Parole che di solito indicano un momento "caldo" in una live italiana.
PAROLE_FORTI = [
    "ahah", "haha", "ahahah", "oddio", "madonna", "mamma mia", "aiuto", "no no",
    "noo", "nooo", "ma che", "cosa", "assurdo", "incredibile", "pazzesco",
    "raga", "ragazzi", "guarda", "guardate", "ma sei", "non ci credo", "basta",
    "vai", "vaii", "dai", "daje", "bestia", "pazzo", "folle", "che schifo",
    "sto morendo", "ho vinto", "ho perso", "gg", "clip", "clippate", "oh",
    "zitto", "scusa", "perché", "giuro", "mai", "sempre", "boom", "wow",
]

# Parole da NON usare nei titoli (YouTube limita la monetizzazione).
PAROLE_VIETATE = ["dio", "madonna", "cristo", "cazz", "merda", "vaffan", "stronz", "troia", "puttan", "porc"]

W, H = 1080, 1920


# ---------------------------------------------------------------- utilità
def run(cmd, **kw):
    print("  $", " ".join(str(c) for c in cmd[:6]), "..." if len(cmd) > 6 else "")
    subprocess.run(cmd, check=True, **kw)


def controlla_ffmpeg():
    if not shutil.which("ffmpeg"):
        sys.exit("ERRORE: ffmpeg non trovato. Installalo (vedi README) e riprova.")


def slug(testo, n=40):
    import unicodedata
    testo = unicodedata.normalize("NFKD", testo).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9]+", "-", testo.lower()).strip("-")
    return s[:n].strip("-") or "clip"


# ---------------------------------------------------------------- 1. download
def scarica(sorgente, cartella):
    if os.path.exists(sorgente):
        return Path(sorgente).resolve()
    try:
        import yt_dlp
    except ImportError:
        sys.exit("ERRORE: manca yt-dlp. Esegui: pip install yt-dlp")
    cartella.mkdir(parents=True, exist_ok=True)
    opzioni = {
        "format": "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]/b",
        "merge_output_format": "mp4",
        "outtmpl": str(cartella / "sorgente.%(ext)s"),
        "quiet": False,
    }
    print("[1/4] Scarico il video...")
    with yt_dlp.YoutubeDL(opzioni) as ydl:
        info = ydl.extract_info(sorgente, download=True)
    for f in cartella.glob("sorgente.*"):
        if f.suffix in (".mp4", ".mkv", ".webm"):
            return f
    sys.exit("ERRORE: download non riuscito.")


# ---------------------------------------------------------------- 2. trascrizione
def trascrivi(video, cache, modello, lingua):
    if cache.exists():
        print("[2/4] Trascrizione già fatta, la riuso.")
        return json.loads(cache.read_text(encoding="utf-8"))
    try:
        import whisper
    except ImportError:
        sys.exit("ERRORE: manca Whisper. Esegui: pip install openai-whisper")
    print(f"[2/4] Trascrivo l'audio con Whisper '{modello}' (può volerci un po')...")
    m = whisper.load_model(modello)
    r = m.transcribe(str(video), language=lingua, word_timestamps=True, verbose=False)
    segmenti = []
    for s in r["segments"]:
        parole = [
            {"w": p["word"].strip(), "s": round(p["start"], 2), "e": round(p["end"], 2)}
            for p in s.get("words", []) if p["word"].strip()
        ]
        segmenti.append({"s": s["start"], "e": s["end"], "t": s["text"].strip(), "parole": parole})
    cache.write_text(json.dumps(segmenti, ensure_ascii=False), encoding="utf-8")
    return segmenti


# ---------------------------------------------------------------- 3. momenti migliori
def volume_per_secondo(video):
    """Volume (RMS) di ogni secondo, letto con ffmpeg senza librerie extra."""
    import array
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "8000",
         "-f", "s16le", "-"],
        stdout=subprocess.PIPE, check=True,
    )
    campioni = array.array("h", p.stdout)
    vol = []
    for i in range(0, len(campioni), 8000):
        blocco = campioni[i:i + 8000]
        if not blocco:
            break
        vol.append(math.sqrt(sum(x * x for x in blocco) / len(blocco)))
    # normalizza in z-score
    if not vol:
        return []
    media = sum(vol) / len(vol)
    dev = math.sqrt(sum((v - media) ** 2 for v in vol) / len(vol)) or 1
    return [(v - media) / dev for v in vol]


def punteggio(seg_clip, vol, inizio, fine):
    testo = " ".join(s["t"] for s in seg_clip).lower()
    durata = max(fine - inizio, 1)
    parole = sum(len(s["t"].split()) for s in seg_clip)

    v = vol[int(inizio):int(fine) + 1] or [0]
    picchi = sorted(v, reverse=True)[:max(3, len(v) // 5)]
    p_volume = sum(picchi) / len(picchi)           # quanto si urla/ride nei punti alti
    p_ritmo = min(parole / durata, 4) / 4            # parlato veloce = energia
    p_forti = sum(testo.count(k) for k in PAROLE_FORTI)
    p_punti = testo.count("!") + testo.count("?") * 0.5
    # piccolo bonus se il momento più forte NON è all'inizio (c'è un "build-up")
    pos_max = v.index(max(v)) / max(len(v), 1)
    p_climax = 0.5 if 0.3 < pos_max < 0.9 else 0

    return 1.6 * p_volume + 1.0 * p_ritmo + 0.35 * min(p_forti, 8) + 0.2 * min(p_punti, 6) + p_climax


def titolo_automatico(seg_clip):
    """Prende la frase più breve e incisiva del clip come titolo di partenza."""
    frasi = []
    for s in seg_clip:
        for f in re.split(r"(?<=[.!?])\s+", s["t"]):
            f = f.strip(" .,")
            n = len(f.split())
            if any(v in f.lower() for v in PAROLE_VIETATE):
                continue
            if 2 <= n <= 7:
                bonus = ("?" in f) + ("!" in f) + sum(k in f.lower() for k in PAROLE_FORTI)
                frasi.append((bonus, -abs(n - 4), f))
    if frasi:
        return max(frasi)[2].upper()
    parole = " ".join(s["t"] for s in seg_clip).split()[:5]
    return " ".join(parole).upper().strip(" .,") or "MOMENTO PAZZO"


def trova_momenti(segmenti, vol, quanti, dmin, dmax):
    print("[3/4] Cerco i momenti migliori...")
    candidati = []
    for i in range(len(segmenti)):
        for j in range(i, len(segmenti)):
            inizio = max(segmenti[i]["s"] - 0.3, 0)
            fine = segmenti[j]["e"] + 0.4
            d = fine - inizio
            if d > dmax:
                break
            if d >= dmin:
                seg = segmenti[i:j + 1]
                candidati.append((punteggio(seg, vol, inizio, fine), inizio, fine, i, j))
    candidati.sort(reverse=True)

    scelti = []
    for sc, a, b, i, j in candidati:
        if all(b <= x["inizio"] - 5 or a >= x["fine"] + 5 for x in scelti):
            seg = segmenti[i:j + 1]
            scelti.append({
                "inizio": round(a, 2), "fine": round(b, 2), "punteggio": round(sc, 2),
                "titolo": titolo_automatico(seg),
                "testo": " ".join(s["t"] for s in seg),
            })
        if len(scelti) >= quanti:
            break
    scelti.sort(key=lambda x: -x["punteggio"])
    return scelti


# ---------------------------------------------------------------- 4. montaggio
def t_ass(sec):
    sec = max(sec, 0)
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def esc(t):
    return t.replace("\\", "").replace("{", "(").replace("}", ")")


def crea_ass(clip, segmenti, impostazioni, file_ass):
    font = impostazioni["font"]
    layout = impostazioni["layout"]
    giallo = "&H0000E5FF"   # formato ASS: &HAABBGGRR
    bianco = "&H00FFFFFF"
    rosa = "&H006A1BD6"

    # posizioni verticali (y del centro) a seconda del layout
    if layout == "sfocato":
        y_titolo, y_sub = 420, 1430
    else:
        y_titolo, y_sub = 330, 1350

    righe = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}",
        "WrapStyle: 0", "", "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Titolo,{font},86,{bianco},{bianco},&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,6,3,5,60,60,0,1",
        f"Style: Sub,{font},92,{bianco},{bianco},&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,7,3,5,60,60,0,1",
        f"Style: Firma,{font},44,{bianco},{bianco},&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,5,60,60,0,1",
        f"Style: Badge,{font},40,{bianco},{bianco},{rosa},{rosa},-1,0,0,0,100,100,1,0,3,10,0,5,60,60,0,1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    durata = clip["fine"] - clip["inizio"]
    fine_tutto = t_ass(durata)

    # titolo: due righe, la seconda gialla (come i tuoi Short)
    parole_t = esc(clip["titolo"]).split()
    if len(parole_t) > 2:
        meta = math.ceil(len(parole_t) / 2)
        testo_t = " ".join(parole_t[:meta]) + r"\N{\c" + giallo + "}" + " ".join(parole_t[meta:])
    else:
        testo_t = r"{\c" + giallo + "}" + " ".join(parole_t)
    righe.append(f"Dialogue: 2,0:00:00.00,{fine_tutto},Titolo,,0,0,0,,{{\\pos({W//2},{y_titolo})}}{testo_t}")

    # firma in basso
    if impostazioni["streamer"]:
        righe.append(f"Dialogue: 2,0:00:00.00,{fine_tutto},Firma,,0,0,0,,{{\\pos({W//2},1660)}}{esc(impostazioni['streamer'])} su Twitch")
    if impostazioni["badge"]:
        righe.append(f"Dialogue: 2,0:00:00.00,{fine_tutto},Badge,,0,0,0,,{{\\pos({W//2},1740)}}{esc(impostazioni['badge'].upper())}")

    # sottotitoli parola per parola, gruppi di max 3 parole, parola attuale gialla e più grande
    parole = [p for s in segmenti for p in s["parole"]
              if p["e"] > clip["inizio"] and p["s"] < clip["fine"]]
    gruppi, g = [], []
    for p in parole:
        g.append(p)
        if len(g) == 3 or p["w"].endswith((".", "!", "?", ",")):
            gruppi.append(g)
            g = []
    if g:
        gruppi.append(g)

    for gi, gruppo in enumerate(gruppi):
        fine_gruppo = gruppi[gi + 1][0]["s"] if gi + 1 < len(gruppi) else gruppo[-1]["e"] + 0.3
        for k, p in enumerate(gruppo):
            a = p["s"] - clip["inizio"]
            b = (gruppo[k + 1]["s"] if k + 1 < len(gruppo) else fine_gruppo) - clip["inizio"]
            if b <= a:
                continue
            pezzi = []
            for k2, p2 in enumerate(gruppo):
                w = esc(p2["w"].upper().strip(",."))
                if k2 == k:
                    pezzi.append(r"{\c" + giallo + r"\fscx110\fscy110}" + w + r"{\c" + bianco + r"\fscx100\fscy100}")
                else:
                    pezzi.append(w)
            pop = r"{\fad(0,0)}" if k else r"{\t(0,80,\fscx100\fscy100)\fscx80\fscy80}"
            righe.append(
                f"Dialogue: 1,{t_ass(a)},{t_ass(b)},Sub,,0,0,0,,{{\\pos({W//2},{y_sub})}}{pop}{' '.join(pezzi)}"
            )
    file_ass.write_text("\n".join(righe) + "\n", encoding="utf-8")


def monta(video, clip, segmenti, impostazioni, uscita):
    with tempfile.TemporaryDirectory() as tmp:
        crea_ass(clip, segmenti, impostazioni, Path(tmp) / "sub.ass")
        if impostazioni["layout"] == "sfocato":
            filtro = (
                f"[0:v]split[a][b];"
                f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                f"scale={W//4}:{H//4},gblur=sigma=12,scale={W}:{H},eq=brightness=-0.12:saturation=1.3[bg];"
                f"[b]scale={W}:-2[fg];"
                f"[bg][fg]overlay=(W-w)/2:(H-h)/2,ass=sub.ass,setsar=1[v]"
            )
        else:  # ritaglio al centro, schermo pieno
            filtro = (
                f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                f"ass=sub.ass,setsar=1[v]"
            )
        run([
            "ffmpeg", "-v", "error", "-stats", "-y",
            "-ss", str(clip["inizio"]), "-i", str(video), "-t", str(clip["fine"] - clip["inizio"]),
            "-filter_complex", filtro, "-map", "[v]", "-map", "0:a?",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30",
            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
            str(Path(uscita).resolve()),
        ], cwd=tmp)


def monta_tutti(progetto, file_progetto):
    cartella = file_progetto.parent
    segmenti = json.loads((cartella / "trascrizione.json").read_text(encoding="utf-8"))
    imp = progetto["impostazioni"]
    print(f"[4/4] Creo {len(progetto['clip'])} Shorts...")
    for n, clip in enumerate(progetto["clip"], 1):
        nome = cartella / f"{n:02d}-{slug(clip['titolo'])}.mp4"
        print(f"  -> {nome.name}  ({clip['inizio']:.0f}s - {clip['fine']:.0f}s, titolo: {clip['titolo']})")
        monta(progetto["video"], clip, segmenti, imp, nome)
    print(f"\nFatto! Trovi gli Shorts in: {cartella.resolve()}")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Clipper gratuito: video lungo -> Shorts")
    ap.add_argument("sorgente", nargs="?", help="link YouTube/Twitch oppure file video")
    ap.add_argument("--rigenera", help="rimonta gli Shorts da un progetto.json modificato a mano")
    ap.add_argument("--clip", type=int, default=5, help="quanti Shorts creare (default 5)")
    ap.add_argument("--min", type=float, default=15, help="durata minima in secondi (default 15)")
    ap.add_argument("--max", type=float, default=45, help="durata massima in secondi (default 45)")
    ap.add_argument("--modello", default="small",
                    help="modello Whisper: tiny, base, small, medium (più grande = più preciso e lento)")
    ap.add_argument("--lingua", default="it")
    ap.add_argument("--layout", choices=["sfocato", "pieno"], default="sfocato",
                    help="sfocato = video intero con sfondo sfocato; pieno = ritaglio verticale")
    ap.add_argument("--streamer", default="", help="nome mostrato in basso ('X su Twitch')")
    ap.add_argument("--badge", default="LIVE PAZZE", help="scritta nel riquadro rosa ('' per toglierla)")
    ap.add_argument("--font", default="Arial")
    ap.add_argument("--solo-trova", action="store_true",
                    help="trova i momenti e scrive progetto.json senza montare")
    ap.add_argument("--uscita", default="output")
    a = ap.parse_args()
    controlla_ffmpeg()

    if a.rigenera:
        f = Path(a.rigenera)
        monta_tutti(json.loads(f.read_text(encoding="utf-8")), f)
        return
    if not a.sorgente:
        ap.error("serve un link o un file video (oppure --rigenera progetto.json)")

    nome = slug(Path(a.sorgente).stem if os.path.exists(a.sorgente) else a.sorgente.rstrip("/").split("/")[-1].split("=")[-1])
    cartella = Path(a.uscita) / nome
    cartella.mkdir(parents=True, exist_ok=True)

    video = scarica(a.sorgente, cartella)
    segmenti = trascrivi(video, cartella / "trascrizione.json", a.modello, a.lingua)
    vol = volume_per_secondo(video)
    momenti = trova_momenti(segmenti, vol, a.clip, a.min, a.max)
    if not momenti:
        sys.exit("Nessun momento trovato: prova a ridurre --min o aumentare --max.")

    progetto = {
        "video": str(Path(video).resolve()),
        "impostazioni": {"layout": a.layout, "streamer": a.streamer, "badge": a.badge, "font": a.font},
        "clip": momenti,
    }
    file_progetto = cartella / "progetto.json"
    file_progetto.write_text(json.dumps(progetto, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  Momenti salvati in {file_progetto} (puoi modificare titoli e tempi)")
    for m in momenti:
        print(f"   {m['punteggio']:5.2f}  {m['inizio']:7.1f}s  {m['titolo']}")

    if not a.solo_trova:
        monta_tutti(progetto, file_progetto)


if __name__ == "__main__":
    main()
