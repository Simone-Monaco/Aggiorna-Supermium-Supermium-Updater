# -*- coding: utf-8 -*-
"""Controlla se c'e' una nuova versione di Supermium (per Python 3.4.4, Windows XP)."""
import ctypes
import hashlib
import json
import os
import re
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import tkinter as tk
import winreg
from ctypes import wintypes

import centro
from urllib.request import Request, urlopen

API = "https://api.github.com/repos/win32ss/supermium/releases/latest"
FEED = "https://github.com/win32ss/supermium/releases.atom"
feed_stato = {"visti": None, "ora": 0}
STATO = os.path.join(os.environ.get("APPDATA", "."), "aggiorna_supermium.txt")
TITOLO = "Aggiornamento Supermium"
SI = 6


def messaggio(testo, domanda=False):
    stile = 0x24 if domanda else 0x40  # Si/No oppure informazione
    return ctypes.windll.user32.MessageBoxW(0, testo, TITOLO, stile)


def apri(url):
    return urlopen(Request(url, headers={"User-Agent": "aggiorna-supermium"}), timeout=60)


def salva(tag):
    with open(STATO, "w") as f:
        f.write(tag)


def numero(testo):
    m = re.search(r"(\d+)\.(?:0\.)?(\d{4})\.(\d+)", testo or "")
    return tuple(int(x) for x in m.groups()) if m else None


def versione_installata():
    """Cerca Supermium tra i programmi installati nel registro."""
    ramo = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
    trovate = []
    for radice in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for vista in (0, 0x0100, 0x0200):  # normale, 64 bit, 32 bit
            try:
                base = winreg.OpenKey(radice, ramo, 0, winreg.KEY_READ | vista)
            except OSError:
                continue
            for i in range(winreg.QueryInfoKey(base)[0]):
                try:
                    voce = winreg.OpenKey(base, winreg.EnumKey(base, i), 0, winreg.KEY_READ | vista)
                    if "supermium" in winreg.QueryValueEx(voce, "DisplayName")[0].lower():
                        v = winreg.QueryValueEx(voce, "DisplayVersion")[0]
                        if numero(v):
                            trovate.append(v)
                except OSError:
                    pass
    for var in ("LOCALAPPDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "ProgramW6432"):
        cartella = os.path.join(os.environ.get(var, ""), "Supermium", "Application")
        if os.environ.get(var) and os.path.isdir(cartella):
            trovate += [n for n in os.listdir(cartella) if numero(n)]
    return max(trovate, key=numero) if trovate else None


def controlla():
    """Restituisce (release, versione installata) se c'e' da aggiornare."""
    release = json.loads(apri(API).read().decode("utf-8"))
    tag = release["tag_name"]

    ultima = numero(release.get("name")) or numero(release.get("body"))
    mia = versione_installata()
    if not mia or not ultima:
        return None

    salvato = ""
    if os.path.exists(STATO):
        with open(STATO) as f:
            salvato = f.read().strip()

    # La revisione (R4 ecc.) non e' nel registro: la ricordo in un file
    mia_n = numero(mia)
    if mia_n > ultima or (mia_n == ultima and salvato in ("", tag)):
        salva(tag)
        return None
    return release, mia


def esegui_come_amministratore(percorso):
    """Avvia l'installer chiedendo i permessi (UAC) e aspetta che finisca."""
    class Info(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("fMask", wintypes.ULONG),
                    ("hwnd", wintypes.HWND), ("lpVerb", wintypes.LPCWSTR),
                    ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR),
                    ("lpDirectory", wintypes.LPCWSTR), ("nShow", ctypes.c_int),
                    ("hInstApp", wintypes.HINSTANCE), ("lpIDList", ctypes.c_void_p),
                    ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY),
                    ("dwHotKey", wintypes.DWORD), ("hIcon", wintypes.HANDLE),
                    ("hProcess", wintypes.HANDLE)]

    info = Info()
    info.cbSize = ctypes.sizeof(info)
    info.fMask = 0x40  # voglio il processo, per poterlo aspettare
    info.lpVerb = "open" if ctypes.windll.shell32.IsUserAnAdmin() else "runas"
    info.lpFile = percorso
    info.nShow = 1
    if not ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(info)):
        raise OSError("Installazione non avviata (permesso negato o annullato).")
    if info.hProcess:
        attendi = ctypes.windll.kernel32.WaitForSingleObject
        attendi.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        attendi(info.hProcess, 0xFFFFFFFF)
        chiudi = ctypes.windll.kernel32.CloseHandle
        chiudi.argtypes = [wintypes.HANDLE]
        chiudi(info.hProcess)


