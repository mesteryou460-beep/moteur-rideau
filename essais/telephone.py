#!/usr/bin/env python3
"""Uses the app on a connected Android phone or emulator the way a person would, without internet, and stops at the
first thing that does not work. Usage: python3 essais/telephone.py <folder for the screenshots>"""
import pathlib
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

APK, AVANT, PAQUET = 'apk/Moteur-rideau.apk', 'avant.apk', 'dz.moteurrideau'  # AVANT: the version people have now, if there is one
IMAGES = pathlib.Path(sys.argv[1])
IMAGES.mkdir(parents=True, exist_ok=True)


def adb(*a):
    return subprocess.run(['adb', *a], capture_output=True, text=True, errors='replace', timeout=180)


def sh(commande):
    return adb('shell', commande).stdout


def photo(nom):
    (IMAGES / f'{nom}.png').write_bytes(subprocess.run(['adb', 'exec-out', 'screencap', '-p'], capture_output=True, timeout=60).stdout)


DEPUIS = ''  # when the app was last started


class Recommence(Exception):
    """Something outside the app closed it: the test starts again from the beginning."""


def fermetures():
    """Why Android has closed the app since it was last started."""
    journal = adb('logcat', '-d', '-T', DEPUIS, '-b', 'main,system,events,crash').stdout.splitlines() if DEPUIS else []
    raisons = [m for m in journal if PAQUET in m and re.search('am_proc_died|am_crash|am_anr|am_kill|FATAL EXCEPTION|has died', m) or "crash wasn't handled" in m]
    if any('in dying proc com.google.android.gms' in m for m in raisons):  # Android then closes every app that was using them
        raise Recommence('les services Google de ce téléphone ont redémarré')
    return raisons


def rate(quoi):
    fermetures()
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
            vus = [(re.sub(r'\s+', ' ', ' '.join(filter(None, (n.get('text'), n.get('content-desc'))))), n.get('class'), *map(int, re.findall(r'-?\d+', n.get('bounds'))))
                   for n in ET.fromstring(x.strip()).iter('node')]
            # a slow emulator may say that its home screen or another app of its own does not answer: put that aside
            panne = next((v[0] for v in vus if re.search("isn.t responding|has stopped|keeps stopping", v[0])), None)
            bouton = panne and 'Moteur rideau' not in panne and next((v for m in ('Wait', 'Close app', 'OK') for v in vus if v[0].strip() == m), None)
            if not bouton:
                return vus
            print('--   ', panne, flush=True)
            sh(f'input tap {(bouton[2] + bouton[4]) // 2} {(bouton[3] + bouton[5]) // 2}')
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
        if secondes > 5 and time.time() > fin - secondes + 6:
            revient()
        time.sleep(1)


def voit(mots, secondes=30):
    """Waits for these words, even when the page writes them in several pieces."""
    fin = time.time() + secondes
    while mots not in ' '.join(n[0] for n in ecran()):
        if time.time() > fin:
            rate(f'« {mots} » n’apparaît pas')
        if time.time() > fin - secondes + 6:
            revient()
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


def couleurs(pas=8):
    """The screen as (x, y, red, green, blue), one point out of `pas`."""
    brut = subprocess.run(['adb', 'exec-out', 'screencap'], capture_output=True, timeout=60).stdout
    l, h = int.from_bytes(brut[:4], 'little'), int.from_bytes(brut[4:8], 'little')
    px = brut[len(brut) - 4 * l * h:]
    return [(x, y, px[4 * (y * l + x)], px[4 * (y * l + x) + 1], px[4 * (y * l + x) + 2])
            for y in range(0, h, pas) for x in range(0, l, pas)]


