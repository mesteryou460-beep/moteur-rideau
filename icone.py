"""Draws the app icon: a roller shutter half down, with its motor (pink) in the box.
Writes the Android vector for recent phones and icone.svg, from which the PNGs of older phones are made."""
Z = 0.95  # size inside the 108 x 108 square; the round mask of the launcher keeps a circle of radius 36 around 54,54
c = lambda v: round(54 + (v - 54) * Z, 2)


def rect(x1, y1, x2, y2, r=0):
    x1, y1, x2, y2, r = c(x1), c(y1), c(x2), c(y2), round(r * Z, 2)
    if not r:
        return f'M{x1},{y1}H{x2}V{y2}H{x1}Z'
    a = f'A{r},{r} 0 0 1 '
    return (f'M{x1+r:.2f},{y1}H{x2-r:.2f}{a}{x2},{y1+r:.2f}V{y2-r:.2f}{a}{x2-r:.2f},{y2}'
            f'H{x1+r:.2f}{a}{x1},{y2-r:.2f}V{y1+r:.2f}{a}{x1+r:.2f},{y1}Z')


formes = [
    ('#4a8fd1', rect(32, 40, 76, 78)),                                    # glass
    ('#ffffff', rect(29.5, 29, 78.5, 42.5, 2.5)),                         # box
    ('#ff5c94', rect(50, 32.6, 75, 38.9, 3.15)),                          # motor
    ('#ffffff', rect(29.5, 38, 33.5, 80) + rect(74.5, 38, 78.5, 80)),     # side guides
    ('#ffffff', ''.join(rect(35, y, 73, y + 5.6) for y in (44.4, 51.6, 58.8))),  # slats
    ('#b9cbdb', rect(35, 66, 73, 69.6, 1)),                               # bottom bar
]
vec = ''.join(f'    <path android:fillColor="{f}" android:pathData="{d}" />\n' for f, d in formes)
open('res/drawable/icone_avant.xml', 'w').write(f'''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">
{vec}</vector>
''')
open('res/mipmap-anydpi-v26/icone.xml', 'w').write('''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/icone_fond" />
    <foreground android:drawable="@drawable/icone_avant" />
</adaptive-icon>
''')
art = ''.join(f'<path fill="{f}" d="{d}"/>' for f, d in formes)
# older phones: a square with rounded corners
open('icone.svg', 'w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="19 19 70 70">'
                             f'<rect x="21" y="21" width="66" height="66" rx="14" fill="#0f5ca8"/>{art}</svg>\n')
if __import__('sys').argv[1:]:  # preview of the round launcher icon
    open(__import__('sys').argv[1], 'w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="18 18 72 72"><clipPath id="r"><circle cx="54" cy="54" r="36"/></clipPath>'
                                               f'<g clip-path="url(#r)"><rect width="108" height="108" fill="#0f5ca8"/>{art}</g></svg>')
