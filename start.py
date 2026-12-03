import subprocess, sys
print("🚀 CampusGate...")
print("🩺 Doctor V1 فحص عام...")
subprocess.run([sys.executable, "doctor.py"])
print("🩺 Doctor V3 حارس الصفحات...")
subprocess.run([sys.executable, "doctor_v3.py"])
print("✅ كل الفحوصات سليمة، تشغيل السيرفر...")
subprocess.run([sys.executable, "web_app.py"])
