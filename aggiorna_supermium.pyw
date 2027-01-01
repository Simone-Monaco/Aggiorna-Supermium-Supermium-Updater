# -*- coding: utf-8 -*-
"""Controlla se c'e' una nuova versione di Supermium."""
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
from urllib.request import Request, urlopen

import centro

API = "https://api.github.com/repos/win32ss/supermium/releases/latest"
FEED = "https://github.com/win32ss/supermium/releases.atom"
feed_stato = {"visti": None, "ora": 0}
STATO = os.path.join(os.environ.get("APPDATA", "."), "aggiorna_supermium.txt")
SI = 6


def messaggio(testo, domanda=False):
    stile = 0x24 if domanda else 0x40
    return ctypes.windll.user32.MessageBoxW(0, testo, centro.t("titolo_app"), stile)


def apri(url):
    return urlopen(Request(url, headers={"User-Agent": "aggiorna-supermium"}), timeout=60)


def salva(tag):
    with open(STATO, "w") as f:
        f.write(tag)


def numero(testo):
    m = re.search(r"(\d+)\.(?:0\.)?(\d{4})\.(\d+)", testo or "")
    return tuple(int(x) for x in m.groups()) if m else None


def versione_eseguibile(percorso_exe):
    """Legge la versione (major, minor, build, patch) dalle risorse di un .exe."""
    if not percorso_exe:
        return None
    percorso_exe = os.path.normpath(str(percorso_exe).strip().strip('"'))
    if not os.path.isfile(percorso_exe):
        return None
    try:
        ver_dll = ctypes.windll.version
        size = ver_dll.GetFileVersionInfoSizeW(percorso_exe, None)
        if not size:
            return None
        buf = ctypes.create_string_buffer(size)
        if not ver_dll.GetFileVersionInfoW(percorso_exe, 0, size, buf):
            return None

        class VSFixedFileInfo(ctypes.Structure):
            _fields_ = [
                ("dwSignature", ctypes.c_ulong),
                ("dwStrucVersion", ctypes.c_ulong),
                ("dwFileVersionMS", ctypes.c_ulong),
                ("dwFileVersionLS", ctypes.c_ulong),
                ("dwProductVersionMS", ctypes.c_ulong),
                ("dwProductVersionLS", ctypes.c_ulong),
                ("dwFileFlagsMask", ctypes.c_ulong),
                ("dwFileFlags", ctypes.c_ulong),
                ("dwFileOS", ctypes.c_ulong),
                ("dwFileType", ctypes.c_ulong),
                ("dwFileSubtype", ctypes.c_ulong),
                ("dwFileDateMS", ctypes.c_ulong),
                ("dwFileDateLS", ctypes.c_ulong),
            ]

        ptr = ctypes.c_void_p()
        lung = ctypes.c_ulong()
        if not ver_dll.VerQueryValueW(buf, "\\", ctypes.byref(ptr), ctypes.byref(lung)) or not ptr.value:
            return None
        info = ctypes.cast(ptr.value, ctypes.POINTER(VSFixedFileInfo)).contents
        if info.dwSignature != 0xFEEF04BD:
            return None
        return (
            (info.dwFileVersionMS >> 16) & 0xFFFF,
            info.dwFileVersionMS & 0xFFFF,
            (info.dwFileVersionLS >> 16) & 0xFFFF,
            info.dwFileVersionLS & 0xFFFF,
        )
    except Exception:
        return None


