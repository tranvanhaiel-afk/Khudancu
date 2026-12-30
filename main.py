
import threading, time
from server import run_server
threading.Thread(target=run_server, daemon=True).start()
time.sleep(1)

from kivy.app import App
from kivy.uix.label import Label
from kivy.clock import Clock

class KhuDanCuApp(App):
    def build(self):
        self.title="Quan ly khu dan cu"
        Clock.schedule_once(self.open_webview, 0.5)
        return Label(text="Dang khoi dong phan mem...")
    def open_webview(self, dt):
        try:
            from jnius import autoclass
            from android.runnable import run_on_ui_thread
            WebView=autoclass('android.webkit.WebView')
            WebViewClient=autoclass('android.webkit.WebViewClient')
            activity=autoclass('org.kivy.android.PythonActivity').mActivity
            @run_on_ui_thread
            def create():
                wv=WebView(activity)
                wv.getSettings().setJavaScriptEnabled(True)
                wv.getSettings().setDomStorageEnabled(True)
                wv.setWebViewClient(WebViewClient())
                activity.setContentView(wv)
                wv.loadUrl('http://127.0.0.1:5000/')
            create()
        except Exception as e:
            print('WebView error', e)
if __name__=='__main__':
    KhuDanCuApp().run()
