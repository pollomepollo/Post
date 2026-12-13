# Clipper gratuito – Live Pazze

Fa la stessa cosa dei siti tipo Viblo / Opus Clip, ma **gratis per sempre**,
**senza account, senza limiti, senza filigrane**: tutto gira sul tuo computer.

Link della live (YouTube o Twitch) ➜ trascrizione automatica ➜ trova i momenti migliori ➜
Shorts 1080×1920 già pronti, con sfondo sfocato, titolo bianco/giallo, sottotitoli parola
per parola, "Nome su Twitch" e il riquadro **LIVE PAZZE** (lo stesso stile dei tuoi Short).

## Installazione (una volta sola, ~10 minuti)

1. **Python** – scaricalo da python.org (su Windows spunta *"Add Python to PATH"*).
2. **ffmpeg** – su Windows apri il terminale e scrivi: `winget install ffmpeg`
   (su Mac: `brew install ffmpeg`).
3. Nella cartella `clipper` apri il terminale e scrivi:
   ```
   pip install -r requirements.txt
   ```

Tutto gratuito e open source. La prima volta Whisper scarica il "modello" della voce (~500 MB).

## Uso

Su Windows: **doppio clic su `avvia.bat`**, incolla il link, scrivi il nome dello streamer.

Oppure dal terminale:
```
python clipper.py "https://www.twitch.tv/videos/123456789" --streamer Tumblurr
python clipper.py live_registrata.mp4 --clip 8 --max 40
```

Gli Shorts finiscono in `output/<nome-video>/`.

### Cambiare titoli o tagli
Nella stessa cartella trovi `progetto.json`: apri con il Blocco note, cambia `titolo`,
`inizio` o `fine` (in secondi) e rimonta:
```
python clipper.py --rigenera output/<nome-video>/progetto.json
```
Consiglio: lascia trovare i momenti alla macchina, ma **i titoli scrivili tu** – è la cosa che
fa più differenza nelle visualizzazioni.

### Opzioni utili
| opzione | cosa fa |
|---|---|
| `--clip 8` | quanti Shorts creare (default 5) |
| `--min 15 --max 45` | durata minima e massima in secondi |
| `--modello base` | più veloce ma sbaglia di più. `small` (default) è un buon compromesso, `medium` più preciso ma lento |
| `--layout faccia` | (predefinito) facecam in alto, gioco sotto, sottotitoli in mezzo |
| `--faccia 20,180,180,128` | posizione della facecam se quella automatica sbaglia (guarda `facecam-anteprima.jpg`) |
| `--layout sfocato` | video intero al centro con sfondo sfocato |
| `--layout pieno` | ritaglio verticale a tutto schermo |
| `--badge ""` | toglie il riquadro LIVE PAZZE |
| `--solo-trova` | trova i momenti e scrive `progetto.json` senza montare |

### Quanto ci mette?
Su un PC normale senza scheda video la trascrizione richiede circa 1/3 della durata del
video con `small` (una live di 3 ore ≈ 1 ora). Conviene scaricare solo il pezzo che ti
interessa, oppure usare `--modello base`. Con una scheda video NVIDIA è molto più veloce.

## Come sceglie i momenti
Per ogni pezzo da 15–45 secondi calcola un punteggio con: picchi di volume (urla, risate),
velocità del parlato, parole "forti" (oddio, aiuto, ma che, non ci credo…), punti
esclamativi/domande e se c'è un "climax" a metà. Prende i migliori senza sovrapposizioni.

## Attenzione (importante per guadagnare davvero)
- Il video che hai visto è una **pubblicità** di Viblo: i 41.000 $/mese sono casi rarissimi.
  YouTube Shorts paga poco (spesso 0,02–0,10 € ogni 1.000 visualizzazioni in Italia).
- **Clippa solo streamer che te lo permettono** (molti hanno un programma clipper o accettano
  volentieri). Caricare contenuti altrui senza permesso porta a strike per copyright.
- YouTube può negare la monetizzazione per "contenuti riutilizzati": titoli tuoi, sottotitoli
  e tagli fatti bene aiutano a mostrare che c'è un lavoro di montaggio.

## Usarlo anche fuori da YouTube
- **TikTok**: per il programma a pagamento (Creator Rewards) contano solo video **oltre 1 minuto**:
  `python clipper.py LINK --min 61 --max 90`
- **Instagram Reels / Facebook**: carica gli stessi file, vanno bene così.
- **Campagne a visualizzazioni** (es. Content Rewards): leggi le regole della campagna (durata,
  testo, hashtag) e imposta `--min/--max` e `--badge ""` se chiedono niente loghi tuoi.
