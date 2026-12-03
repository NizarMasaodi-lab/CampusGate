import PyInstaller.__main__
import os

PyInstaller.__main__.run([
    'web_app.py',
    '--name=CampusGate',
    '--onefile',
    '--windowed',
    '--add-data=static:static',
    '--add-data=templates:templates',
    '--hidden-import=insightface',
    '--hidden-import=cv2',
    '--collect-all=insightface',
    '--collect-all=onnxruntime',
])