def versione_installata():
    """Cerca Supermium nel registro, nelle cartelle e dall'eseguibile chrome.exe."""
    ramo = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
    trovate_testo = []
    percorsi_exe = []

    for radice in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for vista in (0, 0x0100, 0x0200):
            try:
                base = winreg.OpenKey(radice, ramo, 0, winreg.KEY_READ | vista)
            except OSError:
                continue
            for i in range(winreg.QueryInfoKey(base)[0]):
                try:
                    voce = winreg.OpenKey(base, winreg.EnumKey(base, i), 0, winreg.KEY_READ | vista)
                    nome = winreg.QueryValueEx(voce, "DisplayName")[0]
                    if "supermium" not in str(nome).lower():
                        continue
                    for val_name in ("DisplayVersion", "DisplayName"):
                        try:
                            val = winreg.QueryValueEx(voce, val_name)[0]
                            if val and numero(str(val)):
                                trovate_testo.append(str(val))
                        except OSError:
                            pass
                    for loc_name in ("InstallLocation", "DisplayIcon"):
                        try:
                            loc = str(winreg.QueryValueEx(voce, loc_name)[0]).strip().strip('"')
                            if loc.lower().endswith(".exe"):
                                percorsi_exe.append(loc)
                            elif loc:
                                percorsi_exe.append(os.path.join(loc, "chrome.exe"))
                        except OSError:
                            pass
                except OSError:
                    pass

    for var in ("LOCALAPPDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "ProgramW6432"):
        base_env = os.environ.get(var, "")
        if not base_env:
            continue
        sup_dir = os.path.join(base_env, "Supermium")
        percorsi_exe.append(os.path.join(sup_dir, "chrome.exe"))
        app_dir = os.path.join(sup_dir, "Application")
        percorsi_exe.append(os.path.join(app_dir, "chrome.exe"))
        if os.path.isdir(app_dir):
            trovate_testo += [n for n in os.listdir(app_dir) if numero(n)]

    migliore_exe = None
    for exe in percorsi_exe:
        v_exe = versione_eseguibile(exe)
        if v_exe and (migliore_exe is None or v_exe > migliore_exe):
            migliore_exe = v_exe

    migliore_testo = max(trovate_testo, key=numero) if trovate_testo else None
    if migliore_exe:
        testo_exe = "%d.0.%d.%d" % (migliore_exe[0], migliore_exe[2], migliore_exe[3])
        if migliore_testo and numero(migliore_testo) > (migliore_exe[0], migliore_exe[2], migliore_exe[3]):
            return migliore_testo
        return testo_exe
    return migliore_testo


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

    mia_n = numero(mia)
    if mia_n > ultima or (mia_n == ultima and salvato in ("", tag)):
        salva(tag)
        return None
    return release, mia


def esegui_come_amministratore(percorso):
    """Avvia l'installer chiedendo i permessi e aspetta che finisca."""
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
    info.fMask = 0x40
    info.lpVerb = "open" if ctypes.windll.shell32.IsUserAnAdmin() else "runas"
    info.lpFile = percorso
    info.nShow = 1
    if not ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(info)):
        raise OSError(centro.t("permesso_negato"))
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
        messaggio(centro.t("installer_non_trovato") + release["html_url"])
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
        messaggio(centro.t("file_corrotto"))
        return

    messaggio(centro.t("chiudi_supermium"))
    if centro.leggi()["backup"]:
        try:
            centro.salva_preferiti()
        except Exception as errore:
            if messaggio(centro.t("backup_errore") % errore, True) != SI:
                return
    esegui_come_amministratore(percorso)

    if messaggio(centro.t("install_ok"), True) == SI:
        salva(tag)


def registra_avvio():
    """Si aggiunge ai programmi avviati all'accesso (solo per questo utente)."""
    comando = '"' + sys.executable + '"'
    if not getattr(sys, "frozen", False):
        comando += ' "' + os.path.abspath(__file__) + '"'
    comando += " --auto"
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


def tema_corrente():
    t = centro.leggi().get("tema", "predefinito")
    return t if t in ("predefinito", "classico", "aero", "flat") else "predefinito"


