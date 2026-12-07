import os
import sys
import json
import time
import threading
import customtkinter as ctk
from pydantic import BaseModel
from google import genai
from google.genai import types
from playwright.sync_api import sync_playwright

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CONFIG_FILE = os.path.join(BASE_DIR, "config_globalexam.json")
SESSION_DIR = os.path.join(BASE_DIR, "session_globalexam")
URL_PARTIE_5 = "https://exam.global-exam.com/library/trainings/exercises/77001/activities"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class ReponseQuestion(BaseModel):
    numero_question: int
    analyse_probabiliste: str
    index_choix: int


class ReponsesPage(BaseModel):
    reponses: list[ReponseQuestion]


class GlobalExamApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("GLOBALEXAM // STUDIO")
        self.geometry("760x640")
        self.resizable(False, False)
        self.configure(fg_color="#0A0A0C")

        self.config_data = self.charger_config()
        self.stop_event = threading.Event()
        self.command_queue = None
        self.bot_thread = None

        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True, padx=32, pady=28)

        self.build_header()

        self.dynamic_frame = ctk.CTkFrame(
            self.main_container,
            fg_color="#121216",
            corner_radius=16,
            border_width=1,
            border_color="#22222A"
        )
        self.dynamic_frame.pack(fill="both", expand=True, pady=(20, 0))

        if self.config_data.get("email") and self.config_data.get("password"):
            self.afficher_ecran_confirmation_identifiants()
        else:
            self.afficher_ecran_saisie_identifiants()

    def build_header(self):
        header = ctk.CTkFrame(self.main_container, fg_color="transparent")
        header.pack(fill="x")

        ctk.CTkLabel(
            header,
            text="GLOBALEXAM STUDIO",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color="#FFFFFF"
        ).pack(side="left")

        self.status_badge = ctk.CTkLabel(
            header,
            text="● EN ATTENTE",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color="#8E8E93",
            fg_color="#18181E",
            corner_radius=8,
            padx=12,
            pady=4
        )
        self.status_badge.pack(side="right")

    def set_status(self, texte, couleur="#FFFFFF"):
        self.after(0, lambda: self.status_badge.configure(text=f"● {texte}", text_color=couleur))

    def clear_dynamic_frame(self):
        for widget in self.dynamic_frame.winfo_children():
            widget.destroy()

    def charger_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def sauvegarder_config(self, email, password, api_key):
        self.config_data = {
            "email": email.strip(),
            "password": password.strip(),
            "api_key": api_key.strip()
        }
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self.config_data, f, indent=2)

    # ==========================================================================
    # ÉCRAN 1A : CONFIRMATION DES IDENTIFIANTS MÉMORISÉS
    # ==========================================================================
    def afficher_ecran_confirmation_identifiants(self):
        self.clear_dynamic_frame()
        self.set_status("IDENTIFIANTS DÉTECTÉS", "#38BDF8")

        box = ctk.CTkFrame(self.dynamic_frame, fg_color="transparent")
        box.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            box,
            text="Session enregistrée",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color="#FFFFFF"
        ).pack(pady=(0, 8))

        ctk.CTkLabel(
            box,
            text="Gardons-nous les mêmes identifiants pour ouvrir GlobalExam ?",
            font=ctk.CTkFont(family="Segoe UI", size=14),
            text_color="#A1A1AA"
        ).pack(pady=(0, 24))

        card = ctk.CTkFrame(box, fg_color="#1A1A22", corner_radius=12, border_width=1, border_color="#2E2E38")
        card.pack(fill="x", padx=20, pady=(0, 28))

        ctk.CTkLabel(
            card,
            text=self.config_data.get("email", ""),
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color="#FFFFFF"
        ).pack(pady=(16, 4), padx=36)

        has_api = "Configurée (••••••••)" if self.config_data.get("api_key") else "Non renseignée"
        ctk.CTkLabel(
            card,
            text=f"Mot de passe : ••••••••••   |   Clé API : {has_api}",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#71717A"
        ).pack(pady=(0, 16), padx=36)

        btn_row = ctk.CTkFrame(box, fg_color="transparent")
        btn_row.pack()

        ctk.CTkButton(
            btn_row,
            text="OUI, LANCER LA SESSION",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="#FFFFFF",
            text_color="#000000",
            hover_color="#E4E4E7",
            height=44,
            width=210,
            corner_radius=10,
            command=self.demarrer_session_navigateur
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            btn_row,
            text="NON, MODIFIER",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="#1F1F27",
            text_color="#FFFFFF",
            hover_color="#2C2C36",
            border_width=1,
            border_color="#3F3F46",
            height=44,
            width=160,
            corner_radius=10,
            command=self.afficher_ecran_saisie_identifiants
        ).pack(side="left", padx=8)

    # ==========================================================================
    # ÉCRAN 1B : SAISIE DE NOUVEAUX IDENTIFIANTS
    # ==========================================================================
    def afficher_ecran_saisie_identifiants(self):
        self.clear_dynamic_frame()
        self.set_status("CONFIGURATION COMPTE", "#F59E0B")

        box = ctk.CTkFrame(self.dynamic_frame, fg_color="transparent")
        box.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            box,
            text="Configuration GlobalExam",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color="#FFFFFF"
        ).pack(pady=(0, 6))

        ctk.CTkLabel(
            box,
            text="Vos identifiants et votre clé API restent stockés uniquement sur votre PC.",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color="#A1A1AA"
        ).pack(pady=(0, 22))

        self.entry_email = ctk.CTkEntry(
            box,
            placeholder_text="Adresse email étudiante (ex: nom@student.junia.com)",
            width=400,
            height=42,
            corner_radius=10,
            fg_color="#1A1A22",
            border_color="#2E2E38",
            text_color="#FFFFFF"
        )
        self.entry_email.pack(pady=6)
        if self.config_data.get("email"):
            self.entry_email.insert(0, self.config_data["email"])

        self.entry_pass = ctk.CTkEntry(
            box,
            placeholder_text="Mot de passe GlobalExam",
            show="•",
            width=400,
            height=42,
            corner_radius=10,
            fg_color="#1A1A22",
            border_color="#2E2E38",
            text_color="#FFFFFF"
        )
        self.entry_pass.pack(pady=6)
        if self.config_data.get("password"):
            self.entry_pass.insert(0, self.config_data["password"])

        self.entry_api = ctk.CTkEntry(
            box,
            placeholder_text="Clé API Google Gemini (pour le mode Examen Blanc)",
            show="•",
            width=400,
            height=42,
            corner_radius=10,
            fg_color="#1A1A22",
            border_color="#2E2E38",
            text_color="#FFFFFF"
        )
        self.entry_api.pack(pady=6)
        if self.config_data.get("api_key"):
            self.entry_api.insert(0, self.config_data["api_key"])

        self.lbl_err_login = ctk.CTkLabel(box, text="", text_color="#EF4444", font=ctk.CTkFont(size=12))
        self.lbl_err_login.pack(pady=(4, 8))

        ctk.CTkButton(
            box,
            text="ENREGISTRER & OUVRIR GLOBALEXAM",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="#FFFFFF",
            text_color="#000000",
            hover_color="#E4E4E7",
            height=44,
            width=400,
            corner_radius=10,
            command=self.valider_et_lancer
        ).pack(pady=(4, 0))

    def valider_et_lancer(self):
        email = self.entry_email.get().strip()
        pwd = self.entry_pass.get().strip()
        api = self.entry_api.get().strip()
        if not email or not pwd:
            self.lbl_err_login.configure(text="Veuillez renseigner votre email et votre mot de passe.")
            return
        self.sauvegarder_config(email, pwd, api)
        self.demarrer_session_navigateur()

    # ==========================================================================
    # ÉCRAN 2 : TABLEAU DE BORD DE PILOTAGE
    # ==========================================================================
    def demarrer_session_navigateur(self):
        self.clear_dynamic_frame()
        self.set_status("OUVERTURE NAVIGATEUR...", "#F59E0B")

        top_controls = ctk.CTkFrame(self.dynamic_frame, fg_color="transparent")
        top_controls.pack(fill="x", padx=20, pady=(20, 12))

        self.btn_exo = ctk.CTkButton(
            top_controls,
            text="▶  MODE EXERCICES",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="#FFFFFF",
            text_color="#000000",
            hover_color="#E4E4E7",
            height=44,
            corner_radius=10,
            state="disabled",
            command=self.preparer_mode_exo
        )
        self.btn_exo.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.btn_exam = ctk.CTkButton(
            top_controls,
            text="✦  EXAMEN BLANC IA",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="#2563EB",
            text_color="#FFFFFF",
            hover_color="#1D4ED8",
            height=44,
            corner_radius=10,
            state="disabled",
            command=self.preparer_mode_exam
        )
        self.btn_exam.pack(side="left", fill="x", expand=True, padx=6)

        self.btn_stop = ctk.CTkButton(
            top_controls,
            text="❚❚  PAUSE",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="#27272A",
            text_color="#FFFFFF",
            hover_color="#3F3F46",
            height=44,
            width=110,
            corner_radius=10,
            state="disabled",
            command=self.interrompre_tache
        )
        self.btn_stop.pack(side="left", padx=6)

        self.btn_exit = ctk.CTkButton(
            top_controls,
            text="✕  EXIT",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="#7F1D1D",
            text_color="#FECACA",
            hover_color="#991B1B",
            height=44,
            width=95,
            corner_radius=10,
            command=self.quitter_application
        )
        self.btn_exit.pack(side="left", padx=(6, 0))

        self.action_banner = ctk.CTkFrame(
            self.dynamic_frame,
            fg_color="#1A1A24",
            corner_radius=12,
            border_width=1,
            border_color="#2E2E3E"
        )
        self.action_banner.pack(fill="x", padx=20, pady=(0, 12))

        self.banner_label = ctk.CTkLabel(
            self.action_banner,
            text="Ouverture du navigateur et connexion à GlobalExam...",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color="#E4E4E7",
            wraplength=460,
            justify="left"
        )
        self.banner_label.pack(side="left", padx=16, pady=14)

        self.banner_btn_primary = ctk.CTkButton(
            self.action_banner,
            text="DÉMARRER",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color="#10B981",
            text_color="#000000",
            hover_color="#059669",
            height=34,
            width=120,
            corner_radius=8
        )
        self.banner_btn_secondary = ctk.CTkButton(
            self.action_banner,
            text="MENU",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color="#27272A",
            text_color="#FFFFFF",
            hover_color="#3F3F46",
            height=34,
            width=80,
            corner_radius=8
        )

        self.log_box = ctk.CTkTextbox(
            self.dynamic_frame,
            fg_color="#09090B",
            text_color="#A1A1AA",
            font=ctk.CTkFont(family="Consolas", size=12),
            corner_radius=12,
            border_width=1,
            border_color="#1E1E24"
        )
        self.log_box.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        self.log_box.configure(state="disabled")

        self.bot_thread = threading.Thread(target=self.worker_playwright, daemon=True)
        self.bot_thread.start()

    def log(self, message):
        def _append():
            self.log_box.configure(state="normal")
            self.log_box.insert("end", f"{message}\n")
            self.log_box.see("end")
            self.log_box.configure(state="disabled")
        self.after(0, _append)

    def set_banner(self, texte, btn1_text=None, btn1_cmd=None, btn2_text=None, btn2_cmd=None):
        def _update():
            self.banner_label.configure(text=texte)
            self.banner_btn_primary.pack_forget()
            self.banner_btn_secondary.pack_forget()
            if btn2_text and btn2_cmd:
                self.banner_btn_secondary.configure(text=btn2_text, command=btn2_cmd)
                self.banner_btn_secondary.pack(side="right", padx=(4, 14), pady=12)
            if btn1_text and btn1_cmd:
                self.banner_btn_primary.configure(text=btn1_text, command=btn1_cmd)
                self.banner_btn_primary.pack(side="right", padx=(8, 10 if not btn2_text else 4), pady=12)
        self.after(0, _update)

    def activer_menu_principal(self):
        def _enable():
            self.btn_exo.configure(state="normal")
            self.btn_exam.configure(state="normal")
            self.btn_stop.configure(state="disabled")
            self.set_status("SESSION PRÊTE", "#10B981")
            self.set_banner("Session GlobalExam active. Choisissez un mode ci-dessus (Exercices ou Examen Blanc).")
        self.after(0, _enable)

    def preparer_mode_exo(self):
        self.set_banner(
            "Mode EXERCICES sélectionné : placez-vous si besoin ou cliquez sur LANCER.",
            btn1_text="▶ LANCER EXO",
            btn1_cmd=lambda: self.declencher_tache("exo"),
            btn2_text="ANNULER",
            btn2_cmd=self.activer_menu_principal
        )

    def preparer_mode_exam(self):
        if not self.config_data.get("api_key"):
            self.set_banner(
                "Clé API Gemini manquante. Cliquez sur EXIT, relancez et renseignez votre clé API.",
                btn1_text="RETOUR MENU",
                btn1_cmd=self.activer_menu_principal
            )
            return

        self.set_banner(
            "Mode EXAMEN BLANC : ouvrez votre examen dans le navigateur puis cliquez sur LANCER.",
            btn1_text="✦ LANCER EXAM",
            btn1_cmd=lambda: self.declencher_tache("exam"),
            btn2_text="ANNULER",
            btn2_cmd=self.activer_menu_principal
        )

    def declencher_tache(self, mode):
        self.stop_event.clear()
        self.btn_exo.configure(state="disabled")
        self.btn_exam.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        self.set_banner(f"Exécution en cours ({mode.upper()})... Cliquez sur PAUSE à tout moment pour arrêter.")
        self.command_queue = mode

    def interrompre_tache(self):
        self.log("\n[PAUSE] Demande d'arrêt en cours...")
        self.stop_event.set()
        self.btn_stop.configure(state="disabled")

    def quitter_application(self):
        self.stop_event.set()
        self.command_queue = "exit"
        self.destroy()
        os._exit(0)

    # ==========================================================================
    # MOTEUR PLAYWRIGHT & IA (DEMARRAGE INSTANTANE VIA CHROME / EDGE)
    # ==========================================================================
    def fermer_popups(self, page):
        ne_plus_afficher = page.locator('label:has-text("Ne plus afficher"):visible').first
        if ne_plus_afficher.count() > 0:
            try:
                ne_plus_afficher.click(force=True, timeout=1500)
            except Exception:
                pass

        for texte in ["Démarrer", "Compris", "J'ai compris", "Accepter", "Tout accepter"]:
            btn = page.locator(f'button:has-text("{texte}"):visible, a:has-text("{texte}"):visible').first
            if btn.count() > 0:
                try:
                    btn.click(force=True, timeout=2000)
                    self.log(f"  -> Clic automatique sur '{texte}'")
                    time.sleep(1.2)
                except Exception:
                    pass

    def ouvrir_navigateur_rapide(self, p):
        """Lance instantanement Google Chrome ou Microsoft Edge deja present sur le PC."""
        for canal, nom in [("chrome", "Google Chrome"), ("msedge", "Microsoft Edge"), (None, "Chromium intégré")]:
            try:
                self.log(f"0. Démarrage rapide via {nom}...")
                kwargs = {
                    "user_data_dir": SESSION_DIR,
                    "headless": False,
                    "viewport": {"width": 1280, "height": 900}
                }
                if canal:
                    kwargs["channel"] = canal
                return p.chromium.launch_persistent_context(**kwargs)
            except Exception:
                continue
        raise RuntimeError("Aucun navigateur compatible (Chrome/Edge) trouvé sur ce PC.")

    def worker_playwright(self):
        api_key = self.config_data.get("api_key", "")
        client_ia = genai.Client(api_key=api_key) if api_key else None
        email = self.config_data.get("email", "")
        password = self.config_data.get("password", "")

        try:
            with sync_playwright() as p:
                context = self.ouvrir_navigateur_rapide(p)
                page = context.pages[0] if context.pages else context.new_page()

                self.log("1. Ouverture de GlobalExam...")
                page.goto("https://exam.global-exam.com/")
                time.sleep(3)
                self.fermer_popups(page)

                sel_login = (
                    'a:has-text("Se connecter"):visible, '
                    'button:has-text("Se connecter"):visible, '
                    'a:has-text("Connexion"):visible'
                )
                btn_login = page.locator(sel_login).first
                if btn_login.count() > 0:
                    btn_login.click(force=True)
                    time.sleep(2.5)
                    self.fermer_popups(page)

                champ_email = page.locator('input[type="email"]:visible, input[name="email"]:visible').first
                if champ_email.count() > 0:
                    self.log(f"2. Connexion automatique avec {email}...")
                    champ_email.fill(email)
                    time.sleep(0.3)
                    champ_mdp = page.locator('input[type="password"]:visible').first
                    if champ_mdp.count() > 0:
                        champ_mdp.fill(password)
                        time.sleep(0.3)
                        sel_sub = (
                            'button[type="submit"]:visible, '
                            'button:has-text("Connexion"):visible, '
                            'button:has-text("Se connecter"):visible'
                        )
                        page.locator(sel_sub).first.click(force=True)
                        time.sleep(4)

                if "login" in page.url or page.locator('input[type="password"]:visible').count() > 0:
                    self.set_status("CONNEXION MANUELLE REQUISE", "#F59E0B")
                    self.log("[Action requise] Finalisez la connexion dans le navigateur puis cliquez sur CONFIRMER.")
                    attente_sso = threading.Event()
                    self.set_banner(
                        "Finalisez la connexion dans le navigateur (portail école), puis cliquez sur CONFIRMER.",
                        btn1_text="CONFIRMER CONNEXION",
                        btn1_cmd=attente_sso.set
                    )
                    attente_sso.wait()

                self.log("-> Session GlobalExam prête.")
                self.activer_menu_principal()

                while True:
                    if self.command_queue == "exit":
                        break

                    if self.command_queue == "exo":
                        self.command_queue = None
                        self.executer_mode_exo(page)

                    elif self.command_queue == "exam":
                        self.command_queue = None
                        self.executer_mode_exam(page, client_ia)

                    time.sleep(0.2)

                context.close()
        except Exception as err:
            self.set_status("ERREUR NAVIGATEUR", "#EF4444")
            self.log(f"[ERREUR] {err}")

    # --- LOGIQUE MODE EXERCICES ---
    def lancer_prochain_exo_partie_5(self, page):
        if "77001/activities" not in page.url:
            page.goto(URL_PARTIE_5)
            time.sleep(2.5)
            self.fermer_popups(page)

        btn_continuer = page.locator('button:has-text("Continuer"):visible, a:has-text("Continuer"):visible').first
        if btn_continuer.count() > 0:
            self.log("  -> Lancement d'un exercice EN COURS ('Continuer').")
            btn_continuer.scroll_into_view_if_needed(timeout=3000)
            btn_continuer.click(force=True, timeout=3000)
            time.sleep(2.5)
            self.fermer_popups(page)
            return True

        btn_lancer = page.locator('button:has-text("Lancer"):visible, a:has-text("Lancer"):visible').first
        if btn_lancer.count() > 0:
            self.log("  -> Lancement d'un exercice À FAIRE ('Lancer').")
            btn_lancer.scroll_into_view_if_needed(timeout=3000)
            btn_lancer.click(force=True, timeout=3000)
            time.sleep(2.5)
            self.fermer_popups(page)
            return True

        return False

    def executer_mode_exo(self, page):
        self.set_status("EXERCICES EN COURS", "#10B981")
        self.log("\n=== DÉMARRAGE DU MODE EXERCICES ===")

        if page.locator('button:has-text("Voir la correction"):visible').count() == 0:
            self.lancer_prochain_exo_partie_5(page)

        page_num = 1
        while not self.stop_event.is_set():
            try:
                self.fermer_popups(page)

                for btn_open in page.locator('button:has-text("Fermer la correction"):visible').all():
                    try:
                        btn_open.click(force=True, timeout=1500)
                        time.sleep(0.25)
                    except Exception:
                        pass

                nb_questions = page.locator('button:has-text("Voir la correction"):visible').count()

                if nb_questions == 0:
                    if "77001/activities" in page.url:
                        if self.lancer_prochain_exo_partie_5(page):
                            page_num = 1
                            continue
                        else:
                            self.log("[Info] Tous les exercices de la Partie 5 sont terminés.")
                            break

                    sel_suite = (
                        'button:has-text("Activité suivante"):visible, '
                        'a:has-text("Activité suivante"):visible, '
                        'button:has-text("Exercice suivant"):visible, '
                        'a:has-text("Exercice suivant"):visible, '
                        'button:has-text("Continuer"):visible, '
                        'a:has-text("Continuer"):visible, '
                        'button:has-text("Terminer"):visible'
                    )
                    btn_suite = page.locator(sel_suite).first

                    if btn_suite.count() > 0:
                        self.log(f">>> Clic sur '{btn_suite.inner_text().strip()}'...")
                        btn_suite.scroll_into_view_if_needed(timeout=3000)
                        btn_suite.click(force=True, timeout=3000)
                        page_num = 1
                        time.sleep(2.5)
                        self.fermer_popups(page)
                        continue
                    else:
                        self.log(">>> Retour à la liste de la Partie 5...")
                        self.lancer_prochain_exo_partie_5(page)
                        page_num = 1
                        continue

                self.log(f"\n--- Page {page_num} ({nb_questions} questions) ---")

                for i in range(nb_questions):
                    if self.stop_event.is_set():
                        break
                    try:
                        btn_question = page.locator('button:has-text("Voir la correction")').nth(i)
                        btn_question.scroll_into_view_if_needed(timeout=4000)
                        time.sleep(0.2)

                        btn_question.click(force=True, timeout=4000)
                        time.sleep(0.55)

                        bloc_vert = page.locator('span.bg-success-200:visible').last
                        if bloc_vert.count() == 0:
                            time.sleep(0.45)
                            bloc_vert = page.locator('span.bg-success-200:visible').last

                        if bloc_vert.count() == 0:
                            continue

                        texte_reponse = bloc_vert.locator('label span').last.inner_text().strip()

                        btn_fermer = page.locator('button:has-text("Fermer la correction"):visible').first
                        if btn_fermer.count() > 0:
                            btn_fermer.click(force=True, timeout=4000)
                            time.sleep(0.4)

                        labels_correspondants = [
                            lbl for lbl in page.locator('label:visible').all()
                            if lbl.inner_text().strip() == texte_reponse
                        ]

                        if labels_correspondants:
                            box_btn = btn_question.bounding_box()
                            cible = labels_correspondants[0]
                            if box_btn and len(labels_correspondants) > 1:
                                cible = min(
                                    labels_correspondants,
                                    key=lambda l: abs((l.bounding_box() or {"y": 0})["y"] - box_btn["y"])
                                )
                            cible.scroll_into_view_if_needed(timeout=4000)
                            cible.click(force=True, timeout=4000)
                            self.log(f"  [OK] Q{i+1} : '{texte_reponse}'")

                        time.sleep(0.25)

                    except Exception:
                        btn_f = page.locator('button:has-text("Fermer la correction"):visible').first
                        if btn_f.count() > 0:
                            try:
                                btn_f.click(force=True, timeout=1500)
                            except Exception:
                                pass
                        continue

                if self.stop_event.is_set():
                    break

                sel_val = (
                    'button:has-text("Envoyer"):visible, '
                    'button:has-text("Valider"):visible, '
                    'button:has-text("Suivant"):visible, '
                    'button:has-text("Passer"):visible'
                )
                btn_valider = page.locator(sel_val).last

                if btn_valider.count() > 0:
                    nom_btn = btn_valider.inner_text().strip()
                    btn_valider.scroll_into_view_if_needed(timeout=4000)
                    time.sleep(0.35)
                    btn_valider.click(force=True, timeout=4000)
                    self.log(f"--- Page {page_num} validée ('{nom_btn}') ---")
                    page_num += 1
                    time.sleep(2.5)

            except Exception as e:
                self.log(f"[Reprise auto] : {str(e).splitlines()[0]}")
                time.sleep(2)

        self.set_status("EXERCICES EN PAUSE", "#F59E0B")
        self.log("=== EXERCICES EN PAUSE ===")
        self.set_banner(
            "Exercices en pause. Voulez-vous continuer la série ou revenir au menu ?",
            btn1_text="OUI, CONTINUER",
            btn1_cmd=lambda: self.declencher_tache("exo"),
            btn2_text="NON (MENU)",
            btn2_cmd=self.activer_menu_principal
        )

    # --- LOGIQUE MODE EXAMEN BLANC ---
    def trouver_conteneur_question(self, radio_input):
        parent = radio_input
        for _ in range(8):
            parent = parent.locator("xpath=..")
            nb_radios = parent.locator('input[type="radio"]').count()
            if 3 <= nb_radios <= 4:
                return parent
        return None

    def executer_mode_exam(self, page, client_ia):
        self.set_status("EXAMEN BLANC IA", "#3B82F6")
        self.log("\n=== DÉMARRAGE DE L'EXAMEN BLANC IA ===")

        page_num = 1
        while not self.stop_event.is_set():
            try:
                self.fermer_popups(page)

                radios = page.locator('input[type="radio"]:visible').all()
                if not radios:
                    sel_trans = (
                        'button:has-text("Partie suivante"):visible, '
                        'button:has-text("Continuer"):visible, '
                        'button:has-text("Suivant"):visible, '
                        'button:has-text("Terminer l\'examen"):visible'
                    )
                    btn_transition = page.locator(sel_trans).first

                    if btn_transition.count() > 0:
                        nom = btn_transition.inner_text().strip()
                        self.log(f">>> Transition : clic sur '{nom}'...")
                        btn_transition.click(force=True, timeout=3000)
                        time.sleep(3)
                        if "Terminer" in nom:
                            self.log("[FIN] Examen blanc terminé !")
                            break
                        continue

                    self.log("[FIN] Examen blanc terminé (aucune question restante).")
                    break

                noms_questions = []
                blocs_questions = []
                for r in radios:
                    q_name = r.get_attribute("name")
                    if q_name and q_name not in noms_questions:
                        bloc = self.trouver_conteneur_question(r)
                        if bloc:
                            noms_questions.append(q_name)
                            blocs_questions.append(bloc)

                self.log(f"\n--- Page {page_num} ({len(blocs_questions)} questions) ---")

                btn_script = page.locator('button:has-text("Transcription"):visible, button:has-text("Script"):visible').first
                if btn_script.count() > 0:
                    try:
                        btn_script.click(force=True, timeout=1500)
                        time.sleep(0.6)
                    except Exception:
                        pass

                texte_complet = page.evaluate("""() => {
                    const main = document.querySelector('main') || document.body;
                    return main.innerText + "\\n--- CONTENU COMPLET ---\\n" + main.textContent;
                }""")

                capture_bytes = None
                has_image = page.evaluate("""() => {
                    const imgs = Array.from(document.querySelectorAll('main img'));
                    return imgs.some(img => img.width > 120 && img.height > 120);
                }""")

                if has_image:
                    try:
                        capture_bytes = page.screenshot(type="jpeg", quality=80)
                        self.log("  -> Photo détectée (Partie 1) : analyse visuelle activée.")
                    except Exception:
                        pass

                questions_data = []
                for idx, bloc in enumerate(blocs_questions):
                    enonce = bloc.inner_text().strip()
                    labels = bloc.locator('label:visible').all()
                    options = [{"index": i, "texte": lbl.inner_text().strip()} for i, lbl in enumerate(labels)]
                    questions_data.append({
                        "numero_question": idx + 1,
                        "enonce": enonce,
                        "options": options
                    })

                self.log("  -> Analyse approfondie par l'IA en cours...")
                prompt = f"""
Tu es le meilleur spécialiste mondial du test TOEIC (score garanti 990/990).
Résous les questions suivantes avec une précision maximale.

--- CONTENU TEXTUEL DE LA PAGE ---
{texte_complet[:35000]}
--- FIN DU CONTENU ---

--- QUESTIONS À RÉSOUDRE ---
{json.dumps(questions_data, ensure_ascii=False, indent=2)}

RÈGLES DE RÉSOLUTION :
1. READING (Parties 5, 6, 7) : Lis tous les documents fournis, vérifie la grammaire exacte, le vocabulaire et croise les informations entre les textes.
2. LISTENING PARTIE 1 (Photo jointe) : Analyse la capture d'écran de la photo et choisis la description exacte de la scène.
3. LISTENING PARTIE 2 (Options uniquement A, B, C, D sans texte) : La Partie 2 n'a que 3 choix (A, B, C). Élimine D (index 3) et privilégie B ou C selon les statistiques ETS.
4. LISTENING PARTIES 3 & 4 (Options avec texte sans audio) : Reconstitue la logique chronologique du dialogue d'entreprise à partir des 3 questions réunies et élimine les distracteurs extrêmes.

Dans `index_choix`, donne l'entier exact (0, 1, 2 ou 3).
"""
                contenu_envoi = [prompt]
                if capture_bytes:
                    contenu_envoi.append(types.Part.from_bytes(data=capture_bytes, mime_type="image/jpeg"))

                reponses_ia = []
                modeles_fallback = [
                    "gemini-3.5-flash-lite",
                    "gemini-2.5-flash-lite",
                    "gemini-3.5-flash",
                    "gemini-2.5-pro"
                ]
                for nom_modele in modeles_fallback:
                    try:
                        response = client_ia.models.generate_content(
                            model=nom_modele,
                            contents=contenu_envoi,
                            config={
                                "response_mime_type": "application/json",
                                "response_schema": ReponsesPage,
                                "temperature": 0.15,
                            },
                        )
                        reponses_ia = json.loads(response.text).get("reponses", [])
                        break
                    except Exception as e:
                        err_str = str(e)
                        if any(code in err_str for code in ["429", "RESOURCE_EXHAUSTED", "404", "NOT_FOUND"]):
                            self.log(f"  [Quota/Indispo] {nom_modele} épuisé, bascule sur le modèle suivant...")
                            continue
                        raise e

                if not reponses_ia:
                    self.log("[!] Tous les quotas gratuits de cette clé API sont épuisés pour aujourd'hui.")
                    self.log("    -> Utilisez une nouvelle clé API via 'NON, MODIFIER' au démarrage.")
                    break

                lettres = ["A", "B", "C", "D"]
                for rep in reponses_ia:
                    if self.stop_event.is_set():
                        break
                    num = rep["numero_question"] - 1
                    idx_choix = rep["index_choix"]
                    if 0 <= num < len(blocs_questions):
                        bloc = blocs_questions[num]
                        labels = bloc.locator('label:visible').all()
                        if 0 <= idx_choix < len(labels):
                            cible = labels[idx_choix]
                            cible.scroll_into_view_if_needed(timeout=3000)
                            cible.click(force=True, timeout=3000)
                            lettre = lettres[idx_choix] if idx_choix < 4 else str(idx_choix)
                            self.log(f"  [OK] Q{num+1} -> {lettre} ('{cible.inner_text().strip()}')")
                    time.sleep(0.25)

                if self.stop_event.is_set():
                    break

                sel_val_ex = (
                    'button:has-text("Envoyer"):visible, '
                    'button:has-text("Valider"):visible, '
                    'button:has-text("Suivant"):visible, '
                    'button:has-text("Passer"):visible'
                )
                btn_valider = page.locator(sel_val_ex).last

                if btn_valider.count() > 0:
                    nom_btn = btn_valider.inner_text().strip()
                    btn_valider.scroll_into_view_if_needed(timeout=3000)
                    time.sleep(0.4)
                    btn_valider.click(force=True, timeout=3000)
                    self.log(f"--- Page {page_num} validée ('{nom_btn}') ---")
                    page_num += 1
                    time.sleep(2.5)
                else:
                    break

            except Exception as e:
                self.log(f"[Reprise auto] : {str(e).splitlines()[0]}")
                time.sleep(2)

        self.log("=== EXAMEN BLANC TERMINÉ ===")
        self.activer_menu_principal()


if __name__ == "__main__":
    app = GlobalExamApp()
    app.mainloop()