import sqlite3
from sqlite3 import Error
from datetime import datetime

class databaseManager:
    def __init__(self):
        self.connection = None

    def create_connection(self, path):
        try:
            connection = sqlite3.connect(path, check_same_thread=False)
            self.connection = connection
            #print(self.connection)
            return "connection to SQLite DB successful"
        except Error as e:
            #print(self.connection)
            return f"The error '{e}' occurred"
    
    def get_last_row_id(self, table_name):
        cursor = self.connection.cursor()
        id_type = f"{table_name[:-1]}_id"
        select_statement = f"""
    SELECT {id_type} FROM {table_name}
    ORDER BY {id_type} DESC
    LIMIT 1;
    """
        cursor = self.connection.cursor()
        result = None
        try:
            cursor.execute(select_statement)
            result = cursor.fetchone()
            return result
        except Error as e:
            print(f"The error '{e}' occurred")

    def create_tables(self):
        query = """
        CREATE TABLE IF NOT EXISTS surah (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            alternate_name TEXT,
            revelation_place TEXT NOT NULL DEFAULT 'Makkah',
            ayah_count INTEGER NOT NULL,
            ruku_count INTEGER NOT NULL,
            manzil INTEGER NOT NULL
        );
        """

        self.execute_query(query)

        #ruku_number below is same as ruku id
        query = """
        CREATE TABLE IF NOT EXISTS ayah (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            surah_id INTEGER NOT NULL,
            ayah_number INTEGER NOT NULL,
            ruku_number INTEGER NOT NULL, 
            para INTEGER NOT NULL,
            verse TEXT NOT NULL,
            audio_url TEXT NOT NULL,
            FOREIGN KEY (surah_id) REFERENCES surah (id)
        );
        """

        self.execute_query(query)

        query = """
        CREATE TABLE IF NOT EXISTS ruku (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            surah_id INTEGER NOT NULL,
            para INTEGER NOT NULL,
            start_ayah INTEGER NOT NULL,
            ayah_count INTEGER NOT NULL,
            end_ayah INTEGER NOT NULL,
            para_ruku INTEGER NOT NULL,
            surah_ruku INTEGER NOT NULL,
            FOREIGN KEY (surah_id) REFERENCES surah (id)
        );
        """

        self.execute_query(query)

        query = """
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            name TEXT NOT NULL,
            password TEXT NOT NULL,
            username TEXT
        );
        """

        self.execute_query(query)

        query = """
        CREATE TABLE IF NOT EXISTS hifz_session (
            session_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            date DATE NOT NULL,
            label TEXT NOT NULL DEFAULT 'Sabaq',
            start_ruku_id INTEGER NOT NULL,
            start_surah_id INTEGER NOT NULL,
            start_ayah_number INTEGER NOT NULL,
            end_ruku_id INTEGER NOT NULL,
            end_surah_id INTEGER NOT NULL,
            end_ayah_number INTEGER NOT NULL,
            FOREIGN KEY (start_ruku_id) REFERENCES ruku (id),
            FOREIGN KEY (start_surah_id) REFERENCES surah (id),
            FOREIGN KEY (end_ruku_id) REFERENCES ruku (id),
            FOREIGN KEY (end_surah_id) REFERENCES surah (id)
        );
        """

        self.execute_query(query)

    def execute_query(self, query):
        cursor = self.connection.cursor()
        try:
            cursor.execute(query)
            self.connection.commit()
            return "Query executed successfully"
        except Error as e:
            return f"The error '{e}' occurred"
        
    def add_user(self, email, name, password, username=""):
        cursor = self.connection.cursor()
        if username != "":
            cursor.execute(f"""
            INSERT INTO users (email, name, password, username)
            VALUES ('{email}', '{name}', '{password}', '{username}')
            """)
        else:
            cursor.execute(f"""
            INSERT INTO users (email, name, password)
            VALUES ('{email}', '{name}', '{password}')
            """)
        self.connection.commit()
        return cursor.lastrowid

    def add_surah(self, surah_number, name, revelation_place, ayah_count, ruku_count, manzil, alt_name=""):
        cursor = self.connection.cursor()
        if alt_name != "":
            cursor.execute(f"""
            INSERT INTO surah (id, name, alternate_name, revelation_place, ayah_count, ruku_count, manzil)
            VALUES ('{surah_number}', '{name}', '{alt_name}', '{revelation_place}', '{ayah_count}', '{ruku_count}', '{manzil}')
            """)
        else:
            cursor.execute(f"""
            INSERT INTO surah (id, name, revelation_place, ayah_count, ruku_count, manzil)
            VALUES ('{surah_number}', '{name}', '{revelation_place}', '{ayah_count}', '{ruku_count}', '{manzil}')
            """)
        self.connection.commit()
        return cursor.lastrowid

    def add_ayah(self, surah_number, ayah_number, ruku_number, para, verse, audio_url):
        cursor = self.connection.cursor()
        cursor.execute(f"""
        INSERT INTO ayah (surah_id, ayah_number, ruku_number, para, verse, audio_url)
        VALUES ('{surah_number}', '{ayah_number}', '{ruku_number}', '{para}', '{verse}', '{audio_url}')
        """)
        self.connection.commit()
        return cursor.lastrowid

    def add_ruku(self, surah_number, para, start_ayah, ayah_count, end_ayah, para_ruku, surah_ruku):
        cursor = self.connection.cursor()
        cursor.execute(f"""
        INSERT INTO ruku (surah_id, para, start_ayah, ayah_count, end_ayah, para_ruku, surah_ruku)
        VALUES ('{surah_number}', '{para}', '{start_ayah}', '{ayah_count}', '{end_ayah}', '{para_ruku}', '{surah_ruku}')
        """)
        self.connection.commit()
        return cursor.lastrowid

    def create_hifz_session(self, user_id, label, start_ruku, start_para, start_surah_id, start_ayah_number, end_ruku,
                            end_para, end_surah_id, end_ayah_number, session_date=datetime.now().strftime("%d-%m-%Y")):
        cursor = self.connection.cursor()
        this_ruku = self.find_ruku(para_number=start_para, para_ruku=start_ruku)
        start_ruku_id = this_ruku[0]
        if start_ayah_number == 0:
            start_ayah_number = this_ruku[3]
        end_ruku_id = self.find_ruku(para_number=end_para, para_ruku=end_ruku)[0]
        cursor.execute(f"""
        INSERT INTO hifz_session (user_id, date, label, start_ruku_id, start_surah_id, start_ayah_number, end_ruku_id, end_surah_id, end_ayah_number)
        VALUES ('{user_id}', '{session_date}', '{label}', '{start_ruku_id}', '{start_surah_id}', '{start_ayah_number}', '{end_ruku_id}', '{end_surah_id}', '{end_ayah_number}')
        """)
        self.connection.commit()
        return cursor.lastrowid

    def find_user(self, user_id=0, email="", name="", username=""):
        cursor = self.connection.cursor()
        if user_id != 0:
            cursor.execute(f"""
            SELECT * FROM users WHERE user_id = {user_id}
            """)
        elif name == "" or username == "":
            cursor.execute(f"""
            SELECT * FROM users WHERE email = '{email}'
            """)
        else:
            cursor.execute(f"""
            SELECT * FROM users WHERE name = '{name}' AND username = '{username}'
            """)
        return cursor.fetchone()
    
    def find_surah(self, surah_id=0, name="", alt_name="", ayah_count=0, ruku_count=0, manzil=0):
        cursor = self.connection.cursor()
        if surah_id != 0:
            cursor.execute(f"""
            SELECT * FROM surah WHERE id = {surah_id}
            """)
        elif manzil == "":
            cursor.execute(f"""
            SELECT * FROM surah WHERE name = '{name}'
            """)
        elif alt_name != "":
            cursor.execute(f"""
            SELECT * FROM surah WHERE alternate_name = '{alt_name}'
            """)
        else:
            cursor.execute(f"""
            SELECT * FROM surah WHERE manzil = {manzil} AND ayah_count = {ayah_count} AND ruku_count = {ruku_count}
            """)
        return cursor.fetchone()
    
    def find_ayah(self, ayah_id=0, ayah_number=0, surah_id=0):
        cursor = self.connection.cursor()
        if ayah_id != 0:
            cursor.execute(f"""
            SELECT * FROM ayah WHERE id = {ayah_id}
            """)
        else:
            cursor.execute(f"""
            SELECT * FROM ayah WHERE ayah_number = {ayah_number} AND surah_id = {surah_id}
            """)
        return cursor.fetchone()

    def find_all_ayat(self, ruku_number=0, para=0, surah_id=0):
        cursor = self.connection.cursor()
        if surah_id != 0:
            cursor.execute(f"""
            SELECT * FROM ayah WHERE surah_id = {surah_id}
            """)
        elif ruku_number != 0:
            cursor.execute(f"""
            SELECT * FROM ayah WHERE ruku_number = {ruku_number}
            """)
        else:
            cursor.execute(f"""
            SELECT * FROM ayah WHERE para = {para}
            """)
        return cursor.fetchall()

    def find_ruku(self, ruku_id=0, surah_id=0, surah_ruku=0, para_number=0, para_ruku=0):
        cursor = self.connection.cursor()
        if ruku_id != 0:
            cursor.execute(f"""
            SELECT * FROM ruku WHERE id = {ruku_id}
            """)
        elif surah_id != 0:
            cursor.execute(f"""
            SELECT * FROM ruku WHERE surah_id = {surah_id} AND surah_ruku = {surah_ruku}
            """)
        else:
            cursor.execute(f"""
            SELECT * FROM ruku WHERE para = {para_number} AND para_ruku = {para_ruku}
            """)
        return cursor.fetchone()

    def find_all_rukus(self, para=0, surah_id=0):
        cursor = self.connection.cursor()
        if surah_id != 0:
            cursor.execute(f"""
            SELECT * FROM ruku WHERE surah_id = {surah_id}
            """)
        else:
            cursor.execute(f"""
            SELECT * FROM ruku WHERE para = {para}
            """)
        return cursor.fetchall()

    def find_hifz_session(self, session_id=0, user_id=0, label=0, start_ruku_id=0, start_surah_id=0, end_ruku_id=0, end_surah_id=0, date=datetime.now().strftime("%d-%m-%Y")):
        cursor = self.connection.cursor()
        if project_user_id != 0:
            cursor.execute(f"""
            SELECT * FROM hifz_session WHERE session_id = {session_id}
            """)
        else:
            query = "SELECT * FROM hifz_session WHERE 1=1"
            filters = {
                "label": label,
                "user_id": user_id,
                "start_ruku_id": start_ruku_id,
                "start_surah_id": start_surah_id,
                "end_ruku_id": end_ruku_id,
                "end_surah_id": end_surah_id,
                "date": date
            }
            for key, value in filters.items():
                if value:
                    query += f" AND {key} = '{value}'"
            cursor.execute(query)
        return cursor.fetchone()

    def find_all_sessions(self, session_id=0, user_id=0):
        cursor = self.connection.cursor()
        if session_id != 0:
            cursor.execute(f"""
            SELECT * FROM hifz_session WHERE session_id = {session_id}
            """)
        else:
            cursor.execute(f"""
            SELECT * FROM hifz_session WHERE user_id = {user_id}
            """)
        return cursor.fetchall()

    def get_all_from_table(self, table_name):
        cursor = self.connection.cursor()
        cursor.execute(f"""
        SELECT * FROM {table_name}
        """)
        return cursor.fetchall()
        
    def update_user(self, user_id=0, email="", password="", name="", username=""):
        cursor = self.connection.cursor()
        updates = { "username": username, "password": password, "name": name, "email": email }
        query = "UPDATE users SET " + ", ".join([f"{key} = '{value}'" for key, value in updates.items() if value != ""])
        
        if user_id != 0:
            query += f" WHERE user_id = {user_id}"
        else:
            query += f" WHERE email = '{email}'"
        
        cursor.execute(query)
        self.connection.commit()
        return cursor.lastrowid

    def update_surah(self, surah_number=0, name="", alt_name="", revelation_place="", ayah_count=0, ruku_count=0, manzil=""):
        cursor = self.connection.cursor()
        updates = { "id": surah_number, "name": name, "alternate_name": alt_name, "revelation_place": revelation_place, "ayah_count": ayah_count, "ruku_count": ruku_count, "manzil": manzil }
        query = "UPDATE surah SET " + ", ".join([f"{key} = '{value}'" for key, value in updates.items() if value != ""])
        query += f" WHERE id = {surah_number}"
        cursor.execute(query)
        self.connection.commit()
        return cursor.lastrowid

    def update_ayah(self, ayah_id=0, surah_number=0, ayah_number=0, ruku_number=0, para=0, verse="", audio_url=""):
        cursor = self.connection.cursor()
        updates = { "surah_id": surah_number, "ayah_number": ayah_number, "ruku_number": ruku_number, "para": para, "verse": verse, "audio_url": audio_url }
        query = "UPDATE ayah SET " + ", ".join([f"{key} = {value}" if str(value).isdigit() and value != 0 else f"{key} = '{value}'" for key, value in updates.items() if value != ""])

        if user_id != 0:
            query += f" WHERE id = {ayah_id}"
        else:
            query += f" WHERE surah_id = {surah_number} AND ayah_number = {ayah_number}" 
            
        cursor.execute(query)
        self.connection.commit()
        return cursor.lastrowid

    def update_ruku(self, ruku_id=0, surah_id=0, surah_ruku=0, para=0, para_ruku=0, start_ayah=0, ayah_count=0, end_ayah=0):
        cursor = self.connection.cursor()
        updates = { "surah_id": surah_id, "surah_ruku": surah_ruku, "para": para, "para_ruku": para_ruku, "start_ayah": start_ayah, "ayah_count": ayah_count, "end_ayah": end_ayah }
        query = "UPDATE ruku SET " + ", ".join([f"{key} = {value}" if str(value).isdigit() and value != 0 else f"{key} = '{value}'" for key, value in updates.items() if value != ""])
        
        if ruku_id != 0:
            query += f" WHERE id = {ruku_id}"
        elif surah_id != 0:
            query += f" WHERE surah_id = {surah_id} AND surah_ruku = {surah_ruku}"
        else:
            query += f" WHERE para = {para} AND para_ruku = {para_ruku}"
        
        cursor.execute(query)
        self.connection.commit()
        return cursor.lastrowid

    def update_hifz_session(self, session_id=0, user_id=0, session_date=datetime.now().strftime("%d-%m-%Y"), label="", start_ruku_id=0,
                            start_surah_id=0, end_ruku_id=0, end_surah_id=0, start_ayah_number=0, end_ayah_number=0):
        cursor = self.connection.cursor()
        updates = { "user_id": user_id, "date": session_date, "label": label, "start_ruku_id": start_ruku_id, "start_surah_id": start_surah_id,
                    "end_ruku_id": end_ruku_id, "end_surah_id": end_surah_id, "start_ayah_number": start_ayah_number, "end_ayah_number": end_ayah_number }
        query = "UPDATE hifz_session SET " + ", ".join([f"{key} = {value}" if str(value).isdigit() and value != 0 else f"{key} = '{value}'" for key, value in updates.items() if value != ""])
        
        if assigned_task_id != 0:
            query += f" WHERE session_id = {session_id}"
        else:
            query += f" WHERE user_id = {user_id} AND date = {session_date}"

        cursor.execute(query)
        self.connection.commit()
        return cursor.lastrowid

    def delete_user(self, user_id=0, email=""):
        cursor = self.connection.cursor()
        cursor.execute(f"""
        DELETE FROM users
        WHERE email = '{email}' OR user_id = {user_id}
        """)
        self.connection.commit()
        return cursor.lastrowid

    def delete_surah(self, surah_id=0, name=""):
        cursor = self.connection.cursor()
        cursor.execute(f"""
        DELETE FROM surah 
        WHERE id = {surah_id} OR name = '{name}'
        """)
        self.connection.commit()
        return cursor.lastrowid

    def delete_ayah(self, ayah_id=0, ayah_number=0, surah_id=0):
        cursor = self.connection.cursor()
        cursor.execute(f"""
        DELETE FROM ayah 
        WHERE id = {ayah_id} OR (ayah_number = {ayah_number} AND surah_id = {surah_id})
        """)
        self.connection.commit()
        return cursor.lastrowid

    def delete_ruku(self, ruku_id=0, surah_id=0, surah_ruku=0, para=0, para_ruku=0):
        cursor = self.connection.cursor()
        cursor.execute(f"""
        DELETE FROM ruku 
        WHERE id = {ruku_id} OR (surah_id = {surah_id} AND surah_ruku = {surah_ruku}) OR (para = {para} AND para_ruku = {para_ruku}))
        """)
        self.connection.commit()
        return cursor.lastrowid

    def delete_session(self, session_id=0, user_id=0, session_date=datetime.now().strftime("%d-%m-%Y")):
        cursor = self.connection.cursor()
        cursor.execute(f"""
        DELETE FROM hifz_session
        WHERE session_id = {session_id} OR (user_id = {user_id} AND date = '{session_date}')
        """)
        self.connection.commit()
        return cursor.lastrowid

    def find_recent_sessions(self, user_id, limit=10):
        cursor = self.connection.cursor()
        cursor.execute(f"""
            SELECT * FROM hifz_session
            WHERE user_id = {user_id}
            AND label != 'TEST'
            ORDER BY date DESC
            LIMIT {limit}
        """)
        return cursor.fetchall()

    def find_recent_tests(self, user_id, limit=10):
        cursor = self.connection.cursor()
        cursor.execute(f"""
            SELECT * FROM hifz_session
            WHERE user_id = {user_id}
            AND label = 'TEST'
            ORDER BY date DESC
            LIMIT {limit}
        """)
        return cursor.fetchall()


if __name__ == "__main__":
    dbm = databaseManager()
    print(dbm.create_connection("quran.db"))
    dbm.create_tables()
    start_ruku_id = 487
    print(dbm.find_ruku(start_ruku_id))
    surah_not_tracked = {}
    for num in range (1,115):
        if dbm.find_surah(num) == None:
            surah_not_tracked[num] = True
        else:
            surah_not_tracked[num] = False
    for key, value in surah_not_tracked.items():
        if value:
            print(f"Surah {key} not yet tracked, please add it:")
            name = input("Enter Surah name: ")
            if name.lower() == "skip":
                print("You have chosen to skip this Surah, you can add it later!")
                continue
            if name.lower() == "skip all":
                print("You have chosen to skip all, you can add them later!")
                break
            revelation_place = input("Enter Revelation place (Makkah/Madinah): ")
            ayah_count = int(input("Enter ayah count of Surah: "))
            ruku_count = int(input("Enter ruku count of Surah: "))
            manzil = int(input("Enter manzil of Surah (1-7): "))
            alt_name = input("Enter Alternative Surah name (skip if not applicable): ")
            if alt_name == "":
                dbm.add_surah(key, name, revelation_place, ayah_count, ruku_count, manzil)
            else:
                dbm.add_surah(key, name, revelation_place, ayah_count, ruku_count, manzil, alt_name)
        

    