def installa(radice, release):
    tag = release["tag_name"]
    arch = os.environ.get("PROCESSOR_ARCHITEW6432") or os.environ.get("PROCESSOR_ARCHITECTURE", "x86")
    bit = "64" if "64" in arch and arch != "x86" else "32"
    modello = re.compile(r"^supermium_\d+_" + bit + r"_setup\.exe$")
    file_giusti = [a for a in release["assets"] if modello.match(a["name"])]
    if not file_giusti:
        messaggio("Non trovo il programma di installazione. Controlla a mano:\n" + release["html_url"])
        return
    asset = file_giusti[0]

    percorso = os.path.join(tempfile.mkdtemp(), asset["name"])
    impronta = hashlib.sha256()
    f_barra, avanza = barra(radice)
    try:
        with apri(asset["browser_download_url"]) as risposta, open(percorso, "wb") as f:
            fatto = 0
            while True:
                blocco = risposta.read(1024 * 64)
                if not blocco:
                    break
                f.write(blocco)
                impronta.update(blocco)
                fatto += len(blocco)
                avanza(fatto, asset["size"])
    finally:
        f_barra.destroy()

    atteso = asset.get("digest") or ""
    if os.path.getsize(percorso) != asset["size"] or (
            atteso.startswith("sha256:") and atteso[7:] != impronta.hexdigest()):
        messaggio("Il file scaricato e' incompleto o alterato. Non lo avvio.")
        return

    messaggio("Chiudi Supermium, poi premi OK.")
    if centro.leggi()["backup"]:
        try:
            centro.salva_preferiti()
        except Exception as errore:
            if messaggio("Backup dei preferiti non riuscito:\n" + str(errore) +
                         "\n\nInstallare lo stesso?", True) != SI:
                return
    esegui_come_amministratore(percorso)

    if messaggio("L'installazione e' andata a buon fine?", True) == SI:
        salva(tag)


def registra_avvio():
    """Si aggiunge ai programmi avviati all'accesso (solo per questo utente)."""
    comando = '"' + sys.executable + '"'
    if not getattr(sys, "frozen", False):
        comando += ' "' + os.path.abspath(__file__) + '"'
    comando += " --auto"  # all'accesso resta silenzioso
    chiave = winreg.CreateKey(winreg.HKEY_CURRENT_USER,
                              r"Software\Microsoft\Windows\CurrentVersion\Run")
    if not centro.leggi()["avvio"]:
        try:
            winreg.DeleteValue(chiave, "AggiornaSupermium")
        except OSError:
            pass
        return
    winreg.SetValueEx(chiave, "AggiornaSupermium", 0, winreg.REG_SZ, comando)


def mescola(a, b, t):
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def sfuma(c, x1, y1, x2, y2, alto, basso):
    for y in range(y1, y2):
        c.create_line(x1, y, x2, y, fill=mescola(alto, basso, (y - y1) / float(y2 - y1)))


def finestra(radice, titolo, h):
    """Finestra stile Aero (vetro azzurro, lucido), in basso a destra."""
    w = 360
    area = wintypes.RECT()
    ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(area), 0)
    f = tk.Toplevel(radice)
    f.overrideredirect(True)
    f.attributes("-topmost", True)
    f.attributes("-alpha", 0.95)
    f.geometry("%dx%d+%d+%d" % (w, h, area.right - w - 8, area.bottom - h - 8))
    c = tk.Canvas(f, width=w, height=h, highlightthickness=0)
    c.pack()
    sfuma(c, 0, 0, w, 16, (225, 242, 255), (175, 212, 245))  # riflesso
    sfuma(c, 0, 16, w, h, (140, 185, 230), (185, 215, 245))
    c.create_rectangle(0, 0, w - 1, h - 1, outline="#2b4f73")
    c.create_rectangle(7, 32, w - 8, h - 8, fill="#f7fbff", outline="#5f87ad")
    c.create_text(12, 16, anchor="w", font=("Segoe UI", 9), fill="#0b1a2a", text=titolo)
    return f, c


def pulsante(c, x, y, testo, azione):
    nome = "b%d" % x
    sfuma(c, x, y, x + 110, y + 13, (250, 253, 255), (215, 235, 252))
    sfuma(c, x, y + 13, x + 110, y + 27, (180, 215, 245), (220, 240, 255))
    c.create_rectangle(x, y, x + 110, y + 27, outline="#3c7fb1")
    c.create_text(x + 55, y + 13, text=testo, font=("Segoe UI", 9))
    c.addtag_enclosed(nome, x - 2, y - 2, x + 112, y + 29)  # tutto il pulsante e' cliccabile
    c.tag_bind(nome, "<Button-1>", lambda e: azione())


def avviso(radice, release, mia):
    f, c = finestra(radice, "Supermium - Centro aggiornamenti", 180)
    c.create_polygon(40, 48, 18, 88, 62, 88, fill="#ffc61a", outline="#a06a00", width=2)
    c.create_text(40, 73, text="!", font=("Segoe UI", 17, "bold"))
    c.create_text(76, 42, anchor="nw", width=270, font=("Segoe UI", 12),
                  fill="#003399", text="Il browser non e' aggiornato")
    c.create_text(76, 70, anchor="nw", width=270, font=("Segoe UI", 9),
                  text="Installata: " + mia + "\nDisponibile: " + release["name"])
    scelta = tk.BooleanVar(value=False)

    def chiudi(valore):
        scelta.set(valore)
        f.destroy()

    pulsante(c, 108, 132, "Aggiorna ora", lambda: chiudi(True))
    pulsante(c, 232, 132, "Piu' tardi", lambda: chiudi(False))
    radice.bell()
    radice.wait_window(f)
    return scelta.get()