def finestra(radice, titolo, h):
    """Finestra in basso a destra."""
    w = 360
    tema = tema_corrente()
    area = wintypes.RECT()
    ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(area), 0)
    f = tk.Toplevel(radice)
    f.overrideredirect(True)
    f.attributes("-topmost", True)
    f.attributes("-alpha", 0.95 if tema in ("aero", "predefinito") else 1.0)
    f.geometry("%dx%d+%d+%d" % (w, h, area.right - w - 8, area.bottom - h - 8))
    c = tk.Canvas(f, width=w, height=h, highlightthickness=0)
    c.pack()

    if tema == "predefinito":
        sfuma(c, 0, 0, w, 17, (215, 255, 195), (110, 215, 85))
        sfuma(c, 0, 17, w, h, (55, 165, 45), (125, 210, 75))
        c.create_line(1, 1, w - 2, 1, fill="#eaffdf")
        c.create_rectangle(0, 0, w - 1, h - 1, outline="#1e5e18", width=2)
        c.create_rectangle(7, 32, w - 8, h - 8, fill="#f2fbf0", outline="#3c8a2e")
        c.create_line(8, 33, w - 9, 33, fill="#ffffff")
        c.create_text(12, 16, anchor="w", font=("Segoe UI", 9, "bold"), fill="#092408", text=titolo)
    elif tema == "aero":
        sfuma(c, 0, 0, w, 16, (225, 242, 255), (175, 212, 245))
        sfuma(c, 0, 16, w, h, (140, 185, 230), (185, 215, 245))
        c.create_rectangle(0, 0, w - 1, h - 1, outline="#2b4f73")
        c.create_rectangle(7, 32, w - 8, h - 8, fill="#f7fbff", outline="#5f87ad")
        c.create_text(12, 16, anchor="w", font=("Segoe UI", 9), fill="#0b1a2a", text=titolo)
    elif tema == "flat":
        c.create_rectangle(0, 0, w, h, fill="#1b6ec2", outline="")
        c.create_rectangle(0, 0, w - 1, h - 1, outline="#0d47a1", width=2)
        c.create_rectangle(8, 32, w - 9, h - 9, fill="#e8f2fc", outline="#1565c0")
        c.create_text(12, 16, anchor="w", font=("Segoe UI", 9, "bold"), fill="#ffffff", text=titolo)
    else:
        c.create_rectangle(0, 0, w, h, fill="#f0f0f0", outline="")
        c.create_rectangle(0, 0, w - 1, h - 1, outline="#808080")
        c.create_rectangle(7, 30, w - 8, h - 8, fill="#ffffff", outline="#b0b0b0")
        c.create_text(12, 15, anchor="w", font=("Segoe UI", 9, "bold"), fill="#111111", text=titolo)
    return f, c


def pulsante(c, x, y, testo, azione):
    nome = "b%d" % x
    tema = tema_corrente()
    if tema == "aero":
        sfuma(c, x, y, x + 110, y + 13, (250, 253, 255), (215, 235, 252))
        sfuma(c, x, y + 13, x + 110, y + 27, (180, 215, 245), (220, 240, 255))
        c.create_rectangle(x, y, x + 110, y + 27, outline="#3c7fb1")
        c.create_text(x + 55, y + 13, text=testo, font=("Segoe UI", 9), fill="#000000")
    elif tema == "classico":
        c.create_rectangle(x, y, x + 110, y + 27, fill="#e5e5e5", outline="#767676")
        c.create_text(x + 55, y + 14, text=testo, font=("Segoe UI", 9), fill="#111111")
    elif tema == "flat":
        c.create_rectangle(x, y, x + 110, y + 27, fill="#005a9e", outline="#003f73")
        c.create_text(x + 55, y + 14, text=testo, font=("Segoe UI", 9, "bold"), fill="#ffffff")
    else:
        sfuma(c, x, y, x + 110, y + 13, (235, 255, 220), (130, 225, 95))
        sfuma(c, x, y + 13, x + 110, y + 27, (50, 165, 40), (145, 225, 105))
        c.create_line(x + 1, y + 1, x + 109, y + 1, fill="#f3ffe8")
        c.create_rectangle(x, y, x + 110, y + 27, outline="#256e1d")
        c.create_text(x + 55, y + 14, text=testo, font=("Segoe UI", 9, "bold"), fill="#082107")
    c.addtag_enclosed(nome, x - 2, y - 2, x + 112, y + 29)
    c.tag_bind(nome, "<Button-1>", lambda e: azione())


def avviso(radice, release, mia):
    f, c = finestra(radice, centro.t("titolo_avviso"), 180)
    c.create_polygon(40, 48, 18, 88, 62, 88, fill="#ffc61a", outline="#a06a00", width=2)
    c.create_text(40, 73, text="!", font=("Segoe UI", 17, "bold"))
    c.create_text(76, 42, anchor="nw", width=270, font=("Segoe UI", 12),
                  fill="#003399", text=centro.t("non_aggiornato"))
    c.create_text(76, 70, anchor="nw", width=270, font=("Segoe UI", 9),
                  text=centro.t("installata") + mia + "\n" + centro.t("disponibile") + release["name"])
    scelta = tk.BooleanVar(value=False)

    def chiudi(valore):
        scelta.set(valore)
        f.destroy()

    pulsante(c, 108, 132, centro.t("aggiorna_ora"), lambda: chiudi(True))
    pulsante(c, 232, 132, centro.t("piu_tardi"), lambda: chiudi(False))
    radice.bell()
    radice.wait_window(f)
    return scelta.get()


