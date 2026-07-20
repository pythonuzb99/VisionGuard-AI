import sqlite3
import os
from datetime import datetime


class DatabaseManager:
    def barcha_hodisalarni_saralash(self):
        """Arxiv uchun barcha hodisalarni qaytaradi"""
        self.cursor.execute('''
                            SELECT h.id, h.vaqt, k.nomi, h.xavf_turi, h.rasm_manzili
                            FROM hodisalar h
                                     JOIN kameralar k ON h.kamera_id = k.id
                            ORDER BY h.vaqt DESC
                            ''')
        return self.cursor.fetchall()

    def __init__(self, db_name="surveillance_pro.db"):
        """Ma'lumotlar bazasiga ulanish va uni ishga tushirish"""
        self.db_name = db_name
        self.conn = sqlite3.connect(self.db_name, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.buxgalteriyani_yaratish()

    def buxgalteriyani_yaratish(self):
        """Barcha kerakli jadvallarni yaratish (Agar oldin yaratilmagan bo'lsa)"""

        # 1. KAMERALAR JADVALI
        self.cursor.execute('''
                            CREATE TABLE IF NOT EXISTS kameralar
                            (
                                id
                                INTEGER
                                PRIMARY
                                KEY
                                AUTOINCREMENT,
                                nomi
                                TEXT
                                NOT
                                NULL,
                                ip_manzil
                                TEXT
                                NOT
                                NULL,
                                holat
                                TEXT
                                DEFAULT
                                'faol'
                            )
                            ''')

        # 2. HODISALAR (QOIDABUZARLIKLAR) JADVALI
        self.cursor.execute('''
                            CREATE TABLE IF NOT EXISTS hodisalar
                            (
                                id
                                INTEGER
                                PRIMARY
                                KEY
                                AUTOINCREMENT,
                                vaqt
                                DATETIME
                                DEFAULT
                                CURRENT_TIMESTAMP,
                                kamera_id
                                INTEGER,
                                track_id
                                INTEGER,
                                xavf_turi
                                TEXT,
                                rasm_manzili
                                TEXT
                                DEFAULT
                                'mavjud_emas',
                                FOREIGN
                                KEY
                            (
                                kamera_id
                            ) REFERENCES kameralar
                            (
                                id
                            )
                                )
                            ''')

        # 3. SOZLAMALAR JADVALI
        self.cursor.execute('''
                            CREATE TABLE IF NOT EXISTS sozlamalar
                            (
                                id
                                INTEGER
                                PRIMARY
                                KEY
                                AUTOINCREMENT,
                                kalit
                                TEXT
                                UNIQUE
                                NOT
                                NULL,
                                qiymat
                                TEXT
                                NOT
                                NULL
                            )
                            ''')

        self.conn.commit()
        self._boshlangich_malumotlarni_qoshish()

    def _boshlangich_malumotlarni_qoshish(self):
        """Dastur birinchi marta yonganda default ma'lumotlarni yozib qo'yish"""
        # Standart kamerani qo'shish
        self.cursor.execute("SELECT count(*) FROM kameralar")
        if self.cursor.fetchone()[0] == 0:
            self.cursor.execute("INSERT INTO kameralar (nomi, ip_manzil) VALUES (?, ?)",
                                ("Asosiy Darvoza", "rtsp://admin:12345@192.168.1.10"))

        # Standart sozlamalarni qo'shish
        self.cursor.execute("INSERT OR IGNORE INTO sozlamalar (kalit, qiymat) VALUES ('sirena_yoqilgan', 'True')")
        self.cursor.execute("INSERT OR IGNORE INTO sozlamalar (kalit, qiymat) VALUES ('ai_sezgirligi', '0.5')")
        self.conn.commit()

    # ==================== MAXSUS METODLAR (CRUD) ====================

    def hodisa_qoshish(self, kamera_id, track_id, xavf_turi, rasm_manzili="mavjud_emas"):
        """Yangi qoidabuzarlikni bazaga yozish"""
        vaqt_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.cursor.execute('''
                            INSERT INTO hodisalar (vaqt, kamera_id, track_id, xavf_turi, rasm_manzili)
                            VALUES (?, ?, ?, ?, ?)
                            ''', (vaqt_str, kamera_id, track_id, xavf_turi, rasm_manzili))
        self.conn.commit()
        return self.cursor.lastrowid

    def barcha_hodisalarni_olish(self, limit=50):
        """Arxivni ko'rish uchun hodisalarni tortib olish"""
        self.cursor.execute('''
                            SELECT h.id, h.vaqt, k.nomi, h.track_id, h.xavf_turi
                            FROM hodisalar h
                                     JOIN kameralar k ON h.kamera_id = k.id
                            ORDER BY h.id DESC LIMIT ?
                            ''', (limit,))
        return self.cursor.fetchall()

    def bugungi_statistika(self):
        """Bugungi kunlik hisobotni olish"""
        bugun = datetime.now().strftime("%Y-%m-%d")
        self.cursor.execute("SELECT COUNT(DISTINCT track_id), COUNT(*) FROM hodisalar WHERE vaqt LIKE ?",
                            (f"{bugun}%",))
        return self.cursor.fetchone()

    def yopish(self):
        """Dastur yopilganda bazani xavfsiz uzish"""
        self.conn.close()


# Faylning o'zini tekshirib ko'rish uchun test kodi
if __name__ == "__main__":
    db = DatabaseManager()
    print("✅ Baza muvaffaqiyatli yaratildi va jadvallar shakllandi!")
    db.hodisa_qoshish(1, 105, "Taqiqlangan hududga kirdi")
    print("Oxirgi hodisalar:", db.barcha_hodisalarni_olish(2))