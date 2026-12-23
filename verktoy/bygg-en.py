#!/usr/bin/env python3
"""Lager den engelske utgaven (/en) fra de norske sidene.

Kjør  python3 verktoy/bygg-en.py  etter hver endring i index.html, spill/ eller
gavekort/. Oversettelsene ligger i verktoy/en/*.txt, én per linje:
    norsk tekst ==> engelsk tekst
Skriptet stopper hvis en norsk tekst ikke finnes lenger, eller hvis det står
igjen norsk tekst på de engelske sidene. Rett da linjen i txt-filen.
Rediger aldri filene i en/ for hånd – de skrives over.
"""
import re, sys
from pathlib import Path

ROT = Path(__file__).resolve().parent.parent
SIDER = [
    ("index.html", "en/index.html", "forside.txt"),
    ("spill/index.html", "en/play/index.html", "spill.txt"),
    ("gavekort/index.html", "en/gift-card/index.html", "gavekort.txt"),
]
MERKE = "<!-- Laget av verktoy/bygg-en.py. Ikke rediger denne filen for hånd. -->\n"
# Verdier og adresser som skal være norske også på den engelske siden
TILLATT = [r'value="[^"]*"', r"\bname=\S+", r"/\*.*?\*/", r"<!--.*?-->", r"(?m)^\s*//.*$", r";\s+//.*",
           r"Selåsvatn", r"Åmli", r"Håkon Mjønes", r"<style.*?</style>", r"\[value=\"[^\"]*\"\]",
           r"var SMAA.*", r"\(angrerettloven\)", r"\(Datatilsynet\)",
           r"const kr = n =>", r"Forhåndsbestilling Bibelquiz"]


def les_par(fil):
    par = []
    for nr, linje in enumerate(fil.read_text("utf-8").split("\n"), 1):
        if not linje.strip():
            continue
        if " ==> " not in linje:
            sys.exit(f"{fil.name}:{nr}: mangler ' ==> '")
        no, en = linje.split(" ==> ", 1)
        par.append(tuple(t.replace("\\n", "\n").replace("\\\\'", "\\'") for t in (no, en)))
    return sorted(par, key=lambda p: -len(p[0]))


def bytt_sprakvalg(t):
    """Språklenken peker motsatt vei på den engelske siden."""
    def f(m):
        a = m.group(0)
        a = re.sub(r'href="/en/play/"', 'href="/spill/"', a)
        a = re.sub(r'href="/en/"', 'href="/"', a)
        return a.replace('lang="en" hreflang="en"', 'lang="nb" hreflang="nb"').replace(">English<", ">Norsk<")
    return re.sub(r'<a [^>]*data-sprak[^>]*>English</a>', f, t)


feil = []
for kilde, mal, ordliste in SIDER:
    t = (ROT / kilde).read_text("utf-8")
    # hreflang-lenkene er like på begge språk og skal ikke oversettes
    lenker = re.findall(r'<link rel="alternate"[^>]*>', t)
    for j, l in enumerate(lenker):
        t = t.replace(l, f"\x01{j}\x01")
    alle = []
    for i, (no, en) in enumerate(les_par(ROT / "verktoy/en" / ordliste)):
        if no not in t:
            feil.append(f"{kilde}: fant ikke «{no[:90]}»")
            continue
        # Plassholder hindrer at ferdig oversatt tekst blir oversatt en gang til
        t = t.replace(no, f"\x00{i}\x00")
        alle.append((f"\x00{i}\x00", en))
    for plass, en in alle:
        t = t.replace(plass, en)
    for j, l in enumerate(lenker):
        t = t.replace(f"\x01{j}\x01", l)
    t = bytt_sprakvalg(t)
    t = t.replace("<head>\n", "<head>\n" + MERKE, 1)
    sjekk = t
    for m in TILLATT:
        sjekk = re.sub(m, "", sjekk, flags=re.S if "style" in m or "<!--" in m or "/\\*" in m else 0)
    for m in re.finditer(r"[^\n\"'>]{0,40}(?:[æøåÆØÅ]|\b(?:og|ikke|eller|med|du|dere|spørsmål|poeng|kort|kr|til|av|lag|siffer)\b(?=[ .,!?<\"']))[^\n\"'<]{0,40}", sjekk):
        s = m.group(0)
        if re.search(r"[æøåÆØÅ]|[ >\"'](og|ikke|eller|med|du|dere|poeng|kort|kr|siffer)[ .,!?<\"']", " " + s + " "):
            feil.append(f"{mal}: norsk tekst igjen? «{s.strip()}»")
    (ROT / mal).parent.mkdir(parents=True, exist_ok=True)
    (ROT / mal).write_text(t, "utf-8")

tv = ROT / "en/tv/index.html"
tv.parent.mkdir(parents=True, exist_ok=True)
tv.write_text('<meta name="robots" content="noindex">\n<meta http-equiv="refresh" content="0;url=../play/index.html#tv">\n', "utf-8")

if feil:
    print("\n".join(feil))
    sys.exit(1)
print("Ferdig: en/, en/play/, en/gift-card/ og en/tv/")
