import cv2
import winsound
import threading
import time
import re
import math
import os
from datetime import datetime, timedelta
from queue import Queue
import tkinter as tk
from tkinter import scrolledtext, ttk
from PIL import Image, ImageTk
from stream_manager import StreamManager
from ultralytics import YOLO
from database import DatabaseManager
import concurrent.futures

# ================= KAMERALAR RO'YXATI =================
KAMERALAR_ROYXATI = [
    {"id": 1, "nomi": "Asosiy Darvoza", "url": "rtsp://admin:Xur12345@192.168.1.10:554/h264_stream"},
    # Qolgan kameralarni shu yerga qo'shishingiz mumkin
]


# ======================================================

def chaling_sirena():
    try:
        winsound.Beep(1000, 500)
    except Exception:
        pass


class AIGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("🛡️ AI Kuzatuv Markazi (Enterprise VMS)")
        self.root.geometry("1400x850")
        self.root.minsize(1024, 768)
        self.root.configure(bg="#e6e6e6")

        self.db = DatabaseManager()

        # 📂 ARXIV PAPKASINI AVTOMATIK YARATISH
        os.makedirs("arxiv_rasmlar", exist_ok=True)

        # AI taniydigan yangi sinflar (Classes)
        self.ai_sinflar = {0: "Odam", 2: "Mashina", 7: "Yuk_Mashinasi", 24: "Sumka"}

        self.grid_size = 2
        self.kamera_obektlari = {}
        self.cells = []

        self._build_ui()
        self._init_cameras()

        # YOLO modelini yuklash
        try:
            self.model = YOLO("yolov8n.pt")
        except Exception as e:
            self.model = None
            self.log_msg(f"🤖 AI: Model yuklashda xato: {e}")

        # Executor inference uchun
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)

        self.is_running = True
        self.update_frames()
        

    def _build_ui(self):
        # YUQORI PANEL (HEADER)
        self.header = tk.Frame(self.root, bg="#ffffff", height=50)
        self.header.pack(side=tk.TOP, fill=tk.X)
        self.header.pack_propagate(False)

        tk.Label(self.header, text="💠 AI KUZATUV TIZIMI", font=("Segoe UI", 16, "bold"), fg="#0084ff",
                 bg="#ffffff").pack(side=tk.LEFT, padx=20, pady=10)
        tk.Label(self.header, text="👤 Admin | Chiqish", font=("Segoe UI", 10), fg="#666666", bg="#ffffff",
                 cursor="hand2").pack(side=tk.RIGHT, padx=20, pady=10)

        # PASTKI PANEL (FOOTER)
        self.footer = tk.Frame(self.root, bg="#f5f5f5", height=50)
        self.footer.pack(side=tk.BOTTOM, fill=tk.X)
        self.footer.pack_propagate(False)

        left_foot = tk.Frame(self.footer, bg="#f5f5f5")
        left_foot.pack(side=tk.LEFT, padx=20, pady=10)
        tk.Button(left_foot, text="Jonli efir", bg="#ffffff", fg="#0084ff", font=("Segoe UI", 10, "bold"),
                  relief=tk.SOLID, bd=1).pack(side=tk.LEFT, padx=5)
        tk.Button(left_foot, text="Arxiv", bg="#ffffff", fg="#666666", font=("Segoe UI", 10), relief=tk.FLAT).pack(
            side=tk.LEFT, padx=5)

        center_foot = tk.Frame(self.footer, bg="#f5f5f5")
        center_foot.pack(side=tk.TOP, pady=10)
        btn_args = {"bg": "#ffffff", "fg": "#333333", "font": ("Consolas", 12), "relief": tk.SOLID, "bd": 1, "width": 4}
        tk.Button(center_foot, text="■", command=lambda: self.change_grid(1), **btn_args).pack(side=tk.LEFT, padx=2)
        tk.Button(center_foot, text="⊞", command=lambda: self.change_grid(2), **btn_args).pack(side=tk.LEFT, padx=2)
        tk.Button(center_foot, text="▦", command=lambda: self.change_grid(3), **btn_args).pack(side=tk.LEFT, padx=2)
        tk.Button(center_foot, text="🔠", command=lambda: self.change_grid(4), **btn_args).pack(side=tk.LEFT, padx=2)

        # MAIN CONTAINER
        self.main_container = tk.Frame(self.root, bg="#e6e6e6")
        self.main_container.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # CHAP PANEL (SIDEBAR)
        self.sidebar = tk.Frame(self.main_container, bg="#ffffff", width=300)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 2))
        self.sidebar.pack_propagate(False)

        self.tab_frame = tk.Frame(self.sidebar, bg="#f5f5f5", height=40)
        self.tab_frame.pack(side=tk.TOP, fill=tk.X)
        self.tab_frame.pack_propagate(False)

        self.btn_cam = tk.Button(self.tab_frame, text="📹 Kameralar", bg="#ffffff", fg="#0084ff",
                                 font=("Segoe UI", 10, "bold"), relief=tk.FLAT, command=self.show_cam_tab)
        self.btn_cam.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.btn_ai = tk.Button(self.tab_frame, text="💬 AI Chat", bg="#f5f5f5", fg="#666666",
                                font=("Segoe UI", 10, "bold"), relief=tk.FLAT, command=self.show_ai_tab)
        self.btn_ai.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.cam_content = tk.Frame(self.sidebar, bg="#ffffff")
        self.cam_content.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        tk.Label(self.cam_content, text="▾ Mening Kameralarim", bg="#ffffff", fg="#333333",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")

        for k in KAMERALAR_ROYXATI:
            f = tk.Frame(self.cam_content, bg="#ffffff")
            f.pack(fill=tk.X, pady=5)
            tk.Label(f, text="🟢", bg="#ffffff", fg="green", font=("Segoe UI", 8)).pack(side=tk.LEFT)
            tk.Label(f, text=k["nomi"], bg="#ffffff", fg="#666666", font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=5)

        self.ai_content = tk.Frame(self.sidebar, bg="#ffffff")

        self.log_area = scrolledtext.ScrolledText(self.ai_content, wrap=tk.WORD, font=("Consolas", 9), bg="#f9f9f9",
                                                  fg="#333333", bd=0)
        self.log_area.pack(pady=(0, 10), fill=tk.BOTH, expand=True)
        self.log_area.insert(tk.END,
                             f"🤖 AI: Yangi Multi-Modal tizim ishga tushdi! Endi faqat odamlarni emas, mashina va sumkalarni ham nazorat qilaman.\n")
        self.log_area.configure(state='disabled')

        self.cmd_entry = tk.Entry(self.ai_content, font=("Segoe UI", 10), bg="#f0f0f0", fg="#333333", relief=tk.FLAT)
        self.cmd_entry.pack(fill=tk.X, ipady=8, pady=(0, 5))
        self.cmd_entry.bind("<Return>", self.process_command)

        tk.Button(self.ai_content, text="Yuborish", bg="#0084ff", fg="white", font=("Segoe UI", 10, "bold"),
                  relief=tk.FLAT, command=self.process_command).pack(fill=tk.X, ipady=4)

        # MARKAZIY VIDEO GRID
        self.video_wrapper = tk.Frame(self.main_container, bg="#ffffff")
        self.video_wrapper.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.video_wrapper.grid_propagate(False)

        for i in range(16):
            lbl = tk.Label(self.video_wrapper, bg="#383838")
            self.cells.append(lbl)

        self.change_grid(2)

    def show_cam_tab(self):
        self.ai_content.pack_forget()
        self.cam_content.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.btn_cam.config(bg="#ffffff", fg="#0084ff")
        self.btn_ai.config(bg="#f5f5f5", fg="#666666")

    def show_ai_tab(self):
        self.cam_content.pack_forget()
        self.ai_content.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.btn_ai.config(bg="#ffffff", fg="#0084ff")
        self.btn_cam.config(bg="#f5f5f5", fg="#666666")

    def change_grid(self, size):
        self.grid_size = size
        for lbl in self.cells:
            lbl.grid_forget()
            lbl.config(image="", text="")

        for i in range(4):
            self.video_wrapper.rowconfigure(i, weight=0, uniform="")
            self.video_wrapper.columnconfigure(i, weight=0, uniform="")

        for i in range(size):
            self.video_wrapper.rowconfigure(i, weight=1, uniform="my_rows")
            self.video_wrapper.columnconfigure(i, weight=1, uniform="my_cols")

        total_cells = size * size
        for i in range(total_cells):
            r = i // size
            c = i % size
            self.cells[i].grid(row=r, column=c, sticky="nsew", padx=1, pady=1)

    def _init_cameras(self):
        for idx, kam in enumerate(KAMERALAR_ROYXATI):
            if idx >= 16: break
            navbat = Queue(maxsize=5)
            oqim = StreamManager(f"kamera_{kam['id']}", kam['url'], navbat, frame_skip=5)
            oqim.start()
            self.kamera_obektlari[kam['id']] = {
                "nomi": kam['nomi'],
                "cell_index": idx,
                "queue": navbat,
                "stream": oqim,
                "oxirgi_signal": 0
            }

    def log_msg(self, msg):
        self.log_area.configure(state='normal')
        self.log_area.insert(tk.END, msg + "\n")
        self.log_area.see(tk.END)
        self.log_area.configure(state='disabled')

    def process_command(self, event=None):
        cmd_raw = self.cmd_entry.get().lower().strip()
        self.cmd_entry.delete(0, tk.END)
        if not cmd_raw: return

        self.log_msg(f"\n👤 Siz: {cmd_raw}")
        cmd_clean = re.sub(r'[^\w\s:]', '', cmd_raw)

        try:
            if "reyting" in cmd_clean or "kop" in cmd_clean:
                self.db.cursor.execute(
                    "SELECT track_id, COUNT(*) as marta FROM hodisalar GROUP BY track_id ORDER BY marta DESC LIMIT 1")
                row = self.db.cursor.fetchone()
                if row:
                    self.log_msg(f"🤖 AI: Eng ko'p qoidabuzar ID {row[0]}. Jami {row[1]} marta.")
                else:
                    self.log_msg("🤖 AI: Hali hech kim qoidabuzarlik qilmadi.")
            else:
                self.log_msg("🤖 AI: So'rovingiz tahlil qilinmoqda...")
        except Exception as e:
            self.log_msg(f"🤖 AI: Xatolik: {e}")

    def _run_inference(self, frame):
        if self.model is None:
            return None
        try:
            # Multi-Modal tahlil: Odam(0), Mashina(2), Yuk_mashinasi(7), Sumka(24)
            return self.model.track(frame, persist=True, classes=[0, 2, 7, 24], verbose=False)
        except Exception as e:
            return e

    def update_frames(self):
        if not self.is_running:
            return

        wrapper_w = self.video_wrapper.winfo_width()
        wrapper_h = self.video_wrapper.winfo_height()

        for kam_id, data in list(self.kamera_obektlari.items()):
            cell_idx = data["cell_index"]

            if cell_idx >= (self.grid_size * self.grid_size):
                if not data["queue"].empty():
                    try:
                        data["queue"].get_nowait()
                    except Exception:
                        pass
                continue

            if data["queue"].empty(): continue
            try:
                frame_data = data["queue"].get_nowait()
            except Exception:
                continue

            frame = frame_data.get('frame')
            if frame is None: continue

            try:
                frame = cv2.rotate(frame, cv2.ROTATE_180)
            except Exception:
                pass

            lbl = self.cells[cell_idx]

            if wrapper_w > 50 and wrapper_h > 50:
                katak_kengligi = max(10, int(wrapper_w / self.grid_size) - 2)
                katak_balandligi = max(10, int(wrapper_h / self.grid_size) - 2)
                try:
                    frame = cv2.resize(frame, (katak_kengligi, katak_balandligi))
                except Exception:
                    pass
            else:
                katak_kengligi, katak_balandligi = frame.shape[1], frame.shape[0]

            hudud_x1, hudud_y1 = int(katak_kengligi * 0.15), int(katak_balandligi * 0.15)
            hudud_x2, hudud_y2 = int(katak_kengligi * 0.85), int(katak_balandligi * 0.85)

            # Rasm qirqish uchun original tasvirdan nusxa
            clean_frame = frame.copy()

            xavfli_obektlar_royxati = []

            inference_future = None
            try:
                inference_future = self.executor.submit(self._run_inference, frame.copy())
                try:
                    res = inference_future.result(timeout=0.5)
                except concurrent.futures.TimeoutError:
                    inference_future.cancel()
                    res = None
                except Exception as e:
                    res = e
            except Exception as e:
                res = e

            if isinstance(res, Exception): res = None
            results = res if res is not None else []

            if results and len(results) > 0:
                res0 = results[0]
                try:
                    if hasattr(res0, "boxes") and len(res0.boxes) > 0:
                        try:
                            boxes_xy = res0.boxes.xyxy.cpu().int().tolist()
                        except Exception:
                            try:
                                boxes_xy = res0.boxes.xyxy.tolist()
                            except Exception:
                                boxes_xy = []

                        track_ids = []
                        if hasattr(res0.boxes, "id") and res0.boxes.id is not None:
                            try:
                                track_ids = res0.boxes.id.cpu().int().tolist()
                            except Exception:
                                try:
                                    track_ids = res0.boxes.id.tolist()
                                except Exception:
                                    track_ids = []
                        if not track_ids: track_ids = list(range(len(boxes_xy)))

                        class_ids = []
                        if hasattr(res0.boxes, "cls") and res0.boxes.cls is not None:
                            try:
                                class_ids = res0.boxes.cls.cpu().int().tolist()
                            except Exception:
                                try:
                                    class_ids = res0.boxes.cls.tolist()
                                except Exception:
                                    class_ids = [0] * len(boxes_xy)
                        if not class_ids: class_ids = [0] * len(boxes_xy)

                        for box, track_id, c_id in zip(boxes_xy, track_ids, class_ids):
                            try:
                                x1, y1, x2, y2 = map(int, box)
                            except Exception:
                                continue

                            foot_x, foot_y = int((x1 + x2) / 2), int(y2)
                            obekt_turi = self.ai_sinflar.get(c_id, "Noma'lum")

                            if (hudud_x1 < foot_x < hudud_x2) and (hudud_y1 < foot_y < hudud_y2):
                                xavfli_obektlar_royxati.append({
                                    "id": track_id, "turi": obekt_turi, "box": (x1, y1, x2, y2)
                                })
                                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                                cv2.putText(frame, f"ID:{track_id} {obekt_turi} (XAVF)", (x1, max(0, y1 - 10)),
                                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                            else:
                                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 1)
                                cv2.putText(frame, obekt_turi, (x1, max(0, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.4,
                                            (0, 255, 0), 1)
                except Exception as e:
                    pass

            xavf_bor = len(xavfli_obektlar_royxati) > 0
            hudud_rangi = (0, 0, 255) if xavf_bor else (255, 0, 0)

            try:
                cv2.rectangle(frame, (hudud_x1, hudud_y1), (hudud_x2, hudud_y2), hudud_rangi, 2)
            except Exception:
                pass

            # ================= VISUAL OVERLAYS (Nomi va AI Miltillovchi Belgi) =================
            try:
                # 1. Kamera nomi (Tepa chap burchakda)
                cv2.rectangle(frame, (0, 0), (200, 30), (0, 0, 0), -1)
                cv2.putText(frame, data["nomi"], (5, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

                # 2. AI ACTIVE Indikatori (Tepa o'ng burchakda)
                ai_bg_x1 = katak_kengligi - 120
                cv2.rectangle(frame, (ai_bg_x1, 0), (katak_kengligi, 30), (0, 0, 0), -1)

                # Miltillash effekti (Har 0.5 soniyada rangi o'zgaradi)
                if int(time.time() * 2) % 2 == 0:
                    cv2.circle(frame, (ai_bg_x1 + 15, 15), 5, (0, 255, 0), -1)  # Yorqin yashil
                else:
                    cv2.circle(frame, (ai_bg_x1 + 15, 15), 5, (0, 100, 0), -1)  # Xira yashil

                cv2.putText(frame, "AI ACTIVE", (ai_bg_x1 + 30, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
            except Exception:
                pass
            # =================================================================================

            hozir = time.time()
            if xavf_bor and (hozir - data.get("oxirgi_signal", 0) > 5):
                threading.Thread(target=chaling_sirena, daemon=True).start()

                asosiy_xavf = xavfli_obektlar_royxati[0]
                q_id = asosiy_xavf["id"]
                q_turi = asosiy_xavf["turi"]
                qx1, qy1, qx2, qy2 = asosiy_xavf["box"]

                crop_y1, crop_y2 = max(0, qy1), min(clean_frame.shape[0], qy2)
                crop_x1, crop_x2 = max(0, qx1), min(clean_frame.shape[1], qx2)
                qirqilgan_rasm = clean_frame[crop_y1:crop_y2, crop_x1:crop_x2]

                hozir_str = datetime.now().strftime("%Y%m%d_%H%M%S")
                rasm_manzili = f"arxiv_rasmlar/kam{kam_id}_{q_turi}_{hozir_str}_id{q_id}.jpg"

                try:
                    cv2.imwrite(rasm_manzili, qirqilgan_rasm)
                except Exception:
                    rasm_manzili = "saqlanmadi"

                try:
                    self.db.hodisa_qoshish(kamera_id=kam_id, track_id=q_id, xavf_turi=f"Ruxsatsiz {q_turi}",
                                           rasm_manzili=rasm_manzili)
                except Exception as e:
                    self.log_msg(f"🤖 AI: DB yozishda xato: {e}")

                self.log_msg(f"📸 {data['nomi']}: {q_turi} (ID: {q_id}) kameraga tushdi! Rasm arxivlandi.")
                data["oxirgi_signal"] = hozir

            try:
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(frame_rgb)
                imgtk = ImageTk.PhotoImage(image=img)
                lbl.imgtk = imgtk
                lbl.configure(image=imgtk, text="")
            except Exception as e:
                pass

        self.root.after(15, self.update_frames)

    def on_closing(self):
        self.is_running = False
        for data in self.kamera_obektlari.values():
            try:
                data["stream"].stop()
            except Exception:
                pass
        try:
            self.executor.shutdown(wait=False)
        except Exception:
            pass
        try:
            self.db.yopish()
        except Exception:
            pass
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = AIGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()