def disque(secondes=20):
    """Middle of the yellow disc of images/essai.png among the phone's pictures, or None."""
    fin = time.time() + secondes
    while time.time() < fin:
        p = [(x, y) for x, y, r, v, b in couleurs() if r > 170 and v > 150 and b < 120 and r - b > 90]
        if len(p) > 60:
            return sorted(x for x, _ in p)[len(p) // 2], sorted(y for _, y in p)[len(p) // 2]
        time.sleep(2)
    return None


def appui(x, y):
    """A touch as long as a finger's."""
    sh(f'input swipe {x} {y} {x} {y} 90')


def doigt(x, y):
    """A touch on the emulator's glass itself, which Android cannot tell from a real finger."""
    for appuye in '10':
        r = adb('emu', 'event', 'mouse', str(x), str(y), '0', appuye)
        time.sleep(.12)
    if 'KO' in r.stdout + r.stderr:
        print('--   ', (r.stdout + r.stderr).strip()[:120], flush=True)


def demarre():
    global DEPUIS
    DEPUIS = sh('date "+%m-%d %H:%M:%S.000"').strip()
    sh(f'am start -W -n {PAQUET}/.MainActivity')


def revient():
    """With the phone's home screen in front: stops the test if the app has closed by itself, otherwise goes back to it."""
    if not re.search('launcher', sh('dumpsys window | grep mCurrentFocus'), re.I):
        return
    raisons = fermetures()
    if raisons:
        rate('l’application s’est fermée toute seule : ' + ' / '.join(x[:200] for x in raisons[:4]))
    print('--    l’accueil du téléphone est passé devant sans que l’application se ferme', flush=True)
    demarre()
    time.sleep(3)


VERSION = re.search(r'^VERSION=([\d.]+)', pathlib.Path('construire.sh').read_text(encoding='utf8'), re.M)[1]
ANDROID = sh('getprop ro.build.version.release').strip()
API = int(sh('getprop ro.build.version.sdk'))
L, H = map(int, re.findall(r'(\d+)x(\d+)', sh('wm size'))[-1])
WEBVIEW = re.search(r'versionName=(\S+)', sh('dumpsys package com.google.android.webview') + sh('dumpsys package com.android.webview') + ' versionName=?')[1]
print(f'Android {ANDROID} (API {API}), écran {L}x{H}, WebView {WEBVIEW}', flush=True)
sh('settings put secure show_ime_with_hard_keyboard 1; settings put system accelerometer_rotation 0; settings put system user_rotation 0')


def installe(apk, *options):
    r = adb('install', *options, apk)
    verifie('Success' in r.stdout, f'installation de {apk} ' + (r.stdout + r.stderr).strip()[-80:])
    demarre()


def premier_ecran(secondes=120):
    """What the app shows once started: 'calcul', 'ancien' (this phone's page engine is too old) or None."""
    fin = time.time() + secondes
    while time.time() < fin:
        mots = ' '.join(n[0] for n in ecran())
        if 'Moteur 25 Nm' in mots:
            return 'calcul'
        if 'Mise à jour nécessaire' in mots:
            return 'ancien'
        if 'Calcul moteur rideau' not in mots:
            demarre()  # a phone still starting may put its home screen back in front
            time.sleep(3)
    return None


def calme(secondes=30, au_plus=180):
    """Waits until Google's services, which often restart just after a phone starts, have kept running for a while."""
    depuis, avant, limite = time.time(), None, time.time() + au_plus
    while time.time() < limite and time.time() - depuis < secondes:
        pid = sh('pidof com.google.android.gms.persistent').strip()
        if pid != avant:
            depuis, avant = time.time(), pid
        time.sleep(3)


def scenario():
    global L, H
    adb('uninstall', PAQUET)
    sh('settings put system user_rotation 0')
    L, H = min(L, H), max(L, H)
    # Someone who already has the version people download today installs the new one over it: the list must still be there.
    if pathlib.Path(AVANT).exists():
        installe(AVANT)
        if premier_ecran() == 'calcul':
            p = descend('Ajouter à la liste')
            sh(f'input tap {p[0]} {p[1]}')
            time.sleep(3)
            installe(APK, '-r')
            version = re.search(r'versionName=(\S+)', sh(f'dumpsys package {PAQUET}') + 'versionName=?')[1]
            verifie(version == VERSION and premier_ecran() == 'calcul', f'la version {version} s’installe par-dessus l’ancienne')
            touche('Liste', bas=.3)
            voit('240 × 220')
            print('ok    la mise à jour garde la liste', flush=True)
        adb('uninstall', PAQUET)

    adb('logcat', '-c')
    installe(APK)
    vu = premier_ecran()
    pret, ancien = vu == 'calcul', vu == 'ancien'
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
        sh(f'input tap {p[0]} {p[1]}')  # the picture carries the name of the part
        voit('Changer la photo')
        photo('8-grande-image')
        adb('push', 'images/essai.png', '/sdcard/Pictures/essai.png')
        sh('am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file:///sdcard/Pictures/essai.png')
        sh('content call --uri content://media --method scan_volume --arg external_primary')
        touche('Changer la photo')
        time.sleep(5)
        devant = sh('dumpsys activity activities | grep -i resumed')
        verifie(PAQUET not in devant.split('ResumedActivity')[-1] or re.search('Chooser|Resolver', devant), '« Changer la photo » ouvre les images du téléphone')
        sh('input keyevent KEYCODE_BACK')
        time.sleep(3)
        verifie(cherche('Changer la photo', 10), 'sans choisir de photo, on revient à la grande image')
        touche('Changer la photo')
        time.sleep(4)
        p = disque()
        photo('9-choix')
        verifie(p, 'la photo d’essai est proposée')
        choisie = False
        for geste in (appui, doigt, appui, doigt):
            geste(*p)
            choisie = cherche('Remettre l’image d’origine', 8)
            if choisie:
                print(f'ok    photo choisie ({geste.__name__})', flush=True)
                break
            p = disque(4) or p
        if choisie or API >= 33:
            voit('Remettre l’image d’origine')
            time.sleep(3)
            photo('10-ma-photo')
            verifie(disque(5), 'la photo choisie remplace l’image')
            touche('Remettre l’image d’origine')
            time.sleep(2)
            verifie(not disque(3) and cherche('Changer la photo', 10), 'l’image d’origine revient')
        else:  # the picture list of Android 11 and 12 does not take every simulated touch: not something the app decides
            print('--    la liste d’images de ce téléphone ignore les touches simulées', flush=True)
            sh('input keyevent KEYCODE_BACK')
            time.sleep(3)
            verifie(cherche('Changer la photo', 10), 'on revient à la grande image')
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
            time.sleep(4)
            photo('12-nuit')
            clairs = [r + v + b > 600 for x, y, r, v, b in couleurs(16)]
            if int(WEBVIEW.split('.')[0]) >= 105:  # before, the page engine does not follow the phone's colours
                verifie(sum(clairs) < .2 * len(clairs), 'la page passe en sombre avec le téléphone')
            sh(f'am force-stop {PAQUET}')
            demarre()
            voit('Moteur 25 Nm', secondes=60)
            photo('13-nuit-calcul')
            sh('cmd uimode night no')
            time.sleep(3)

        if API >= 26:
            sh(f'am force-stop {PAQUET}')
            adb('root')
            adb('wait-for-device')
            time.sleep(3)
            demarre()
            voit('Moteur 25 Nm', secondes=60)
            onglet = cherche('Liste', bas=.3)
            verifie(onglet, 'l’onglet « Liste » est là')
            sh(f'input tap {onglet[0]} {onglet[1]}')
            time.sleep(3)
            moteur = [m.split()[1] for m in sh('ps -A').splitlines() if 'webview' in m and 'sandboxed_process' in m]
            avant, liste = sh(f'pidof {PAQUET}').strip(), couleurs(16)
            if moteur and avant:
                sh('kill -9 ' + ' '.join(moteur))
                time.sleep(6)
                sh(f'input tap {onglet[0]} {onglet[1]}')
                time.sleep(3)
                photo('14-memoire-reprise')
                pareils = [a == b for a, b in zip(liste, couleurs(16))]  # the whole screen, strips behind the clock and the bar included
                verifie(sh(f'pidof {PAQUET}').strip() == avant and sum(pareils) > .97 * len(pareils),
                        'si Android reprend la mémoire de la page, l’application la refait sans se fermer, avec la liste')
            else:
                print('--    page et application dans le même processus sur ce téléphone', flush=True)

    plantage = adb('logcat', '-d', '-b', 'crash').stdout
    verifie(PAQUET not in plantage, 'aucun plantage')
    print('Tout marche.' if not ancien else 'L’application prévient correctement.')


calme()
for reste in (2, 1, 0):
    try:
        scenario()
        break
    except Recommence as pourquoi:
        print('--   ', pourquoi, flush=True)
        if not reste:
            sys.exit('RATÉ : ' + str(pourquoi))
        calme()
