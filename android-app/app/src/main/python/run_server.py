import threading
import web_app
threading.Thread(target=lambda: web_app.app.run(host="127.0.0.1", port=5000, threaded=True), daemon=True).start()
