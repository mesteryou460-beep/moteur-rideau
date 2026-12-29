"""Turns page/index.html into the page stored in the app: fonts kept inside, version shown, nothing loaded from the internet."""
import re, shutil, sys, pathlib
version, dest = sys.argv[1], pathlib.Path(sys.argv[2])
s = pathlib.Path('page/index.html').read_text(encoding='utf8')
s, n = re.subn(r'<link rel="(?:preconnect|stylesheet)" href="https://fonts\.[^>]*>\n?', '', s)
assert n == 2, 'the two Google Fonts links were expected'
s, n = re.subn(r'<meta name="claude:search"[^>]*>\n?', '', s)
assert n == 1
plage = {'arabic': 'U+0600-06FF,U+0750-077F,U+200C-200E,U+2010-2011,U+FB50-FDFF,U+FE70-FEFC',
         'latin-ext': 'U+0100-02BA,U+02BD-02C5,U+1E00-1E9F,U+20A0-20AB,U+20AD-20C0',
         'latin': 'U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2212'}
faces = ''.join(f"@font-face{{font-family:Cairo;font-weight:200 1000;src:url(cairo-{k}.woff2) format('woff2');unicode-range:{v}}}\n" for k, v in plage.items())
s = s.replace('<style>', f'<style>\n{faces}</style>\n<script>self.VERSION="{version}"</script>\n<style>', 1)
# Android shows the page with its "WebView", updated by the Play Store. If it was never updated, the calculator
# cannot start: say what to do instead of showing a page that does not answer. This part is written for old engines.
s = s.replace('<body>', """<body>
<script>
try{new Function('a','return a?.b??0')}catch(e){document.write('<style>body>*{display:none!important}body>#vieux{display:block!important;padding:32px 20px;font-size:18px;line-height:1.6}#vieux p{margin:0 0 22px}#vieux i{font-style:normal;white-space:nowrap;unicode-bidi:isolate}#vieux a{display:block;padding:14px;border-radius:8px;background:#0f5ca8;color:#fff;font-weight:700;text-align:center;text-decoration:none}</style><div id="vieux"><p><b>Mise à jour nécessaire</b></p><p>Dans le Play Store, mettez à jour <i>Android System WebView</i> et <i>Chrome</i>, puis fermez et rouvrez cette application.</p><p dir="rtl">حدّث <i dir="ltr">Android System WebView</i> و <i dir="ltr">Chrome</i> من متجر <i dir="ltr">Play</i>، ثم أغلق هذا التطبيق وافتحه من جديد.</p><a href="https://play.google.com/store/apps/details?id=com.google.android.webview">Play Store</a></div>')}
</script>""", 1)
assert s.count('id="vieux"') == 1
assert not re.search(r'(?:src|href)="https://fonts|@import|url\(https?:', s), 'something would still be loaded from the internet'
dest.mkdir(parents=True, exist_ok=True)
(dest / 'index.html').write_text(s, encoding='utf8')
# the pictures of the parts
images = re.search(r"const KIND='([^']+)'", s)[1].split()
assert len(images) >= 39, images
(dest / 'img').mkdir(exist_ok=True)
for k in images:
    shutil.copy(f'page/img/{k}.webp', dest / 'img')
for k in plage:
    shutil.copy(f'polices/cairo-{k}.woff2', dest)
