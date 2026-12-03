# Bridge Moo -> SmartWatch - auto generated
import pickle, os, numpy as np
DB_PATH = os.path.join(os.path.dirname(__file__), "students_db.pkl")
_db = None
def load_moo_db():
    global _db
    if _db is None:
        with open(DB_PATH, "rb") as f:
            _db = pickle.load(f)
    return _db
def match_moo_embedding(emb_512):
    # emb_512 = normed_embedding من Buffalo (512)
    db = load_moo_db()
    sims = db["embeddings"] @ np.array(emb_512)
    idx = int(np.argmax(sims))
    score = float(sims[idx])
    if score > 0.45:
        return db["names"][idx], score
    return None, score
def match_smart_120(pts_120):
    # للتوافق مع SmartWatch القديم: قارن اول 120 نقطة
    db = load_moo_db()
    embs120 = db["embeddings"][:, :120]
    # distance مثل SmartWatch
    import math
    best=None; bestd=999
    for i, e in enumerate(embs120):
        d = math.sqrt(sum((x-y)**2 for x,y in zip(e, pts_120)))/120
        if d < bestd:
            bestd=d; best=i
    if bestd < 0.35:
        return db["names"][best], 1-bestd
    return None, bestd
