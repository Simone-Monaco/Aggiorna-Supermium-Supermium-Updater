# -*- coding: utf-8 -*-
"""Centro di controllo, impostazioni, backup preferiti e icone."""
import html, json, os, subprocess, sys, tempfile, time, webbrowser
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import xml.etree.ElementTree as ET

DATI = os.path.join(os.environ.get("APPDATA", "."), "AggiornaSupermium")
CONFIG = os.path.join(DATI, "config.json")
PREDEFINITE = {"ore": 1, "avvio": True, "backup": True, "tema": "predefinito", "lingua": "it"}
TEMI = ("predefinito", "classico", "aero", "flat")
LINGUE = ("it", "en")

TESTI = {
    "it": {
        "titolo_app": "Aggiorna Supermium",
        "titolo_centro": "Aggiorna Supermium v2.1",
        "scheda_notizie": "Notizie (feed)",
        "scheda_impostazioni": "Impostazioni",
        "scheda_supermium": "Supermium",
        "ricarica": "Ricarica",
        "leggi": "Leggi",
        "controlla_aggiornamenti": "Controlla aggiornamenti",
        "controlla_app": "Controlla aggiornamenti del programma",
        "app_aggiornato": "Il programma e' gia' aggiornato.\nVersione attuale: ",
        "app_nuova_versione": (
            "E' disponibile una nuova versione del programma.\n"
            "Attuale: %s\nNuova: %s\n\nVuoi aprire la pagina di download su GitHub?\n%s"
        ),
        "app_controllo_errore": "Controllo aggiornamenti del programma non riuscito:\n",
        "feed_errore": "Feed non raggiungibile: %s",
        "ore_label": "Controlla il feed ogni (ore):",
        "avvio_label": "Avvia all'accesso di Windows",
        "backup_label": "Salva i preferiti prima di aggiornare",
        "tema_label": "Tema:",
        "lingua_label": "Lingua:",
        "lingua_it": "Italiano",
        "lingua_en": "English",
        "salva": "Salva",
        "impostazioni_titolo": "Impostazioni",
        "impostazioni_salvate": "Impostazioni salvate.",
        "salva_preferiti_ora": "Salva i preferiti adesso",
        "preferiti_titolo": "Preferiti",
        "preferiti_salvati": "Salvati:\n%s",
        "preferiti_nessuno": "Non ho trovato preferiti.",
        "non_riuscito": "Non riuscito: %s",
        "usa_icona_chrome": "Usa l'icona di Chrome",
        "scegli_icona": "Scegli un'altra icona...",
        "ripristina_icona": "Ripristina l'icona originale",
        "icona_titolo": "Icona",
        "icona_modificati": "Collegamenti modificati: %d",
        "icona_nessuno": (
            "Nessun collegamento modificato. Serve un collegamento a Supermium sul desktop "
            "(quelli per tutti gli utenti richiedono l'amministratore)."
        ),
        "chrome_mancante": "Chrome non è installato: scegli un file .ico.",
        "filtro_icone": "Icone",
        "titolo_avviso": "Aggiorna Supermium",
        "non_aggiornato": "Il browser non e' aggiornato",
        "installata": "Installata: ",
        "disponibile": "Disponibile: ",
        "aggiorna_ora": "Aggiorna ora",
        "piu_tardi": "Piu' tardi",
        "download_titolo": "Download di Supermium",
        "connessione": "Connessione...",
        "scaricati": "Scaricati %.1f di %.1f MB",
        "nessun_aggiornamento": "Nessun aggiornamento da installare.\nVersione installata: ",
        "non_trovato": "Non trovo Supermium installato su questo computer.",
        "chiudi_supermium": "Chiudi Supermium, poi premi OK.",
        "backup_errore": "Backup dei preferiti non riuscito:\n%s\n\nInstallare lo stesso?",
        "install_ok": "L'installazione e' andata a buon fine?",
        "controllo_errore": "Controllo non riuscito:\n",
        "aggiorn_errore": "Aggiornamento non riuscito:\n",
        "installer_non_trovato": "Non trovo il programma di installazione. Controlla a mano:\n",
        "file_corrotto": "Il file scaricato e' incompleto o alterato. Non lo avvio.",
        "permesso_negato": "Installazione non avviata (permesso negato o annullato).",
        "versione_prova": "Versione di prova",
        "menu_info": "Informazioni",
        "info_titolo": "Informazioni su %s",
        "info_testo": "%s v2.1\nCopyright 2026-2027 SIMONE MONACO",
    },
    "en": {
        "titolo_app": "Supermium Updater",
        "titolo_centro": "Supermium Updater v2.1",
        "scheda_notizie": "News (feed)",
        "scheda_impostazioni": "Settings",
        "scheda_supermium": "Supermium",
        "ricarica": "Reload",
        "leggi": "Read",
        "controlla_aggiornamenti": "Check for updates",
        "controlla_app": "Check for updater updates",
        "app_aggiornato": "The updater is already up to date.\nCurrent version: ",
        "app_nuova_versione": (
            "A new version of the updater is available.\n"
            "Current: %s\nNew: %s\n\nOpen the GitHub download page?\n%s"
        ),
        "app_controllo_errore": "Updater update check failed:\n",
        "feed_errore": "Feed unreachable: %s",
        "ore_label": "Check feed every (hours):",
        "avvio_label": "Start at Windows sign-in",
        "backup_label": "Back up bookmarks before updating",
        "tema_label": "Theme:",
        "lingua_label": "Language:",
        "lingua_it": "Italiano",
        "lingua_en": "English",
        "salva": "Save",
        "impostazioni_titolo": "Settings",
        "impostazioni_salvate": "Settings saved.",
        "salva_preferiti_ora": "Back up bookmarks now",
        "preferiti_titolo": "Bookmarks",
        "preferiti_salvati": "Saved:\n%s",
        "preferiti_nessuno": "No bookmarks found.",
        "non_riuscito": "Failed: %s",
        "usa_icona_chrome": "Use Chrome icon",
        "scegli_icona": "Choose another icon...",
        "ripristina_icona": "Restore original icon",
        "icona_titolo": "Icon",
        "icona_modificati": "Shortcuts updated: %d",
        "icona_nessuno": (
            "No shortcuts updated. A Supermium shortcut on the desktop is required "
            "(all-users shortcuts require administrator rights)."
        ),
        "chrome_mancante": "Chrome is not installed: choose an .ico file.",
        "filtro_icone": "Icons",
        "titolo_avviso": "Supermium Updater",
        "non_aggiornato": "Your browser is out of date",
        "installata": "Installed: ",
        "disponibile": "Available: ",
        "aggiorna_ora": "Update now",
        "piu_tardi": "Later",
        "download_titolo": "Downloading Supermium",
        "connessione": "Connecting...",
        "scaricati": "Downloaded %.1f of %.1f MB",
        "nessun_aggiornamento": "No updates available.\nInstalled version: ",
        "non_trovato": "Supermium installation not found on this computer.",
        "chiudi_supermium": "Close Supermium, then press OK.",
        "backup_errore": "Bookmarks backup failed:\n%s\n\nInstall anyway?",
        "install_ok": "Did the installation complete successfully?",
        "controllo_errore": "Update check failed:\n",
        "aggiorn_errore": "Update failed:\n",
        "installer_non_trovato": "Installer not found. Check manually:\n",
        "file_corrotto": "Downloaded file is incomplete or corrupted. Aborting.",
        "permesso_negato": "Installation did not start (permission denied or cancelled).",
        "versione_prova": "Test version",
        "menu_info": "About",
        "info_titolo": "About %s",
        "info_testo": "%s v2.1\nCopyright 2026-2027 SIMONE MONACO",
    },
}

