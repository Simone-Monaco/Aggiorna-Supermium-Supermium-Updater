# -*- coding: utf-8 -*-
"""Centro di controllo, impostazioni, backup preferiti e icone."""
import html, json, os, re, subprocess, tempfile, time, webbrowser
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import xml.etree.ElementTree as ET

DATI = os.path.join(os.environ.get("APPDATA", "."), "AggiornaSupermium")
CONFIG = os.path.join(DATI, "config.json")
PREDEFINITE = {"ore": 1, "avvio": True, "backup": True, "tema": "predefinito"}
TEMI = ("predefinito", "classico", "aero")
finestra = None


def leggi():
    c = dict(PREDEFINITE)
    try:
        with open(CONFIG) as f:
            c.update(json.load(f))
    except (OSError, ValueError):
        pass
    if c.get("tema") not in TEMI:
        c["tema"] = "predefinito"
    return c


def scrivi(c):
    os.makedirs(DATI, exist_ok=True)
    with open(CONFIG, "w") as f:
        json.dump(c, f)


def applica_stile_centro(finestra_ctrl, tema):
    stile = ttk.Style(finestra_ctrl)
    if tema == "classico":
        for nome in ("clam", "alt", "default"):
            if nome in stile.theme_names():
                stile.theme_use(nome)
                break
        finestra_ctrl.configure(bg="#f0f0f0")
        stile.configure(".", background="#f0f0f0", foreground="#111111", font=("Segoe UI", 9))
        stile.configure("TFrame", background="#f0f0f0")
        stile.configure("TLabel", background="#f0f0f0", foreground="#111111")
        stile.configure("TCheckbutton", background="#f0f0f0", foreground="#111111")
        stile.configure("TButton", background="#e1e1e1", foreground="#111111", padding=4)
        stile.map("TButton", background=[("active", "#d0d0d0")])
        stile.configure("TNotebook", background="#e6e6e6")
        stile.configure("TNotebook.Tab", background="#dcdcdc", foreground="#111111", padding=(8, 3))
        stile.map("TNotebook.Tab", background=[("selected", "#ffffff")])
    elif tema == "aero":
        for nome in ("vista", "xpnative", "winnative", "default"):
            if nome in stile.theme_names():
                stile.theme_use(nome)
                break
        finestra_ctrl.configure(bg="#dce9f7")
    else:
        for nome in ("clam", "alt", "default"):
            if nome in stile.theme_names():
                stile.theme_use(nome)
                break
        finestra_ctrl.configure(bg="#cfe8c8")
        stile.configure(".", background="#d8eed2", foreground="#0d2612", font=("Segoe UI", 9))
        stile.configure("TFrame", background="#d8eed2")
        stile.configure("TLabel", background="#d8eed2", foreground="#0d2612")
        stile.configure("TCheckbutton", background="#d8eed2", foreground="#0d2612")
        stile.configure("TButton", background="#9fd48e", foreground="#0b2410", padding=4)
        stile.map("TButton", background=[("active", "#86c473")])
        stile.configure("TNotebook", background="#c2e2b8")
        stile.configure("TNotebook.Tab", background="#b4dc9e", foreground="#0d2612", padding=(8, 3))
        stile.map("TNotebook.Tab", background=[("selected", "#eaf7e6")])


def _html(nodo):
    if nodo.get("type") == "url":
        return '<DT><A HREF="%s">%s</A>\n' % (html.escape(nodo.get("url", "")),
                                              html.escape(nodo.get("name", "")))
    return "<DT><H3>%s</H3>\n<DL><p>\n%s</DL><p>\n" % (
        html.escape(nodo.get("name", "")),
        "".join(_html(n) for n in nodo.get("children", [])))


