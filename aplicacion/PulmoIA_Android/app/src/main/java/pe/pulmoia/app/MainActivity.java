package pe.pulmoia.app;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.*;
import android.widget.FrameLayout;
import android.widget.Toast;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.ByteArrayOutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.HashMap;
import java.util.Map;
import java.util.Arrays;

public class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private static final String HOME = "https://" + HOST + "/assets/index.html";
    private static final int MIC = 100, PICK = 101;
    private WebView web;
    private final java.util.concurrent.ExecutorService audioExecutor = java.util.concurrent.Executors.newSingleThreadExecutor();
    private final java.util.concurrent.atomic.AtomicBoolean audioBusy = new java.util.concurrent.atomic.AtomicBoolean(false);

    public final class AudioBridge {
        @JavascriptInterface public void evaluar(String base64, int requestId, String clinica) {
            if (base64 == null || base64.length() > 16000000 || clinica == null || clinica.length() > 128 || !clinica.matches("[0-9,\\[\\]nul ]+") || !audioBusy.compareAndSet(false,true)) {
                audioResult(requestId, "{\"error\":\"Audio demasiado grande o prueba en curso.\"}"); return;
            }
            try { audioExecutor.execute(() -> {
                HttpURLConnection c = null;
                String result;
                try {
                    byte[] wav = android.util.Base64.decode(base64, android.util.Base64.DEFAULT);
                    if (wav.length > 12000000) throw new IOException("Audio demasiado grande");
                    c = (HttpURLConnection) new URL("http://127.0.0.1:8000/evaluacion-experimental").openConnection(java.net.Proxy.NO_PROXY);
                    c.setInstanceFollowRedirects(false); c.setConnectTimeout(5000); c.setReadTimeout(600000);
                    c.setRequestMethod("POST"); c.setRequestProperty("Content-Type","audio/wav");
                    c.setRequestProperty("X-PulmoIA-Clinica",clinica);
                    c.setRequestProperty("X-PulmoIA-Consentimiento","investigacion-v1");
                    c.setDoOutput(true);
                    c.setFixedLengthStreamingMode(wav.length);
                    try (java.io.OutputStream out = c.getOutputStream()) { out.write(wav); }
                    int status = c.getResponseCode();
                    try (InputStream in = status==200 ? c.getInputStream() : c.getErrorStream(); ByteArrayOutputStream out = new ByteArrayOutputStream()) {
                        if (in == null) throw new IOException("HTTP " + status);
                        byte[] buf = new byte[4096]; int n;
                        while ((n=in.read(buf))!=-1) { if(out.size()+n>65536) throw new IOException("Respuesta demasiado grande"); out.write(buf,0,n); }
                        result = out.toString("UTF-8");
                    }
                } catch (Exception e) { result = "{\"error\":\"No se pudo completar la prueba. Comprueba ADB y el servidor.\"}"; }
                finally { if(c!=null)c.disconnect(); audioBusy.set(false); }
                audioResult(requestId,result);
            }); } catch (Exception ex) { audioBusy.set(false); audioResult(requestId,"{\"error\":\"No se pudo iniciar la prueba.\"}"); }
        }
    }
    private void audioResult(int requestId,String json) {
        runOnUiThread(() -> { if(web!=null && HOME.equals(web.getUrl()))
            web.evaluateJavascript("window.recibirAnalisis("+requestId+","+org.json.JSONObject.quote(json)+")",null); });
    }

    private PermissionRequest pendingMic;
    private ValueCallback<Uri[]> pendingFile;

    private boolean localOrigin(Uri uri) {
        return uri != null && "https".equals(uri.getScheme()) && HOST.equals(uri.getHost()) && (uri.getPort() == -1 || uri.getPort() == 443);
    }
    // Fixed loopback API; WAV is sent only after explicit consent.
    private WebResourceResponse jsonResponse(int status, String reason, byte[] bytes) {
        Map<String,String> headers = new HashMap<>();
        headers.put("Cache-Control", "no-store");
        return new WebResourceResponse("application/json", "UTF-8", status, reason,
            headers, new ByteArrayInputStream(bytes));
    }
    private WebResourceResponse localApi(String path) {
        HttpURLConnection connection = null;
        try {
            String endpoint;
            String method = "GET";
            switch (path) {
                case "/api/estado": endpoint = "/estado"; break;
                case "/api/prueba-clasificador": endpoint = "/prueba-clasificador"; break;
                case "/api/prueba-hear": endpoint = "/prueba-hear"; method = "POST"; break;
                case "/api/demo": endpoint = "/demo"; break;
                default: return jsonResponse(404,"Not Found", "{}".getBytes(StandardCharsets.UTF_8));
            }
            connection = (HttpURLConnection) new URL("http://127.0.0.1:8000" + endpoint).openConnection(java.net.Proxy.NO_PROXY);
            connection.setInstanceFollowRedirects(false);
            connection.setConnectTimeout(5000);
            connection.setReadTimeout(600000);
            connection.setRequestMethod(method);
            connection.setRequestProperty("Accept", "application/json");
            if ("POST".equals(method)) {
                connection.setDoOutput(true);
                connection.setFixedLengthStreamingMode(0);
                connection.getOutputStream().close();
            }
            int status = connection.getResponseCode();
            if (status != 200) throw new IOException("HTTP " + status);
            try (InputStream in = connection.getInputStream(); ByteArrayOutputStream out = new ByteArrayOutputStream()) {
                byte[] buf = new byte[4096]; int n;
                while ((n = in.read(buf)) != -1) {
                    if (out.size() + n > 65536) throw new IOException("Respuesta demasiado grande");
                    out.write(buf,0,n);
                }
                return jsonResponse(200,"OK",out.toByteArray());
            }
        } catch (Exception ex) {
            return jsonResponse(503,"Unavailable", "{\"error\":\"Backend no disponible o prueba fallida. Revisa la terminal del PC y la conexion ADB.\"}".getBytes(StandardCharsets.UTF_8));
        } finally { if (connection != null) connection.disconnect(); }
    }
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.rgb(245,248,246));
        web = new WebView(this);
        root.addView(web, new FrameLayout.LayoutParams(-1,-1));
        setContentView(root);
        if (Build.VERSION.SDK_INT >= 35) {
            root.setOnApplyWindowInsetsListener((v,insets) -> {
                android.graphics.Insets i = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                v.setPadding(i.left,i.top,i.right,i.bottom);
                return WindowInsets.CONSUMED;
            });
            root.requestApplyInsets();
        }
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(false);
        settings.setAllowFileAccess(false);
        // Content URI access is required for audio selected by the user.
        settings.setAllowContentAccess(true);
        settings.setAllowFileAccessFromFileURLs(false);
        settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        settings.setSupportMultipleWindows(false);
        settings.setMediaPlaybackRequiresUserGesture(true);
        WebView.setWebContentsDebuggingEnabled(false);
        web.setWebViewClient(new WebViewClient() {
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest req) {
                if (localOrigin(req.getUrl()) && "GET".equals(req.getMethod())
                        && req.getUrl().getQuery() == null && req.getUrl().getPath() != null
                        && req.getUrl().getPath().startsWith("/api/")) {
                    return localApi(req.getUrl().getPath());
                }
                if (HOME.equals(req.getUrl().toString())) {
                    try { return new WebResourceResponse("text/html", "UTF-8", getAssets().open("index.html")); }
                    catch (IOException ignored) { }
                }
                if ("https".equals(req.getUrl().getScheme()) || "http".equals(req.getUrl().getScheme())) {
                    return new WebResourceResponse("text/plain", "UTF-8", 403, "Forbidden", java.util.Collections.emptyMap(), new ByteArrayInputStream(new byte[0]));
                }
                return null;
            }
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest req) {
                Uri uri = req.getUrl();
                if (HOME.equals(uri.toString())) return false;
                if (!req.isForMainFrame()) return true;
                try {
                    if ("tel:113".equals(uri.toString()) || "tel:106".equals(uri.toString())) startActivity(new Intent(Intent.ACTION_DIAL,uri));
                    else if ("https".equals(uri.getScheme()) && "www.gob.pe".equals(uri.getHost())) startActivity(new Intent(Intent.ACTION_VIEW, uri));
                } catch (Exception ex) { Toast.makeText(MainActivity.this,"No hay una aplicación disponible para abrir el enlace.",Toast.LENGTH_SHORT).show(); }
                return true;
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public void onPermissionRequest(PermissionRequest request) {
                runOnUiThread(() -> {
                    if (!localOrigin(request.getOrigin()) || !Arrays.equals(request.getResources(),new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE}) || pendingMic != null) { request.deny(); return; }
                    if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) request.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
                    else { pendingMic=request; requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO},MIC); }
                });
            }
            @Override public void onPermissionRequestCanceled(PermissionRequest request) { if (pendingMic == request) pendingMic=null; }
            @Override public boolean onShowFileChooser(WebView v,ValueCallback<Uri[]> callback,FileChooserParams params) {
                if (!HOME.equals(v.getUrl())) { callback.onReceiveValue(null); return true; }
                if (pendingFile != null) pendingFile.onReceiveValue(null);
                pendingFile = callback;
                Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("audio/*").addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                try { startActivityForResult(i,PICK); }
                catch (Exception ex) { pendingFile.onReceiveValue(null); pendingFile=null; }
                return true;
            }
        });
        web.addJavascriptInterface(new AudioBridge(), "PulmoIAAudio");
        web.loadUrl(HOME);
    }
    @Override public void onRequestPermissionsResult(int code,String[] permissions,int[] results) {
        super.onRequestPermissionsResult(code,permissions,results);
        if (code == MIC && pendingMic != null) {
            PermissionRequest request=pendingMic; pendingMic=null;
            if (results.length>0 && results[0]==PackageManager.PERMISSION_GRANTED && web!=null && HOME.equals(web.getUrl())) request.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE}); else request.deny();
        }
    }
    @Override protected void onActivityResult(int code,int result,Intent data) {
        super.onActivityResult(code,result,data);
        if(code==PICK && pendingFile!=null) {
            Uri u = result==RESULT_OK && data!=null ? data.getData():null;
            String mime = null;
            if(u!=null && "content".equals(u.getScheme())) {
                try { mime=getContentResolver().getType(u); } catch(Exception ignored) { }
            }
            pendingFile.onReceiveValue(mime!=null && mime.startsWith("audio/") ? new Uri[]{u}:null);
            pendingFile=null;
        }
    }
    @Override protected void onPause() {
        if(web!=null) web.evaluateJavascript("if(recorder?.state==='recording') recorder.stop();",null);
        super.onPause();
    }
    @Override public void onBackPressed() {
        web.evaluateJavascript("view==='home' ? 'home' : (go('home'), 'changed')", value -> { if("\"home\"".equals(value)) finish(); });
    }
    @Override protected void onDestroy() {
        if(pendingMic!=null) { pendingMic.deny(); pendingMic=null; }
        if(pendingFile!=null) { pendingFile.onReceiveValue(null); pendingFile=null; }
        audioExecutor.shutdownNow();
        if(web!=null) { web.removeJavascriptInterface("PulmoIAAudio"); web.stopLoading(); web.destroy(); web=null; }
        super.onDestroy();
    }
}
