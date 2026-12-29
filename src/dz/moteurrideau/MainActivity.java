package dz.moteurrideau;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.LinearLayout;

import java.io.ByteArrayInputStream;
import java.io.IOException;

/** Shows the calculator, which is a web page kept inside the app: it needs no internet. */
public class MainActivity extends Activity {
    /** Address Google reserves for pages stored in an app. Nothing is fetched from it. */
    private static final String SITE = "https://appassets.androidplatform.net/";
    private LinearLayout cadre;
    private WebView web; // null when Android has taken its memory back while the app was hidden
    private boolean visible;
    private int chutes; // times the page's engine broke down by itself
    private ValueCallback<Uri[]> choix; // the page waiting for a picture
    private static final int PHOTO = 1;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        cadre = cadre();
        setContentView(cadre);
        page(state);
    }

    /** Puts the page in its place, where it was if Android gives its state back. */
    private void page(Bundle state) {
        web = new WebView(this);
        web.setBackgroundColor(getResources().getColor(R.color.fond));
        cadre.addView(web, 1, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1));
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true); // keeps the list of shutters on the phone
        s.setAllowFileAccess(false);
        web.addJavascriptInterface(new Telephone(), "Telephone");
        web.setWebViewClient(new Pages());
        web.setWebChromeClient(new Photos());
        if (state == null || web.restoreState(state) == null) web.loadUrl(SITE + "index.html");
    }

    @Override
    protected void onStart() {
        super.onStart();
        visible = true;
        if (web == null) page(null);
    }

    @Override
    protected void onStop() {
        visible = false;
        super.onStop();
    }

    private void enlever() {
        if (web == null) return;
        cadre.removeView(web);
        web.destroy();
        web = null;
        choix = null;
    }

    /**
     * The page between two strips. From Android 15 an app is drawn under the status bar, the
     * navigation bar and the keyboard, so the strips take their height. On older phones they stay at 0.
     */
    private LinearLayout cadre() {
        LinearLayout cadre = new LinearLayout(this);
        cadre.setOrientation(LinearLayout.VERTICAL);
        cadre.setBackgroundColor(getResources().getColor(R.color.fond));
        final View haut = new View(this), bas = new View(this);
        haut.setBackgroundColor(getResources().getColor(R.color.tete));
        bas.setBackgroundColor(getResources().getColor(R.color.pied));
        cadre.addView(haut, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0));
        cadre.addView(bas, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0));
        cadre.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
            @Override
            public WindowInsets onApplyWindowInsets(View v, WindowInsets in) {
                haut.getLayoutParams().height = in.getSystemWindowInsetTop();
                bas.getLayoutParams().height = in.getSystemWindowInsetBottom();
                v.setPadding(Math.max(in.getSystemWindowInsetLeft(), encoche(in, "Left")), 0,
                        Math.max(in.getSystemWindowInsetRight(), encoche(in, "Right")), 0);
                v.requestLayout();
                return in.consumeSystemWindowInsets();
            }
        });
        return cadre;
    }

    /** Width taken by the camera hole when the phone is held sideways (Android 9 and later). */
    private static int encoche(WindowInsets in, String cote) {
        if (Build.VERSION.SDK_INT < 28 || in.getSystemWindowInsetTop() == 0) return 0;
        try {
            Object trou = WindowInsets.class.getMethod("getDisplayCutout").invoke(in);
            return trou == null ? 0 : (Integer) trou.getClass().getMethod("getSafeInset" + cote).invoke(trou);
        } catch (ReflectiveOperationException e) {
            return 0;
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle state) {
        super.onSaveInstanceState(state);
        if (web != null) web.saveState(state);
    }

    @Override
    public void onBackPressed() {
        if (web == null) {
            finish();
            return;
        }
        // the page first closes a picture shown large, if there is one
        web.evaluateJavascript("!!(self.retour&&self.retour())", new ValueCallback<String>() {
            @Override
            public void onReceiveValue(String ferme) {
                if ("true".equals(ferme)) return;
                if (web != null && web.canGoBack()) web.goBack();
                else finish();
            }
        });
    }

    @Override
    protected void onDestroy() {
        enlever();
        super.onDestroy();
    }

    /** Lets "Changer la photo" open the phone's pictures: without this a WebView ignores the button. */
    public class Photos extends WebChromeClient {
        @Override
        public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> reponse, FileChooserParams p) {
            if (choix != null) choix.onReceiveValue(null);
            choix = reponse;
            Intent i = new Intent(Intent.ACTION_GET_CONTENT);
            i.addCategory(Intent.CATEGORY_OPENABLE);
            i.setType("image/*");
            try {
                startActivityForResult(Intent.createChooser(i, null), PHOTO);
            } catch (ActivityNotFoundException e) {
                choix = null;
                return false;
            }
            return true;
        }
    }

    @Override
    protected void onActivityResult(int demande, int resultat, Intent data) {
        if (demande != PHOTO || choix == null) return;
        choix.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(resultat, data));
        choix = null;
    }

    /** Serves the files of the app, and opens every other link in the phone's browser. */
    public class Pages extends WebViewClient {
        /**
         * Android 8 and later. Without this the whole app closes when the phone is short of memory.
         * The list is already saved: the page is simply made again, at once or when the app is shown.
         */
        public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail pourquoi) {
            if (pourquoi.didCrash() && ++chutes > 2) return false;
            if (view == web) {
                enlever();
                if (visible) page(null);
            }
            return true;
        }

        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            Uri u = request.getUrl();
            if (!u.toString().startsWith(SITE)) return vide();
            String f = u.getPath() == null ? "" : u.getPath().substring(1);
            String type = f.endsWith(".html") ? "text/html" : f.endsWith(".woff2") ? "font/woff2" : f.endsWith(".webp") ? "image/webp" : "application/octet-stream";
            try {
                return new WebResourceResponse(type, f.endsWith(".html") ? "utf-8" : null, getAssets().open(f));
            } catch (IOException e) {
                return vide();
            }
        }

        private WebResourceResponse vide() {
            WebResourceResponse r = new WebResourceResponse("text/plain", "utf-8", new ByteArrayInputStream(new byte[0]));
            r.setStatusCodeAndReasonPhrase(404, "Not Found");
            return r;
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, String url) {
            if (url.startsWith(SITE)) return false;
            if (url.startsWith("https://") || url.startsWith("http://")) {
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
                } catch (ActivityNotFoundException e) {
                    // no browser on this phone: stay on the page
                }
            }
            return true;
        }
    }

    /** What the page may ask the phone to do: copy a text, or send it with WhatsApp or another app. */
    public class Telephone {
        @JavascriptInterface
        public void copier(final String texte) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    ((ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("Moteur rideau", texte));
                }
            });
        }

        @JavascriptInterface
        public void envoyer(final String texte) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    Intent i = new Intent(Intent.ACTION_SEND);
                    i.setType("text/plain");
                    i.putExtra(Intent.EXTRA_TEXT, texte);
                    startActivity(Intent.createChooser(i, null));
                }
            });
        }
    }
}