def salva_preferiti():
    """Salva i preferiti di ogni profilo in HTML. Restituisce i file creati."""
    base = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Supermium", "User Data")
    creati = []
    if not os.path.isdir(base):
        return creati
    for profilo in os.listdir(base):
        origine = os.path.join(base, profilo, "Bookmarks")
        if not os.path.isfile(origine):
            continue
        with open(origine, encoding="utf-8") as f:
            radici = json.load(f)["roots"]
        os.makedirs(os.path.join(DATI, "preferiti"), exist_ok=True)
        meta = os.path.join(DATI, "preferiti", "%s_%s.html" % (
            profilo.replace(" ", "_"), time.strftime("%Y%m%d_%H%M%S")))
        with open(meta, "w", encoding="utf-8") as f:
            f.write('<!DOCTYPE NETSCAPE-Bookmark-file-1>\n<META HTTP-EQUIV="Content-Type" '
                    'CONTENT="text/html; charset=UTF-8">\n<DL><p>\n')
            f.write("".join(_html(n) for n in radici.values() if isinstance(n, dict)))
            f.write("</DL><p>\n")
        creati.append(meta)
    return creati


def cambia_icona(icona):
    """Cambia l'icona dei collegamenti a Supermium sul desktop. None = originale."""
    nuova = 'l.TargetPath & ",0"' if icona is None else '"%s,0"' % icona
    esito = os.path.join(tempfile.gettempdir(), "icona_esito.txt")
    codice = '''On Error Resume Next
Set s = CreateObject("WScript.Shell")
Set fs = CreateObject("Scripting.FileSystemObject")
n = 0
For Each d In Array(s.SpecialFolders("Desktop"), s.SpecialFolders("AllUsersDesktop"))
  For Each f In fs.GetFolder(d).Files
    If LCase(fs.GetExtensionName(f.Name)) = "lnk" Then
      Set l = s.CreateShortcut(f.Path)
      If InStr(LCase(l.TargetPath), "supermium") > 0 And LCase(Right(l.TargetPath, 10)) = "chrome.exe" Then
        Err.Clear
        l.IconLocation = %s
        l.Save
        If Err.Number = 0 Then n = n + 1
      End If
    End If
  Next
Next
fs.CreateTextFile("%s", True).Write n
''' % (nuova, esito)
    script = os.path.join(tempfile.gettempdir(), "icona.vbs")
    with open(script, "w", encoding="utf-16") as f:
        f.write(codice)
    subprocess.call(["wscript.exe", "//B", script])
    with open(esito) as f:
        return int(f.read() or 0)


