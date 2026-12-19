import requests
import sqlite3

DB = "quran.db"

def db():
    return sqlite3.connect(DB)

API = "https://api.alquran.cloud/v1/ayah/{}"
AUDIO_EDITION = "ar.alafasy"  # can be changed to any audio edition

def fetch_ayah(global_number):
    url = f"{API.format(global_number)}/{AUDIO_EDITION}"
    r = requests.get(url).json()
    return r["data"]

def populate_ayah_table():
    conn = db()
    cur = conn.cursor()

    for i in range(1, 6237):  # 6236 ayahs
        data = fetch_ayah(i)

        cur.execute("""
            INSERT INTO ayah (surah_id, ayah_number, ruku_number, para, verse, audio_url)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            data["surah"]["number"],
            data["numberInSurah"],
            data["ruku"],
            data["juz"],
            data["text"],
            data["audio"]
        ))

        print(f"Inserted ayah {i}")

    conn.commit()
    conn.close()

def populate_ruku_table():
    conn = db()
    cur = conn.cursor()

    # Fetch all ayahs
    cur.execute("SELECT surah_id, ayah_number, ruku_number, para FROM ayah ORDER BY surah_id, ayah_number")
    rows = cur.fetchall()

    rukus = {}  # (surah_id, ruku_number) → list of ayahs

    for surah_id, ayah_number, ruku_number, para in rows:
        key = (surah_id, ruku_number, para)
        rukus.setdefault(key, []).append(ayah_number)

    for (surah_id, ruku_number, para), ayahs in rukus.items():
        start_ayah = ayahs[0]
        end_ayah = ayahs[-1]
        ayah_count = len(ayahs)

        # para_ruku = ruku numbering inside para
        cur.execute("""
            SELECT COUNT(*) FROM ruku WHERE para = ?
        """, (para,))
        para_ruku = cur.fetchone()[0] + 1

        # surah_ruku = ruku numbering inside surah
        cur.execute("""
            SELECT COUNT(*) FROM ruku WHERE surah_id = ?
        """, (surah_id,))
        surah_ruku = cur.fetchone()[0] + 1

        cur.execute("""
            INSERT INTO ruku (surah_id, para, start_ayah, ayah_count, end_ayah, para_ruku, surah_ruku)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            surah_id, para, start_ayah, ayah_count, end_ayah, para_ruku, surah_ruku
        ))

        print(f"Inserted ruku {ruku_number} for surah {surah_id}")

    conn.commit()
    conn.close()

if __name__ == "__main__":
    populate_ayah_table()
    populate_ruku_table()
