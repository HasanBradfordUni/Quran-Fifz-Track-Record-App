# Quran Hifz Track Record App Notes

You’re building something really meaningful here—let’s turn it into a concrete, shippable plan.

\---

## 1\. High‑level architecture ✅

**Stack:**

* **Backend:** Flask + SQLAlchemy (or Flask‑SQLAlchemy)
* **DB:** PostgreSQL or SQLite (for local dev)
* **Frontend:** Jinja templates first; you can later swap to React if you want
* **Auth:** Flask‑Login (so each user has their own Hifz data)
* **Exports:** `pandas` for CSV, `WeasyPrint` or `ReportLab` for PDF

**Qur’an data \& audio options:**

* **Self‑hosted data:** Use a curated dataset like Quranic Universal Library (QUL) for ayah/surah/juz/ruku metadata.   [qul.tarteel.ai](https://qul.tarteel.ai/)
* **API‑based:** Use a Quran API (e.g. AlQuran.cloud, UmmahAPI, GlobalQuran) for text + audio URLs.   [ummahapi.com](https://www.ummahapi.com/blog/free-quran-api-guide)  [alquran.cloud](https://alquran.cloud/api?authuser=0)  [api.globalquran.com](https://api.globalquran.com/)

For a Hifz tracker, I’d **store core metadata locally** (surah, ayah, juz, ruku, manzil) and **store only audio URLs**, not files.

\---

### ...

\---

## 4\. Implementing the features

### 4.1 Recording daily Hifz sessions ✅

**Form fields:**

* **Date**
* **Label** (select: manzil/sabaq/sabqee/revision/test prep)
* **Start:** para + ruku + surah + ayah
* **End:** para + ruku + surah + ayah
* **Notes**

Backend flow:

1. User selects **all**:

   * Para (juz) + Ruku
   * Surah + ayah range.
2. Convert to `(start\\\\\\\_surah\\\\\\\_id, start\\\\\\\_ayah\\\\\\\_number)` and `(end\\\\\\\_surah\\\\\\\_id, end\\\\\\\_ayah\\\\\\\_number)` using the Ayah table.
3. Save a `HifzSession` row.

You can also compute and store **total ayahs in that session** for stats.

### 4.2 Export between date ranges (CSV/PDF) ✅

Route example:

* `GET /export?from=YYYY-MM-DD\\\\\\\&to=YYYY-MM-DD\\\\\\\&format=csv|pdf`

Steps:

1. Query `HifzSession` for the user in that date range.
2. Join with Surah/Ayah to get human‑readable labels (e.g. “Al‑Baqarah 2:25–2:37”).
3. **CSV:**

   * Use `pandas.DataFrame` → `to\\\\\\\_csv()` and return as `text/csv` with `Content-Disposition: attachment`.
4. **PDF:**

   * Render a Jinja template to HTML.
   * Use `WeasyPrint` (or `ReportLab`) to convert HTML → PDF bytes and return as `application/pdf`.

\---

## 5\. Test system with random ayah (start of ruku only) ✅

### 5.1 Ruku‑aware metadata ✅

You need `ruku` info per ayah (many datasets include this; QUL/other metadata sources usually have ruku/juz/page).   [qul.tarteel.ai](https://qul.tarteel.ai/)

Add to `Ayah`:

* `ruku` (integer)
* `is\\\\\\\_ruku\\\\\\\_start` (boolean)

### 5.2 Random ayah selection logic ✅

User specifies a range:

* Option A: **By para (juz)**: from para X to para Y
* Option B: **By surah/ayah**: from (surah A, ayah a) to (surah B, ayah b)

Algorithm:

1. Convert the range to a set of **ruku starts**:

   * Query `Ayah` where `is\\\\\\\_ruku\\\\\\\_start = True` and ayah lies within the specified range.
2. Pick one at random:

```python
import random

def random\\\\\\\_ruku\\\\\\\_start(session, start\\\\\\\_filter, end\\\\\\\_filter):
    q = session.query(Ayah).filter(
        Ayah.is\\\\\\\_ruku\\\\\\\_start == True,
        # plus range filters on juz or (surah, ayah)
    )
    candidates = q.all()
    return random.choice(candidates) if candidates else None
```

3. For the test, you can:

   * Show the ayah and ask user to **continue reciting**.
   * Or show only surah/ayah reference and hide text.

You can also store **TestAttempt**:

* `user\\\\\\\_id`, `date`, `ayah\\\\\\\_id`, `result` (pass/fail), `notes`.

\---

## 6\. Extra tools to help memorisation/revision

Some ideas that fit nicely into your schema:

* **Progress dashboard ✅**

  * **Stats:** total ayahs memorised, per‑juz coverage, streaks (days with any HifzSession). ✅
  * Graphs: ayahs per day/week (simple chart.js on top of an API endpoint).
* **Practice mode ✅**

  * Can choose a para and ruku range via submit form, displays ayat from the first ruku in the range.
  * Navigate to the next and previous rukus using navigation buttons.
* **Manzil / Sabaq / Sabqee planner ⁉️**

  * Pre‑define **manzil sets** (e.g. 7‑day manzil schedule).
  * Suggest daily revision based on what’s been memorised longest ago (spaced repetition style).
* **Auto‑generated revision lists ❌**

  * For each day, suggest:

    * **Sabaq:** today’s new portion.
    * **Sabqee:** yesterday’s new portion.
    * **Manzil:** random from older memorised sections.
* **Audio integration ✅⁉️**

  * On ayah/surah pages, embed audio player using `audio\\\\\\\_url` from your dataset/API.
  * Optionally, add **play ruku** or **play range** buttons.
* **Mutashabihat helper (advanced) ❓**

  * Later, you could integrate “similar ayahs” data to highlight confusingly similar verses for focused revision.   [qul.tarteel.ai](https://qul.tarteel.ai/)

\---

## 7\. Concrete step‑by‑step plan

1. **Bootstrap project ✅**

   * Create Flask app, config, DB connection, basic auth.
2. **Ingest Qur’an data ✅**

   * Choose dataset/API.
   * Write `load\\\\\\\_data.py` to populate Surah + Ayah (with juz, ruku, manzil, audio\_url).
3. **Implement models ❌**

   * Surah, Ayah, User, HifzSession (and TestAttempt if you want).
4. **Build Hifz session UI ✅**

   * Form to log a session.
   * List view + filters by date/label.
5. **Implement export ✅**

   * CSV + PDF endpoints with date range filters.
6. **Build test module ✅**

   * Ruku‑start random selection.
   * Simple UI to generate and record test attempts.
7. **Add memorisation tools ⁉️**

   * Dashboard✅, stats✅, simple planner⁉️.
8. **Refine UX**

   * Better forms (autocomplete surah, ayah pickers).
   * Mobile‑friendly layout.



#### *Table definitions:*

CREATE TABLE IF NOT EXISTS surah (

&#x20;           id INTEGER PRIMARY KEY,

&#x20;           name TEXT NOT NULL UNIQUE,

&#x20;           alternate\_name TEXT,

&#x20;           revelation\_place TEXT NOT NULL DEFAULT 'Makkah',

&#x20;           ayah\_count INTEGER NOT NULL,

&#x20;           ruku\_count INTEGER NOT NULL,

&#x20;           manzil INTEGER NOT NULL

&#x20;       );

&#x20;       CREATE TABLE IF NOT EXISTS ayah (

&#x20;           id INTEGER PRIMARY KEY AUTOINCREMENT,

&#x20;           surah\_id INTEGER NOT NULL,

&#x20;           ayah\_number INTEGER NOT NULL,

&#x20;           ruku\_number INTEGER NOT NULL,

&#x20;           para INTEGER NOT NULL,

&#x20;           verse TEXT NOT NULL,

&#x20;           audio\_url TEXT NOT NULL,

&#x20;           FOREIGN KEY (surah\_id) REFERENCES surah (id)

&#x20;       );

&#x20;       CREATE TABLE IF NOT EXISTS ruku (

&#x20;           id INTEGER PRIMARY KEY AUTOINCREMENT,

&#x20;           surah\_id INTEGER NOT NULL,

&#x20;           para INTEGER NOT NULL,

&#x20;           start\_ayah INTEGER NOT NULL,

&#x20;           ayah\_count INTEGER NOT NULL,

&#x20;           end\_ayah INTEGER NOT NULL,

&#x20;           para\_ruku INTEGER NOT NULL,

&#x20;           surah\_ruku INTEGER NOT NULL,

&#x20;           FOREIGN KEY (surah\_id) REFERENCES surah (id)

&#x20;       );

&#x20;       CREATE TABLE IF NOT EXISTS users (

&#x20;           user\_id INTEGER PRIMARY KEY AUTOINCREMENT,

&#x20;           email TEXT NOT NULL,

&#x20;           name TEXT NOT NULL,

&#x20;           password TEXT NOT NULL,

&#x20;           username TEXT

&#x20;       );

&#x20;       CREATE TABLE IF NOT EXISTS hifz\_session (

&#x20;           session\_id INTEGER PRIMARY KEY AUTOINCREMENT,

&#x20;           user\_id INTEGER NOT NULL,

&#x20;           date DATE NOT NULL,

&#x20;           label TEXT NOT NULL DEFAULT 'Sabaq',

&#x20;           start\_ruku\_id INTEGER NOT NULL,

&#x20;           start\_surah\_id INTEGER NOT NULL,

&#x20;           start\_ayah\_number INTEGER NOT NULL,

&#x20;           end\_ruku\_id INTEGER NOT NULL,

&#x20;           end\_surah\_id INTEGER NOT NULL,

&#x20;           end\_ayah\_number INTEGER NOT NULL,

&#x20;           FOREIGN KEY (start\_ruku\_id) REFERENCES ruku (id),

&#x20;           FOREIGN KEY (start\_surah\_id) REFERENCES surah (id),

&#x20;           FOREIGN KEY (end\_ruku\_id) REFERENCES ruku (id),

&#x20;           FOREIGN KEY (end\_surah\_id) REFERENCES surah (id)

&#x20;       );

Recently removed:

