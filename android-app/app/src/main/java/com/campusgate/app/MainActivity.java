package com.campusgate.app;
import android.os.Bundle; import android.webkit.*; import androidx.appcompat.app.AppCompatActivity;
import com.chaquo.python.Python; import com.chaquo.python.android.AndroidPlatform;
public class MainActivity extends AppCompatActivity {
  @Override protected void onCreate(Bundle s){
    super.onCreate(s);
    if(!Python.isStarted()) Python.start(new AndroidPlatform(this));
    // شغل نفس web_app.py كما هو في خيط منفصل
    new Thread(() -> { try { Python.getInstance().getModule("web_app"); } catch(Exception e){ e.printStackTrace(); } }).start();
    WebView w = new WebView(this); setContentView(w);
    w.getSettings().setJavaScriptEnabled(true); w.getSettings().setDomStorageEnabled(true);
    w.setWebViewClient(new WebViewClient());
    // انتظر السيرفر يشتغل ثم افتحه
    w.postDelayed(() -> w.loadUrl("http://127.0.0.1:5000"), 4000);
  }
}
