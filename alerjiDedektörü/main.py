import cv2
import easyocr
import numpy as np
import customtkinter as ctk
from tkinter import filedialog, messagebox
import random

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")

class FinalSunumSistemi(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Alerji Dedektörü")
        self.geometry("900x850")
        self.configure(fg_color="#FFFFFF")

        try:
            self.reader = easyocr.Reader(['tr', 'en'], gpu=False)
        except: pass

        self.kategoriler = {
            "🥛 Süt & Şeker": ["Sut", "Seker", "Yogurt", "Peynir", "Krema", "Kakaolu", "Laktoz", "Meyveli"],
            "🥜 Kuruyemiş": ["Fistik", "Findik", "Ceviz", "Badem", "Kaju", "Susam", "Antep", "Tarcin"],
            "🌾 Tahıl & Un": ["Bugday", "Gluten", "Un", "Arpa", "Yulaf", "Nisasta", "Kepek"],
            "🍓 Meyve & Sebze": ["Cilek", "Kivi", "Domates", "Soya", "Sarmisak", "Elma", "Armut", "Kiraz", "Visne"],
            "🥩 Et Ürünleri" : ["Kirmizi Et", "Beyaz Et", "Tavuk", "Balik", "Karides", "Dana", "Kuzu"],
        }
        
        self.oneriler = {
            "MEYVELI": "Taze ve doğal meyvelerle kendi atıştırmalığını hazırla! 🍎",
            "KAKAO": "Keçiboynuzu unu çok daha sağlıklı bir alternatiftir! 🍫",
            "SEKER": "Hurma ezmesi doğal bir tatlandırıcıdır! 🍯",
            "SUT": "Bitkisel (Yulaf/Badem) sütleri deneyebilirsin! 🥛",
            "UN": "Glutensiz karabuğday unu harika bir seçim! 🌾"
        }

        self.secilenler = {}
        self.arayuz_kur()

    def arayuz_kur(self):
        ctk.CTkLabel(self, text="SAĞLIKLI YAŞAM", font=("Helvetica", 13, "bold"), text_color="#2E7D32").pack(pady=(20, 0))
        ctk.CTkLabel(self, text="BİLGİ REHBERİ", font=("Helvetica", 42, "bold"), text_color="black").pack(pady=(0, 20))

        p_f = ctk.CTkFrame(self, fg_color="transparent")
        p_f.pack(pady=5)
        self.e_ad = ctk.CTkEntry(p_f, placeholder_text="Ad Soyad", width=180, corner_radius=20)
        self.e_ad.grid(row=0, column=0, padx=5)
        self.e_yas = ctk.CTkEntry(p_f, placeholder_text="Yaş", width=70, corner_radius=20)
        self.e_yas.grid(row=0, column=1, padx=5)
        self.e_not = ctk.CTkEntry(p_f, placeholder_text="Alerji/Not", width=180, corner_radius=20)
        self.e_not.grid(row=0, column=2, padx=5)

        self.scroll = ctk.CTkScrollableFrame(self, width=700, height=380, fg_color="transparent")
        self.scroll.pack(pady=20)

        for kat, maddeler in self.kategoriler.items():
            f = ctk.CTkFrame(self.scroll, fg_color="#F8F9FA", corner_radius=12)
            f.pack(fill="x", pady=5, padx=10)
            ctk.CTkLabel(f, text=kat, font=("Helvetica", 12, "bold")).pack(anchor="w", padx=15, pady=5)
            
            c_f = ctk.CTkFrame(f, fg_color="transparent")
            c_f.pack(fill="x", padx=20, pady=5)
            for i, m in enumerate(maddeler):
                v = ctk.BooleanVar()
                cb = ctk.CTkCheckBox(c_f, text=m, variable=v, font=("Helvetica", 11), checkbox_width=18, checkbox_height=18)
                cb.grid(row=i//3, column=i%3, padx=10, pady=5, sticky="w")
                self.secilenler[m] = v

        btn_f = ctk.CTkFrame(self, fg_color="transparent")
        btn_f.pack(pady=20)
        ctk.CTkButton(btn_f, text="📷 Kamerayı Başlat", command=self.kamera, width=200, height=50, corner_radius=25, fg_color="black").grid(row=0, column=0, padx=10)
        ctk.CTkButton(btn_f, text="🖼️ Fotoğraf Yükle", command=self.dosya, width=200, height=50, corner_radius=25, fg_color="#2E7D32").grid(row=0, column=1, padx=10)

    def metni_norm(self, t):
        t = t.lower().replace('ı','i').replace('ş','s').replace('ç','c').replace('ö','o').replace('ü','u').replace('ğ','g')
        return t.strip()

    def analiz_et(self, img):
        # OCR Ön İşleme (Görüntüyü temizle)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        res = self.reader.readtext(gray)
        raw_text = " ".join([t[1] for t in res])
        clean_text = self.metni_norm(raw_text)

        # 1. GIDA OLMAYAN MADDE FİLTRESİ (En Sıkı Hali)
        kozmetik = ["dudak", "bakim", "krem", "balm", "care", "gloss", "stick", "shampoo", "lotion", "serum", "ml", "ointment"]
        gida_kaniti = ["icindekiler", "seker", "enerji", "protein", "yag", "kcal", "karbonhidrat", "meyve", "kek", "kakao", "sut"]
        
        is_gida_degil = any(x in clean_text for x in kozmetik)
        is_gida_mi = any(x in clean_text for x in gida_kaniti)

        # Eğer kozmetik kelimesi geçiyorsa VEYA hiçbir gıda kanıtı bulunamadıysa:
        if is_gida_degil or (not is_gida_mi and len(clean_text) > 0):
             self.sonuc_ekrani([], is_food=False)
             return

        # 2. ALERJEN TARAMA
        found = []
        for madde, var in self.secilenler.items():
            if var.get():
                norm_madde = self.metni_norm(madde)
                if norm_madde in clean_text:
                    found.append(madde.upper())

        self.sonuc_ekrani(list(set(found)), is_food=True)

    def sonuc_ekrani(self, allergens, is_food):
        pop = ctk.CTkToplevel(self)
        pop.title("Analiz")
        pop.geometry("400x500")
        pop.attributes("-topmost", True)

        if not is_food:
            ctk.CTkLabel(pop, text="🚫 BU BİR GIDA DEĞİL", font=("Helvetica", 20, "bold"), text_color="red").pack(pady=40)
            ctk.CTkLabel(pop, text="Sistem bu ürünü gıda olarak algılamadı.\nLütfen bir yiyecek paketi gösterin.", wraplength=300).pack()
            return

        if allergens:
            ctk.CTkLabel(pop, text="⚠️ RİSKLİ ÜRÜN!", font=("Helvetica", 24, "bold"), text_color="#C62828").pack(pady=20)
            ctk.CTkLabel(pop, text=f"Tespit Edilen: {', '.join(allergens)}", font=("Helvetica", 14, "bold")).pack()
            
            ref = "MEYVELI" if "MEYVELI" in allergens[0] else "SEKER"
            if "KAKAO" in allergens[0]: ref = "KAKAO"
            elif "UN" in allergens[0]: ref = "UN"
            
            f_o = ctk.CTkFrame(pop, fg_color="#F1F8E9", corner_radius=10)
            f_o.pack(pady=30, padx=20, fill="x")
            ctk.CTkLabel(f_o, text=f"💡 ÖNERİ:\n{self.oneriler.get(ref, 'Doğal meyveleri seçebilirsiniz!')}", 
                         text_color="#2E7D32", font=("Helvetica", 12, "bold"), wraplength=300).pack(pady=15)
        else:
            ctk.CTkLabel(pop, text="✅ GÜVENLİ", font=("Helvetica", 28, "bold"), text_color="#2E7D32").pack(pady=80)
            ctk.CTkLabel(pop, text="Alerjen maddelere rastlanmadı.").pack()

    def kamera(self):
        cap = cv2.VideoCapture(0)
        while True:
            ret, frame = cap.read()
            cv2.imshow("Kamera - Analiz icin 'S'", frame)
            if cv2.waitKey(1) == ord('s'):
                self.analiz_et(frame); break
            elif cv2.waitKey(1) == ord('q'): break
        cap.release(); cv2.destroyAllWindows()

    def dosya(self):
        path = filedialog.askopenfilename()
        if path:
            img = cv2.imread(path)
            self.analiz_et(img)

if __name__ == "__main__":
    app = FinalSunumSistemi()
    app.mainloop()