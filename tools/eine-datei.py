#!/usr/bin/env python3
"""Packt die ganze Lern-App in EINE HTML-Datei für die interne Lernplattform.

Startseite, Mathe-, NaWi- und Englisch-App stecken danach komplett in
dist/Lern-App-Klasse-8.5.html. Die Datei lädt nichts nach, braucht kein GitHub
und läuft auch heruntergeladen ohne Internet.

Aufruf im Projektordner:   python3 tools/eine-datei.py
Nach jeder Änderung an der App neu ausführen und die neue Datei hochladen.
"""
import base64
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "dist" / "Lern-App-Klasse-8.5.html"


def replace_once(text, old, new, what):
    if text.count(old) != 1:
        sys.exit(f"Stelle nicht eindeutig gefunden: {what}. Wurde index.html umgebaut? Dann dieses Skript anpassen.")
    return text.replace(old, new)


def cut(text, start, end, new, what):
    """Ersetzt alles von start (einschließlich) bis end (ausschließlich)."""
    a = text.find(start)
    b = text.find(end, a + 1)
    if a < 0 or b < 0:
        sys.exit(f"Stelle nicht gefunden: {what}")
    return text[:a] + new + text[b:]


def inline_app(index_path):
    """Liest eine Unter-App und baut CSS- und JS-Dateien direkt in ihr HTML ein."""
    folder = index_path.parent
    html = index_path.read_text(encoding="utf-8")

    def css(m):
        return "<style>\n" + (folder / m.group(1)).read_text(encoding="utf-8") + "\n</style>"

    def js(m):
        code = (folder / m.group(1)).read_text(encoding="utf-8")
        return "<script>\n" + code.replace("</script", "<\\/script") + "\n</script>"

    html = re.sub(r'<link rel="stylesheet" href="([^"]+)">', css, html)
    html = re.sub(r'<script src="([^"]+)"></script>', js, html)
    leftover = re.findall(r'(?:src|href)="(?!#|data:|https?:)([^"]+\.(?:js|css|png|jpg|svg))"', html)
    if leftover:
        sys.exit(f"{index_path}: diese Dateien konnte ich nicht einbauen: {leftover}")
    return html


page = (ROOT / "index.html").read_text(encoding="utf-8")

# 1. Alle eingebundenen Apps finden und einpacken
srcs = sorted(set(re.findall(r'kind:"app",src:"([^"]+)"', page)))
bundle = {}
for src in srcs:
    bundle[src] = base64.b64encode(inline_app(ROOT / src).encode("utf-8")).decode("ascii")
    print(f"  eingepackt: {src}")

# 2. Kopf: kein Manifest, Symbol direkt in der Datei
icon = base64.b64encode((ROOT / "icon-192.png").read_bytes()).decode("ascii")
page = cut(page, '<link rel="manifest"', "<style>",
           f'<link rel="icon" href="data:image/png;base64,{icon}">\n', "Kopfbereich")

# 3. Apps aus der Datei statt aus Ordnern laden
# Jede App wird als "srcdoc" direkt in den Rahmen geschrieben. So teilt sie den Speicher
# der Startseite (Fortschritt und XP zählen mit), und ihre internen Links (#/...) funktionieren
# auch dann, wenn die Datei heruntergeladen und vom Gerät geöffnet wird. Mit einer Blob-Adresse
# blockiert der Browser in diesem Fall jeden Seitenwechsel innerhalb der App.
loader = ("var BUNDLE=" + "{" + ",".join(f'"{k}":"{v}"' for k, v in bundle.items()) + "};\n"
          "function htmlOf(src){ /* App aus dieser Datei auspacken */\n"
          "  var b=atob(BUNDLE[src]),u=new Uint8Array(b.length);for(var i=0;i<b.length;i++)u[i]=b.charCodeAt(i);\n"
          "  return new TextDecoder().decode(u).replace(/<head>/i,'<head><base href=\"about:srcdoc\">');\n}\n")
page = replace_once(page, "function available(src){",
                    loader + "function available(src){ if(BUNDLE[src])return Promise.resolve(true);", "available()")
page = replace_once(page, """ext.href=t.src; ext.hidden=false; main.innerHTML='<iframe src="'+t.src+'" title="'+esc(t.name)+'"></iframe>';""",
                    """ext.hidden=true; var fr=document.createElement("iframe"); fr.title=t.name; main.innerHTML=""; if(BUNDLE[t.src])fr.srcdoc=htmlOf(t.src); else fr.src=t.src; main.appendChild(fr);""", "iframe")

# 4. Kein Installieren und kein Offline-Speicher (gibt es auf der Plattform nicht)
page = re.sub(r"\n\s*if\(!standalone\)h\+='<button class=\"btn ghost\" id=\"hinst\">[^\n]*", "", page)
page = cut(page, '/* Offline-Betrieb', "})();\n</script>", "", "Service Worker")

# 5. Texte für die interne Fassung
page = replace_once(page,
    "<li>Die Seite wird über GitHub Pages geladen. Dabei verarbeitet GitHub wie jeder Webserver technische Daten, zum Beispiel die IP-Adresse.</li>",
    "<li>Die Datei liegt auf der Lernplattform der Schule. Beim Herunterladen verarbeitet die Plattform wie jeder Server technische Daten, zum Beispiel die IP-Adresse.</li>",
    "Datenschutztext")
page = replace_once(page, "Unter <b>Info</b> oben rechts findest du das jederzeit wieder. Dort steht auch, wie du die App auf den Startbildschirm legst.",
                    "Unter <b>Info</b> oben rechts findest du das jederzeit wieder.", "Willkommenstext")
page = cut(page, """'<div class="card"><h3>Als App auf den Startbildschirm</h3>'""",
           """'<div class="card"><h3>Fortschritt löschen""",
           """'<div class="card"><h3>Ohne Internet nutzen</h3><ol><li>Die Datei von der Lernplattform herunterladen.</li>"""
           """<li>Die heruntergeladene Datei mit Chrome, Edge, Firefox oder Safari öffnen.</li>"""
           """<li>Immer dieselbe Datei im selben Browser öffnen, dann bleibt dein Fortschritt erhalten.</li></ol>"""
           """<p class="lead">Kommt eine neue Fassung, ersetze die alte Datei durch die neue an derselben Stelle.</p></div>'+\n"""
           """    '<div class="card"><h3>Quellen</h3><ul><li>NaWi „Der Weg der Nahrung“: neu formuliert nach der Materialsammlung """
           """„Der Weg der Nahrung“ des Bundeszentrums für Ernährung (BZfE/BLE).</li><li>Englisch „Acting green“: Übungen zum Workbook, Seiten 18–21.</li><li>Zucker-Spezial: in eigenen Worten nach zwei Videos zum Thema Zucker (Doku über Zucker und Gehirn; Wissensvideo „Macht Zucker süchtig?“).</li></ul>"""
           """<p class="lead">Nur für den Unterricht der Klasse 8.5, bitte nicht öffentlich weitergeben.</p></div>'+\n    """,
           "Info-Seite")
page = replace_once(page, 'var b=document.getElementById("inst");\n  b.onclick', 'var b=document.getElementById("inst");\n  if(b)b.onclick', "Installieren-Knopf")

OUT.parent.mkdir(exist_ok=True)
OUT.write_text(page, encoding="utf-8")
print(f"Fertig: {OUT.relative_to(ROOT)} ({OUT.stat().st_size // 1024} KB)")
