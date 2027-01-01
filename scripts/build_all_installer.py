#!/usr/bin/env python3
"""Builds the combined installer (unsigned) from the 20 single installers.

usage: build_all_installer.py <dir with *-Installer.pkg> <work dir>
Writes <work>/distribution.xml, <work>/resources/ and <work>/flat/*.pkg
Then the workflow runs productbuild (sign) on it. macOS only (pkgutil).
"""
import os, re, shutil, subprocess, sys
from xml.sax.saxutils import escape, quoteattr

# repo/file prefix, title shown in the installer list, id part
PLUGINS = [
    ("TheOne", "The One", "theone"),
    ("Siren", "Siren", "siren"),
    ("Scrape", "Scrape", "scrape"),
    ("OneShooter", "One Shooter", "oneshooter"),
    ("QuadShooter", "Quad Shooter", "quadshooter"),
    ("Chop", "CHOP", "chop"),
    ("Chopper", "CHOPPER", "chopper"),
    ("Keeper", "KEEPER", "keeper"),
    ("Fourge", "FOURGE", "fourge"),
    ("DriftStation", "Drift Station", "driftstation"),
    ("Filterbank", "Filterbank", "filterbank"),
    ("Knack", "Knack", "knack"),
    ("Gain", "Gain", "gain"),
    ("Remember", "Remember", "remember"),
    ("Surge", "Surge", "surge"),
    ("DubDelay", "Dub Delay", "dubdelay"),
    ("Phased", "Phased", "phased"),
    ("Chorder", "Chorder", "chorder"),
    ("Grinder", "Grinder", "grinder"),
    ("Repetitor", "Repetitor", "repetitor"),
]

src, work = sys.argv[1], sys.argv[2]
exp, flat, res = (os.path.join(work, d) for d in ("expanded", "flat", "resources"))
for d in (exp, flat, res):
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)

choices, outline, refs = [], [], []
for name, title, pid in PLUGINS:
    pkg = os.path.join(src, f"{name}-Installer.pkg")
    if not os.path.isfile(pkg):
        sys.exit(f"missing: {pkg}")
    out = os.path.join(exp, name)
    subprocess.run(["pkgutil", "--expand", pkg, out], check=True)
    dist = open(os.path.join(out, "Distribution"), encoding="utf-8").read()
    found = re.findall(r'<pkg-ref id="([^"]+)"[^>]*?version="([^"]+)"[^>]*>([^<]+\.pkg)</pkg-ref>', dist)
    if not found:
        # attribute order may differ
        found = [(m[0], m[1], m[2]) for m in re.findall(r'<pkg-ref[^>]*?id="([^"]+)"[^>]*?version="([^"]+)"[^>]*>\s*([^<\s]+\.pkg)\s*</pkg-ref>', dist)]
    if not found:
        print(dist)
        sys.exit(f"no pkg-ref with file found in {name}")
    ids = []
    for ref_id, version, fname in found:
        fname = fname.strip().lstrip('#')   # productbuild writes '#Name.pkg'
        comp = os.path.join(out, fname)
        target = os.path.join(flat, fname)
        if os.path.isdir(comp):
            subprocess.run(["pkgutil", "--flatten", comp, target], check=True)
        elif os.path.isfile(comp):
            shutil.copy(comp, target)
        else:
            sys.exit(f"component missing: {comp}")
        refs.append(f'    <pkg-ref id={quoteattr(ref_id)} version={quoteattr(version)} onConclusion="none">{escape(fname)}</pkg-ref>')
        ids.append(ref_id)
    cid = f"ch.danikoenig.all.{pid}"
    outline.append(f'        <line choice="{cid}"/>')
    inner = "".join(f'\n        <pkg-ref id={quoteattr(i)}/>' for i in ids)
    choices.append(f'    <choice id="{cid}" title={quoteattr(title)} start_selected="true">{inner}\n    </choice>')
    print(f"{name}: {len(ids)} components")

dist_xml = f'''<?xml version="1.0" encoding="utf-8"?>
<installer-gui-script minSpecVersion="2">
    <title>Dani Koenig - All Plugins</title>
    <welcome file="welcome.txt" mime-type="text/plain"/>
    <conclusion file="conclusion.txt" mime-type="text/plain"/>
    <options customize="always" require-scripts="false" hostArchitectures="arm64"/>
    <domains enable_localSystem="true" enable_currentUserHome="false" enable_anywhere="false"/>
    <volume-check>
        <allowed-os-versions>
            <os-version min="11.0"/>
        </allowed-os-versions>
    </volume-check>
    <choices-outline>
{chr(10).join(outline)}
    </choices-outline>
{chr(10).join(choices)}
{chr(10).join(refs)}
</installer-gui-script>
'''
open(os.path.join(work, "distribution.xml"), "w", encoding="utf-8").write(dist_xml)
for f in ("welcome.txt", "conclusion.txt"):
    shutil.copy(os.path.join("installer", f), res)
print("distribution.xml written")