def barra(radice):
    """Finestra di download; restituisce la finestra e la funzione che la aggiorna."""
    tema = tema_corrente()
    f, c = finestra(radice, centro.t("download_titolo"), 120)
    etichetta = c.create_text(20, 46, anchor="nw", font=("Segoe UI", 9),
                               fill="#111111", text=centro.t("connessione"))
    if tema == "classico":
        sfondo_barra, bordo_barra = "#e6e6e6", "#8a8a8a"
    elif tema == "flat":
        sfondo_barra, bordo_barra = "#cfe2f7", "#1565c0"
    else:
        sfondo_barra, bordo_barra = "#d9edd4", "#3c8a2e"
    c.create_rectangle(20, 74, 340, 94, fill=sfondo_barra, outline=bordo_barra)

    def aggiorna(fatto, totale):
        x = 21 + int(319 * min(fatto / float(totale or 1), 1))
        c.delete("progresso")
        if tema == "aero":
            for y in range(75, 94):
                t = (y - 75) / 19.0
                colore = mescola((205, 255, 205), (60, 200, 70), t * 2) if t < 0.5 else \
                    mescola((15, 165, 35), (110, 225, 110), t * 2 - 1)
                c.create_line(21, y, x, y, fill=colore, tags="progresso")
        elif tema == "classico":
            if x > 21:
                c.create_rectangle(21, 75, x, 93, fill="#2b7de9", outline="", tags="progresso")
        elif tema == "flat":
            if x > 21:
                c.create_rectangle(21, 75, x, 93, fill="#0078d7", outline="", tags="progresso")
        else:
            for y in range(75, 94):
                t = (y - 75) / 19.0
                colore = mescola((225, 255, 195), (90, 215, 65), t * 2) if t < 0.5 else \
                    mescola((30, 155, 35), (145, 235, 95), t * 2 - 1)
                c.create_line(21, y, x, y, fill=colore, tags="progresso")
        c.itemconfig(etichetta, text=centro.t("scaricati") %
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
            messaggio(centro.t("non_trovato"))
        elif not risultato:
            messaggio(centro.t("nessun_aggiornamento") + mia)
        elif avviso(radice, *risultato):
            installa(radice, risultato[0])
    except Exception as errore:
        messaggio(centro.t("controllo_errore") + str(errore))


def novita_nel_feed():
    """Legge il feed al massimo ogni ora; True se e' comparsa una voce nuova."""
    if time.time() - feed_stato["ora"] < 3600 * centro.leggi()["ore"]:
        return False
    feed_stato["ora"] = time.time()
    try:
        radice_xml = ET.fromstring(apri(FEED).read())
    except Exception:
        return False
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
            tentativi -= 1
            if not tentativi:
                messaggio(centro.t("controllo_errore") + str(errore))
        if risultato and avviso(radice, *risultato):
            try:
                installa(radice, risultato[0])
            except Exception as errore:
                messaggio(centro.t("aggiorn_errore") + str(errore))
    radice.after(30000 if tentativi else 5000, giro, radice, vecchia, tentativi)


if "--prova" in sys.argv:
    radice = tk.Tk()
    radice.withdraw()
    if avviso(radice, {"name": centro.t("versione_prova")}, "0.0.0.0"):
        f_prova, avanza = barra(radice)
        for i in range(101):
            avanza(i * 1048576, 100 * 1048576)
            radice.after(30)
            radice.update()
        f_prova.destroy()
    sys.exit()

kernel = ctypes.windll.kernel32
mutex = kernel.CreateMutexW(None, False, "AggiornaSupermium")
primo = ctypes.get_last_error() != 183
radice = tk.Tk()
radice.withdraw()
registra_avvio()
barra_attuale = None
if "--auto" not in sys.argv:
    f_centro = centro.apri(radice, globals())
    barra_attuale = ctypes.windll.user32.FindWindowW("Shell_TrayWnd", None)
    if not primo:
        radice.wait_window(f_centro)
if primo:
    giro(radice, barra_attuale, 0)
    radice.mainloop()