def icona_di_chrome():
    for var in ("PROGRAMFILES", "ProgramW6432", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        p = os.path.join(os.environ.get(var, ""), "Google", "Chrome", "Application", "chrome.exe")
        if os.environ.get(var) and os.path.isfile(p):
            return p


def apri(radice, app):
    """Apre il centro di controllo. app = funzioni del programma principale."""
    global finestra
    f = finestra = tk.Toplevel(radice)
    f.title("Centro di controllo Supermium")
    f.geometry("560x400")
    schede = ttk.Notebook(f)
    schede.pack(fill="both", expand=True, padx=8, pady=8)
    notizie, opzioni, browser = [ttk.Frame(schede, padding=10) for _ in range(3)]
    for quadro, nome in ((notizie, "Notizie (feed)"), (opzioni, "Impostazioni"), (browser, "Supermium")):
        schede.add(quadro, text=nome)

    c = leggi()
    applica_stile_centro(f, c.get("tema", "predefinito"))

    # notizie: elenco in alto, pulsanti in basso
    elenco = tk.Listbox(notizie, font=("Segoe UI", 9))
    elenco.pack(fill="both", expand=True)
    link = []

    def aggiorna_feed():
        elenco.delete(0, "end")
        del link[:]
        ns = "{http://www.w3.org/2005/Atom}"
        try:
            for v in ET.fromstring(app["apri"](app["FEED"]).read()).findall(ns + "entry"):
                link.append(v.find(ns + "link").get("href"))
                elenco.insert("end", "%s   %s" % (v.findtext(ns + "updated")[:10],
                                                  v.findtext(ns + "title")))
        except Exception as e:
            elenco.insert("end", "Feed non raggiungibile: %s" % e)

    def leggi_voce(*_):
        s = elenco.curselection()
        if s and s[0] < len(link):
            webbrowser.open(link[s[0]])

    elenco.bind("<Double-Button-1>", leggi_voce)
    riga = ttk.Frame(notizie)
    riga.pack(fill="x", pady=(8, 0))
    for testo, azione in (("Ricarica", aggiorna_feed), ("Leggi", leggi_voce),
                          ("Controlla aggiornamenti", lambda: app["controllo_manuale"](radice))):
        ttk.Button(riga, text=testo, command=azione).pack(side="left", padx=(0, 6))

    ore = tk.StringVar(value=str(c["ore"]))
    avvio = tk.BooleanVar(value=c["avvio"])
    backup = tk.BooleanVar(value=c["backup"])
    tema = tk.StringVar(value=c.get("tema", "predefinito"))

    ttk.Label(opzioni, text="Controlla il feed ogni (ore):").pack(anchor="w")
    ttk.Combobox(opzioni, textvariable=ore, values=("1", "3", "6", "12", "24"),
                 state="readonly", width=6).pack(anchor="w", pady=(2, 10))
    ttk.Checkbutton(opzioni, text="Avvia all'accesso di Windows", variable=avvio).pack(anchor="w")
    ttk.Checkbutton(opzioni, text="Salva i preferiti prima di aggiornare", variable=backup).pack(anchor="w")

    ttk.Label(opzioni, text="Tema:").pack(anchor="w", pady=(8, 0))
    ttk.Combobox(opzioni, textvariable=tema, values=TEMI,
                 state="readonly", width=16).pack(anchor="w", pady=(2, 10))

    def salva():
        nuovo_tema = tema.get() if tema.get() in TEMI else "predefinito"
        scrivi({
            "ore": int(ore.get()),
            "avvio": avvio.get(),
            "backup": backup.get(),
            "tema": nuovo_tema,
        })
        applica_stile_centro(f, nuovo_tema)
        app["registra_avvio"]()
        messagebox.showinfo("Impostazioni", "Impostazioni salvate.", parent=f)

    ttk.Button(opzioni, text="Salva", command=salva).pack(anchor="w", pady=12)

    def esporta():
        try:
            n = salva_preferiti()
            testo = "Salvati:\n" + "\n".join(n) if n else "Non ho trovato preferiti."
        except Exception as e:
            testo = "Non riuscito: %s" % e
        messagebox.showinfo("Preferiti", testo, parent=f)

    def icona(percorso):
        try:
            n = cambia_icona(percorso)
            testo = ("Collegamenti modificati: %d" % n if n else
                     "Nessun collegamento modificato. Serve un collegamento a Supermium sul desktop "
                     "(quelli per tutti gli utenti richiedono l'amministratore).")
        except Exception as e:
            testo = "Non riuscito: %s" % e
        messagebox.showinfo("Icona", testo, parent=f)

    def scegli():
        p = filedialog.askopenfilename(parent=f, filetypes=[("Icone", "*.ico *.exe")])
        if p:
            icona(os.path.normpath(p))

    def da_chrome():
        p = icona_di_chrome()
        if p:
            icona(p)
        else:
            messagebox.showinfo("Icona", "Chrome non è installato: scegli un file .ico.", parent=f)

    for testo, azione in (("Salva i preferiti adesso", esporta),
                          ("Usa l'icona di Chrome", da_chrome),
                          ("Scegli un'altra icona...", scegli),
                          ("Ripristina l'icona originale", lambda: icona(None))):
        ttk.Button(browser, text=testo, command=azione, width=32).pack(anchor="w", pady=4)

    f.after(100, aggiorna_feed)
    return f