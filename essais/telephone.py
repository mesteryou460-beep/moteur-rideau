#!/usr/bin/env python3
"""Uses the app on a connected Android phone or emulator the way a person would, without internet, and stops at the
first thing that does not work. Usage: python3 essais/telephone.py <folder for the screenshots>"""
import pathlib
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

APK, PAQUET = 'apk/Moteur-rideau.apk', 'dz.moteurrideau'
IMAGES = pathlib.Path(sys.argv[1])
IMAGES.mkdir(parents=True, exist_ok=True)


def adb(*a):
    return subprocess.run(['adb', *a], capture_output=True, text=True, errors='replace', timeout=180)


def sh(commande):
    return adb('shell', commande).stdout


def photo(nom):
    (IMAGES / f'{nom}.png').write_bytes(subprocess.run(['adb', 'exec-out', 'screencap', '-p'], capture_output=True, timeout=60).stdout)


def rate(quoi):
    photo('erreur')
    (IMAGES / 'erreur.txt').write_text(quoi + '\n\n' + '\n'.join(sorted({m for m, *_ in ecran() if m})) + '\n\n' + adb('logcat', '-d', '-t', '400').stdout)
    sys.exit('RATÉ : ' + quoi)


def verifie(vrai, quoi):
    if not vrai:
        rate(quoi)
    print('ok   ', quoi, flush=True)


def ecran():
    """Everything readable on the screen: (words, kind, left, top, right, bottom)."""
    for _ in range(10):
        x = sh('rm -f /sdcard/v.xml; uiautomator dump /sdcard/v.xml >/dev/null 2>&1; cat /sdcard/v.xml 2>/dev/null')
        if x.lstrip().startswith('<?xml'):
            return [(re.sub(r'\s+', ' ', ' '.join(filter(None, (n.get('text'), n.get('content-desc'))))), n.get('class'), *map(int, re.findall(r'-?\d+', n.get('bounds'))))
                    for n in ET.fromstring(x.strip()).iter('node')]
        time.sleep(1)
    return []


def cherche(mots, secondes=30, haut=0.0, bas=1.0, exact=False):
    """Middle of the first visible element with these words, or None."""
    fin = time.time() + secondes
    while True:
        for texte, _, g, h, d, b in ecran():
            y = (h + b) / 2
            if (texte.strip() == mots if exact else mots in texte) and d > g and b > h and haut * H <= y <= bas * H and 0 <= (g + d) / 2 <= L:
                return (g + d) // 2, (h + b) // 2
        if time.time() > fin:
            return None
        time.sleep(1)


def voit(mots, secondes=30):
    """Waits for these words, even when the page writes them in several pieces."""
    fin = time.time() + secondes
    while mots not in ' '.join(n[0] for n in ecran()):
        if time.time() > fin:
            rate(f'« {mots} » n’apparaît pas')
        time.sleep(1)
    print(f'ok    « {mots} » est affiché', flush=True)


def touche(mots, **k):
    p = cherche(mots, **k)
    verifie(p, f'« {mots} » est là, touché')
    sh(f'input tap {p[0]} {p[1]}')
    time.sleep(1.2)


def descend(mots, **k):
    """Scrolls down until the words are in the middle part of the screen."""
    for _ in range(25):
        p = cherche(mots, 0, 0.3, 0.88, **k)
        if p:
            return p
        sh(f'input swipe {L//2} {int(H*.72)} {L//2} {int(H*.42)} 500')
        time.sleep(.6)
    rate(f'« {mots} » introuvable en descendant')


def monte(mots, **k):
    """Scrolls back up until the words are near the top of the screen."""
    for _ in range(25):
        if cherche(mots, 0, 0, .3, **k):
            return
        sh(f'input swipe {L//2} {int(H*.35)} {L//2} {int(H*.9)} 200')
        time.sleep(.6)
    rate(f'« {mots} » introuvable en remontant')


def page():
    """Place taken by the page itself."""
    return next((n[2:] for n in ecran() if n[1] == 'android.webkit.WebView'), None)


def demarre():
    sh(f'am start -W -n {PAQUET}/.MainActivity')


ANDROID = sh('getprop ro.build.version.release').strip()
API = int(sh('getprop ro.build.version.sdk'))
L, H = map(int, re.findall(r'(\d+)x(\d+)', sh('wm size'))[-1])
WEBVIEW = re.search(r'versionName=(\S+)', sh('dumpsys package com.google.android.webview') + sh('dumpsys package com.android.webview') + ' versionName=?')[1]
print(f'Android {ANDROID} (API {API}), écran {L}x{H}, WebView {WEBVIEW}', flush=True)
sh('settings put secure show_ime_with_hard_keyboard 1; settings put system accelerometer_rotation 0; settings put system user_rotation 0')
adb('uninstall', PAQUET)
adb('logcat', '-c')
r = adb('install', APK)
verifie('Success' in r.stdout, 'installation ' + (r.stdout + r.stderr).strip()[-80:])
demarre()

