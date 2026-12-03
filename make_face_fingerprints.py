import os, sqlite3, pickle, face_recognition
db = sqlite3.connect('fingerprint.db')
db.execute('CREATE TABLE IF NOT EXISTS face_fingerprints (name TEXT, face_encoding BLOB, image_path TEXT)')
db.execute('DELETE FROM face_fingerprints')
count = 0
for f in sorted(os.listdir('static/photos')):
    if f.lower().endswith('.jpg'):
        path = f'static/photos/{f}'
        img = face_recognition.load_image_file(path)
        encs = face_recognition.face_encodings(img)
        if encs:
            db.execute('INSERT INTO face_fingerprints VALUES (?,?,?)', (f.replace('.jpg',''), pickle.dumps(encs[0]), path))
            count += 1
            print(f"{f} -> بصمة وجه ✅")
db.commit()
print(f"تم تحويل {count} بصمة وجه ✅")