finestra = None


def _percorso_risorsa(nome_file):
    """Restituisce il percorso corretto di una risorsa sia da script che da PyInstaller."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, nome_file)


def leggi():
    c = dict(PREDEFINITE)
    try:
        with open(CONFIG) as f:
            c.update(json.load(f))
    except (OSError, ValueError):
        pass
    if c.get("tema") not in TEMI:
        c["tema"] = "predefinito"
    if c.get("lingua") not in LINGUE:
        c["lingua"] = "it"
    return c


def scrivi(c):
    os.makedirs(DATI, exist_ok=True)
    with open(CONFIG, "w") as f:
        json.dump(c, f)


def t(chiave, lingua=None):
    lang = lingua or leggi().get("lingua", "it")
    if lang not in TESTI:
        lang = "it"
    return TESTI[lang].get(chiave, TESTI["it"].get(chiave, chiave))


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
        stile.configure("TRadiobutton", background="#f0f0f0", foreground="#111111")
        stile.configure("TButton", background="#dcdcdc", foreground="#111111", padding=4)
        stile.map("TButton", background=[("active", "#c8c8c8"), ("pressed", "#b8b8b8")])
        stile.configure("TNotebook", background="#e6e6e6")
        stile.configure("TNotebook.Tab", background="#d4d4d4", foreground="#111111", padding=(8, 3))
        stile.map("TNotebook.Tab",
                  background=[("selected", "#c2c2c2"), ("active", "#e0e0e0")],
                  foreground=[("selected", "#111111")])
    elif tema == "aero":
        for nome in ("clam", "alt", "default"):
            if nome in stile.theme_names():
                stile.theme_use(nome)
                break
        finestra_ctrl.configure(bg="#c8e0f8")
        stile.configure(".", background="#d8ebfc", foreground="#0c2540", font=("Segoe UI", 9))
        stile.configure("TFrame", background="#d8ebfc")
        stile.configure("TLabel", background="#d8ebfc", foreground="#0c2540")
        stile.configure("TCheckbutton", background="#d8ebfc", foreground="#0c2540")
        stile.configure("TRadiobutton", background="#d8ebfc", foreground="#0c2540")
        stile.configure("TButton", background="#9ec9f5", foreground="#081d33", padding=4)
        stile.map("TButton",
                  background=[("active", "#7fb6ef"), ("pressed", "#63a3e8")])
        stile.configure("TNotebook", background="#b7d7f7")
        stile.configure("TNotebook.Tab", background="#a7cef5", foreground="#0c2540", padding=(8, 3))
        stile.map("TNotebook.Tab",
                  background=[("selected", "#72aee9"), ("active", "#bddcf9")],
                  foreground=[("selected", "#07192c")])
    elif tema == "flat":
        for nome in ("clam", "alt", "default"):
            if nome in stile.theme_names():
                stile.theme_use(nome)
                break
        finestra_ctrl.configure(bg="#1b6ec2")
        stile.configure(".", background="#1f78d1", foreground="#ffffff", font=("Segoe UI", 9))
        stile.configure("TFrame", background="#1f78d1")
        stile.configure("TLabel", background="#1f78d1", foreground="#ffffff")
        stile.configure("TCheckbutton", background="#1f78d1", foreground="#ffffff")
        stile.configure("TRadiobutton", background="#1f78d1", foreground="#ffffff")
        stile.configure("TButton", background="#005a9e", foreground="#ffffff", padding=5)
        stile.map("TButton", background=[("active", "#0078d7"), ("pressed", "#004578")])
        stile.configure("TNotebook", background="#175fa8")
        stile.configure("TNotebook.Tab", background="#145394", foreground="#d6ebff", padding=(9, 4))
        stile.map("TNotebook.Tab",
                  background=[("selected", "#2b88e6"), ("active", "#1e6ec2")],
                  foreground=[("selected", "#ffffff")])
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
        stile.configure("TRadiobutton", background="#d8eed2", foreground="#0d2612")
        stile.configure("TButton", background="#9fd48e", foreground="#0b2410", padding=4)
        stile.map("TButton", background=[("active", "#86c473"), ("pressed", "#6fb35b")])
        stile.configure("TNotebook", background="#c2e2b8")
        stile.configure("TNotebook.Tab", background="#b4dc9e", foreground="#0d2612", padding=(8, 3))
        stile.map("TNotebook.Tab",
                  background=[("selected", "#8cc678"), ("active", "#c8e8b8")],
                  foreground=[("selected", "#081c0c")])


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
    intestazione = (
        '<!DOCTYPE NETSCAPE-Bookmark-file-1>\n'
        '<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">\n'
        '<DL><p>\n'
    )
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
            f.write(intestazione)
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
    c = leggi()
    lang_iniziale = c.get("lingua", "it")

    f = finestra = tk.Toplevel(radice)
    f.title(t("titolo_centro", lang_iniziale))
    f.geometry("560x430")

    icona_app = _percorso_risorsa("supermium_hd.ico")
    if os.path.isfile(icona_app):
        try:
            f.iconbitmap(icona_app)
        except Exception:
            pass

    def mostra_info():
        cfg_att = leggi()
        lang_att = cfg_att.get("lingua", "it")
        tema_att = cfg_att.get("tema", "predefinito")
        nome_app = t("titolo_app", lang_att)

        dlg = tk.Toplevel(f)
        dlg.title(t("info_titolo", lang_att) % nome_app)
        dlg.transient(f)
        dlg.grab_set()
        dlg.resizable(False, False)

        if os.path.isfile(icona_app):
            try:
                dlg.iconbitmap(icona_app)
            except Exception:
                pass

        applica_stile_centro(dlg, tema_att)

        corpo = ttk.Frame(dlg, padding=16)
        corpo.pack(fill="both", expand=True)

        img_risorsa = _percorso_risorsa("supermium.png")
        if os.path.isfile(img_risorsa):
            try:
                img_tk = tk.PhotoImage(file=img_risorsa)
                lbl_img = ttk.Label(corpo, image=img_tk)
                lbl_img.image = img_tk
                lbl_img.pack(side="left", padx=(0, 14))
            except Exception:
                pass

        lbl_testo = ttk.Label(
            corpo,
            text=t("info_testo", lang_att) % nome_app,
            justify="left",
        )
        lbl_testo.pack(side="left", anchor="center")

        barra_btn = ttk.Frame(dlg, padding=(16, 0, 16, 14))
        barra_btn.pack(fill="x")
        ttk.Button(barra_btn, text="OK", command=dlg.destroy, width=10).pack(side="right")

        dlg.update_idletasks()
        x = f.winfo_rootx() + (f.winfo_width() - dlg.winfo_width()) // 2
        y = f.winfo_rooty() + (f.winfo_height() - dlg.winfo_height()) // 2
        dlg.geometry(f"+{max(0, x)}+{max(0, y)}")
        dlg.wait_window()

    barra_menu = tk.Menu(f)
    menu_info = tk.Menu(barra_menu, tearoff=0)
    menu_info.add_command(label=t("menu_info", lang_iniziale), command=mostra_info)
    barra_menu.add_cascade(label=t("menu_info", lang_iniziale), menu=menu_info)
    f.configure(menu=barra_menu)

    schede = ttk.Notebook(f)
    schede.pack(fill="both", expand=True, padx=8, pady=8)
    notizie, opzioni, browser = [ttk.Frame(schede, padding=10) for _ in range(3)]
    schede.add(notizie, text=t("scheda_notizie", lang_iniziale))
    schede.add(opzioni, text=t("scheda_impostazioni", lang_iniziale))
    schede.add(browser, text=t("scheda_supermium", lang_iniziale))

    applica_stile_centro(f, c.get("tema", "predefinito"))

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
            elenco.insert("end", t("feed_errore") % e)

    def leggi_voce(*_):
        s = elenco.curselection()
        if s and s[0] < len(link):
            webbrowser.open(link[s[0]])

    elenco.bind("<Double-Button-1>", leggi_voce)
    riga = ttk.Frame(notizie)
    riga.pack(fill="x", pady=(8, 0))
    btn_ricarica = ttk.Button(riga, text=t("ricarica", lang_iniziale), command=aggiorna_feed)
    btn_leggi = ttk.Button(riga, text=t("leggi", lang_iniziale), command=leggi_voce)
    btn_controlla = ttk.Button(riga, text=t("controlla_aggiornamenti", lang_iniziale),
                               command=lambda: app["controllo_manuale"](radice))
    for btn in (btn_ricarica, btn_leggi, btn_controlla):
        btn.pack(side="left", padx=(0, 6))

    ore = tk.StringVar(value=str(c["ore"]))
    avvio = tk.BooleanVar(value=c["avvio"])
    backup = tk.BooleanVar(value=c["backup"])
    tema = tk.StringVar(value=c.get("tema", "predefinito"))
    lingua = tk.StringVar(value=lang_iniziale)

    lbl_ore = ttk.Label(opzioni, text=t("ore_label", lang_iniziale))
    lbl_ore.pack(anchor="w")
    ttk.Combobox(opzioni, textvariable=ore, values=("1", "3", "6", "12", "24"),
                 state="readonly", width=6).pack(anchor="w", pady=(2, 10))
    chk_avvio = ttk.Checkbutton(opzioni, text=t("avvio_label", lang_iniziale), variable=avvio)
    chk_avvio.pack(anchor="w")
    chk_backup = ttk.Checkbutton(opzioni, text=t("backup_label", lang_iniziale), variable=backup)
    chk_backup.pack(anchor="w")

    lbl_tema = ttk.Label(opzioni, text=t("tema_label", lang_iniziale))
    lbl_tema.pack(anchor="w", pady=(8, 0))
    ttk.Combobox(opzioni, textvariable=tema, values=TEMI,
                 state="readonly", width=16).pack(anchor="w", pady=(2, 10))

    lbl_lingua = ttk.Label(opzioni, text=t("lingua_label", lang_iniziale))
    lbl_lingua.pack(anchor="w")
    riga_lingua = ttk.Frame(opzioni)
    riga_lingua.pack(anchor="w", pady=(2, 8))
    rb_it = ttk.Radiobutton(riga_lingua, text=t("lingua_it", lang_iniziale), variable=lingua, value="it")
    rb_en = ttk.Radiobutton(riga_lingua, text=t("lingua_en", lang_iniziale), variable=lingua, value="en")
    rb_it.pack(side="left", padx=(0, 12))
    rb_en.pack(side="left")

    btn_esporta = ttk.Button(browser, text=t("salva_preferiti_ora", lang_iniziale), width=36)
    btn_chrome = ttk.Button(browser, text=t("usa_icona_chrome", lang_iniziale), width=36)
    btn_scegli = ttk.Button(browser, text=t("scegli_icona", lang_iniziale), width=36)
    btn_ripristina = ttk.Button(browser, text=t("ripristina_icona", lang_iniziale), width=36)
    for btn in (btn_esporta, btn_chrome, btn_scegli, btn_ripristina):
        btn.pack(anchor="w", pady=4)

    btn_aggiorna_app = ttk.Button(
        browser,
        text=t("controlla_app", lang_iniziale),
        width=36,
        command=lambda: app["controllo_programma"](radice),
    )
    btn_aggiorna_app.pack(anchor="w", pady=(12, 4))

    def aggiorna_etichette(nuova_lingua):
        f.title(t("titolo_centro", nuova_lingua))
        try:
            barra_menu.entryconfigure(1, label=t("menu_info", nuova_lingua))
        except tk.TclError:
            barra_menu.entryconfigure(0, label=t("menu_info", nuova_lingua))
        menu_info.entryconfigure(0, label=t("menu_info", nuova_lingua))
        schede.tab(notizie, text=t("scheda_notizie", nuova_lingua))
        schede.tab(opzioni, text=t("scheda_impostazioni", nuova_lingua))
        schede.tab(browser, text=t("scheda_supermium", nuova_lingua))
        btn_ricarica.configure(text=t("ricarica", nuova_lingua))
        btn_leggi.configure(text=t("leggi", nuova_lingua))
        btn_controlla.configure(text=t("controlla_aggiornamenti", nuova_lingua))
        lbl_ore.configure(text=t("ore_label", nuova_lingua))
        chk_avvio.configure(text=t("avvio_label", nuova_lingua))
        chk_backup.configure(text=t("backup_label", nuova_lingua))
        lbl_tema.configure(text=t("tema_label", nuova_lingua))
        lbl_lingua.configure(text=t("lingua_label", nuova_lingua))
        rb_it.configure(text=t("lingua_it", nuova_lingua))
        rb_en.configure(text=t("lingua_en", nuova_lingua))
        btn_salva.configure(text=t("salva", nuova_lingua))
        btn_esporta.configure(text=t("salva_preferiti_ora", nuova_lingua))
        btn_chrome.configure(text=t("usa_icona_chrome", nuova_lingua))
        btn_scegli.configure(text=t("scegli_icona", nuova_lingua))
        btn_ripristina.configure(text=t("ripristina_icona", nuova_lingua))
        btn_aggiorna_app.configure(text=t("controlla_app", nuova_lingua))

    def salva():
        nuovo_tema = tema.get() if tema.get() in TEMI else "predefinito"
        nuova_lingua = lingua.get() if lingua.get() in LINGUE else "it"
        scrivi({
            "ore": int(ore.get()),
            "avvio": avvio.get(),
            "backup": backup.get(),
            "tema": nuovo_tema,
            "lingua": nuova_lingua,
        })
        applica_stile_centro(f, nuovo_tema)
        aggiorna_etichette(nuova_lingua)
        app["registra_avvio"]()
        messagebox.showinfo(t("impostazioni_titolo", nuova_lingua),
                            t("impostazioni_salvate", nuova_lingua), parent=f)

    btn_salva = ttk.Button(opzioni, text=t("salva", lang_iniziale), command=salva)
    btn_salva.pack(anchor="w", pady=8)

    def esporta():
        lang_att = leggi().get("lingua", "it")
        try:
            n = salva_preferiti()
            testo = (t("preferiti_salvati", lang_att) % "\n".join(n)
                     if n else t("preferiti_nessuno", lang_att))
        except Exception as e:
            testo = t("non_riuscito", lang_att) % e
        messagebox.showinfo(t("preferiti_titolo", lang_att), testo, parent=f)

    def icona(percorso):
        lang_att = leggi().get("lingua", "it")
        try:
            n = cambia_icona(percorso)
            testo = (t("icona_modificati", lang_att) % n
                     if n else t("icona_nessuno", lang_att))
        except Exception as e:
            testo = t("non_riuscito", lang_att) % e
        messagebox.showinfo(t("icona_titolo", lang_att), testo, parent=f)

    def scegli():
        lang_att = leggi().get("lingua", "it")
        p = filedialog.askopenfilename(parent=f,
                                         filetypes=[(t("filtro_icone", lang_att), "*.ico *.exe")])
        if p:
            icona(os.path.normpath(p))

    def da_chrome():
        lang_att = leggi().get("lingua", "it")
        p = icona_di_chrome()
        if p:
            icona(p)
        else:
            messagebox.showinfo(t("icona_titolo", lang_att),
                                t("chrome_mancante", lang_att), parent=f)

    btn_esporta.configure(command=esporta)
    btn_chrome.configure(command=da_chrome)
    btn_scegli.configure(command=scegli)
    btn_ripristina.configure(command=lambda: icona(None))

    f.after(100, aggiorna_feed)
    return f