def barra(radice):
    """Finestra di download; restituisce la finestra e la funzione che la aggiorna."""
    f, c = finestra(radice, "Download di Supermium", 120)
    etichetta = c.create_text(20, 46, anchor="nw", font=("Segoe UI", 9), text="Connessione...")
    c.create_rectangle(20, 74, 340, 94, fill="#e6e6e6", outline="#8a8a8a")

    def aggiorna(fatto, totale):
        x = 21 + int(319 * min(fatto / float(totale or 1), 1))
        c.delete("verde")
        for y in range(75, 94):  # verde lucido
            t = (y - 75) / 19.0
            colore = mescola((205, 255, 205), (60, 200, 70), t * 2) if t < 0.5 else \
                mescola((15, 165, 35), (110, 225, 110), t * 2 - 1)
            c.create_line(21, y, x, y, fill=colore, tags="verde")
        c.itemconfig(etichetta, text="Scaricati %.1f di %.1f MB" %
                     (fatto / 1048576.0, totale / 1048576.0))
        f.update()

    f.update()
    return f, aggiorna


def controllo_manuale(radice):
    """Avviato con un doppio clic: risponde sempre qualcosa."""
    try:
        risultato = controlla()
        mia = versione_installata()
        if not mia:
            messaggio("Non trovo Supermium installato su questo computer.")
        elif not risultato:
            messaggio("Nessun aggiornamento da installare.\nVersione installata: " + mia)
        elif avviso(radice, *risultato):
            installa(radice, risultato[0])
    except Exception as errore:
        messaggio("Controllo non riuscito:\n" + str(errore))


def novita_nel_feed():
    """Legge il feed al massimo ogni ora; True se e' comparsa una voce nuova."""
    if time.time() - feed_stato["ora"] < 3600 * centro.leggi()["ore"]:
        return False
    feed_stato["ora"] = time.time()
    try:
        radice_xml = ET.fromstring(apri(FEED).read())
    except Exception:
        return False  # rete assente: si riprova tra un'ora
    spazio = "{http://www.w3.org/2005/Atom}"
    voci = set(v.findtext(spazio + "id") for v in radice_xml.findall(spazio + "entry"))
    prima = feed_stato["visti"]
    feed_stato["visti"] = voci
    return prima is not None and bool(voci - prima)


def giro(radice, vecchia, tentativi):
    """Ogni 5 secondi guarda se la barra delle applicazioni e' stata ricreata."""
    attuale = ctypes.windll.user32.FindWindowW("Shell_TrayWnd", None)
    if attuale and attuale != vecchia:
        vecchia, tentativi = attuale, 10
    if novita_nel_feed() and not tentativi:
        tentativi = 3
    if tentativi:
        risultato = None
        try:
            risultato = controlla()
            tentativi = 0
        except Exception as errore:
            tentativi -= 1  # la rete puo' non essere ancora pronta
            if not tentativi:
                messaggio("Controllo non riuscito:\n" + str(errore))
        if risultato and avviso(radice, *risultato):
            try:
                installa(radice, risultato[0])
            except Exception as errore:
                messaggio("Aggiornamento non riuscito:\n" + str(errore))
    radice.after(30000 if tentativi else 5000, giro, radice, vecchia, tentativi)


if "--prova" in sys.argv:  # mostra le finestre senza scaricare nulla
    radice = tk.Tk()
    radice.withdraw()
    if avviso(radice, {"name": "Versione di prova"}, "0.0.0.0"):
        f_prova, avanza = barra(radice)
        for i in range(101):
            avanza(i * 1048576, 100 * 1048576)
            radice.after(30)
            radice.update()
        f_prova.destroy()
    sys.exit()

kernel = ctypes.WinDLL("kernel32", use_last_error=True)
mutex = kernel.CreateMutexW(None, False, "AggiornaSupermium")
primo = ctypes.get_last_error() != 183  # 183 = gia' in attesa in sottofondo
radice = tk.Tk()
radice.withdraw()
registra_avvio()
barra_attuale = None
if "--auto" not in sys.argv:  # doppio clic: apre il centro di controllo
    f_centro = centro.apri(radice, globals())
    barra_attuale = ctypes.windll.user32.FindWindowW("Shell_TrayWnd", None)
    if not primo:  # c'e' gia' un controllo in sottofondo: chiudo con la finestra
        radice.wait_window(f_centro)
if primo:
    giro(radice, barra_attuale, 0)
    radice.mainloop()