fin = time.time() + 90
pret = ancien = None
while time.time() < fin and not (pret or ancien):
    mots = ' '.join(n[0] for n in ecran())
    pret, ancien = 'Moteur 25 Nm' in mots, 'Mise à jour nécessaire' in mots
    if not (pret or ancien) and PAQUET not in sh('dumpsys window windows | grep -i mCurrentFocus') + sh('dumpsys activity activities | grep -i resumed'):
        demarre()  # a phone still starting may put its home screen back in front
        time.sleep(3)
if ancien:
    photo('1-mise-a-jour')
    print('ok    le moteur de page de ce téléphone est trop ancien : l’application le dit', flush=True)
else:
    verifie(pret, 'le calcul de départ donne « Moteur 25 Nm »')
    photo('1-calcul')
    g, h, d, b = page()
    verifie(h > 0 and b <= H, f'la page est sous la barre d’état et au-dessus du bas ({h} à {b} sur {H})')

    touche('Pièces', exact=True)
    voit('Quel caisson ?')
    photo('2-pieces')
    sh('input keyevent KEYCODE_BACK')
    voit('couple à prévoir')

    descend('Largeur')
    champ = next((n for n in ecran() if n[1] == 'android.widget.EditText' and n[5] < .9 * H and n[3] > .2 * H), None)
    verifie(champ, 'le champ de la largeur est là')
    sh(f'input tap {(champ[2]+champ[4])//2} {(champ[3]+champ[5])//2}')
    time.sleep(3)
    photo('3-clavier')
    if 'mInputShown=true' in sh('dumpsys input_method'):
        g, h, d, b = page()
        verifie(b < .8 * H, f'le clavier ne cache pas la page (elle s’arrête à {b} sur {H})')
        sh('input keyevent KEYCODE_BACK')
        time.sleep(1)
    else:
        print('--    clavier non affiché sur cet émulateur', flush=True)

    p = descend('Ajouter à la liste')
    sh(f'input tap {p[0]} {p[1]}')
    time.sleep(2)
    monte('Liste')
    touche('Liste', bas=.3)
    voit('240 × 220')
    photo('4-liste')

    p = descend('Envoyer')
    sh(f'input tap {p[0]} {p[1]}')
    time.sleep(4)
    photo('5-envoyer')
    verifie(re.search('ChooserActivity|ResolverActivity', sh('dumpsys activity activities')), '« Envoyer » ouvre le choix de l’application (WhatsApp, SMS…)')
    sh('input keyevent KEYCODE_BACK')
    time.sleep(2)

    monte('Moteurs', exact=True)
    touche('Moteurs', exact=True, bas=.3)
    voit('Accessoires par moteur')
    photo('6-accessoires')
    p = descend('Couronne et roue')
    photo('7-images')
    sh(f'input tap {p[0]} {p[1] - int(.09 * H)}')  # the picture is above its name
    voit('Voir la vraie photo chez Oasis') if not cherche('Changer la photo', 8) else None
    photo('8-grande-image')
    adb('push', 'images/essai.png', '/sdcard/Pictures/essai.png')
    sh('am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file:///sdcard/Pictures/essai.png')
    touche('Changer la photo')
    time.sleep(5)
    photo('9-choix')
    devant = sh('dumpsys activity activities | grep -i resumed')
    verifie(PAQUET not in devant.split('ResumedActivity')[-1] or re.search('Chooser|Resolver', devant), '« Changer la photo » ouvre les images du téléphone')
    p = cherche('essai.png', 12) or cherche('essai', 1)
    if p:
        sh(f'input tap {p[0]} {p[1]}')
        time.sleep(4)
        voit('Remettre l’image d’origine')
        photo('10-ma-photo')
        print('ok    la photo choisie remplace l’image', flush=True)
        touche('Remettre l’image d’origine')
    else:
        print('--    image d’essai introuvable dans le choix de ce téléphone', flush=True)
        sh('input keyevent KEYCODE_BACK')
        time.sleep(3)
    verifie(cherche('Changer la photo', 10), 'l’image est toujours ouverte')
    sh('input keyevent KEYCODE_BACK')
    time.sleep(2)
    verifie(not cherche('Fermer', 0) and cherche('Couronne et roue', 5), 'le bouton retour ferme la grande image sans quitter la page')

    sh(f'am force-stop {PAQUET}')
    demarre()
    voit('Moteur 25 Nm', secondes=60)
    touche('Liste', bas=.3)
    voit('240 × 220')
    print('ok    la liste est gardée après fermeture', flush=True)

    sh('settings put system user_rotation 1')
    time.sleep(4)
    photo('11-couche')
    L, H = H, L
    voit('Liste des rideaux')
    L, H = H, L
    sh('settings put system user_rotation 0')
    time.sleep(3)

    if API >= 29:
        sh('cmd uimode night yes')
        time.sleep(5)
        demarre()
        voit('Liste des rideaux')
        touche('Calcul', exact=True, bas=.3)
        voit('Moteur 25 Nm')
        photo('12-nuit')
        sh('cmd uimode night no')
        time.sleep(3)

plantage = adb('logcat', '-d', '-b', 'crash').stdout
verifie(PAQUET not in plantage, 'aucun plantage')
print('Tout marche.' if not ancien else 'L’application prévient correctement.')
