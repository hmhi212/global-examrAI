<div align="center">

# ⚡ GLOBALEXAM STUDIO

**Assistant de bureau Windows moderne pour l'entraînement automatisé et la résolution IA d'examens blancs sur GlobalExam (TOEIC).**

[![Windows](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-0078D6?style=for-the-badge&logo=windows&logoColor=white)](../../releases)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Gemini AI](https://img.shields.io/badge/AI-Google%20Gemini-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://aistudio.google.com/)

[Télécharger l'exécutable (.exe)](../../releases) • [Installation](#-installation-rapide-windows) • [Fonctionnalités](#-fonctionnalités-principales) • [Confidentialité](#-sécurité--confidentialité)

</div>

---

## 🎯 Présentation

**GlobalExam Studio** est une application de bureau autonome dotée d'une interface sombre minimaliste (*Dark Mode*). Elle permet d'automatiser les séries d'exercices d'entraînement en continu et d'assister la résolution d'examens blancs grâce à l'analyse contextuelle et visuelle propulsée par **Google Gemini**.

---

## ✨ Fonctionnalités Principales

- **🖥️ Interface Graphique Moderne :** Conception épurée en mode sombre avec journal d'activité en temps réel, badge de statut et commandes de contrôle directes (**Pause**, **Reprise**, **Menu**, **Exit**).
- **🔐 Gestion Intelligente des Identifiants :** Saisie masquée et sauvegarde locale lors du premier lancement, avec confirmation rapide (*« Garder les mêmes identifiants ? »*) aux démarrages suivants.
- **🚀 Démarrage Instantané :** Utilise directement **Google Chrome** ou **Microsoft Edge** déjà présent sur votre PC sans téléchargement lourd supplémentaire.
- **▶ Mode Exercices en Continu :** Détecte et enchaîne automatiquement les exercices en cours ou à faire, valide les réponses et gère les écrans intermédiaires avec mise en pause à tout moment.
- **✦ Mode Examen Blanc IA :**
  - **Reading (Parties 5, 6, 7) :** Extraction intégrale des documents, tableaux et textes défilants pour une analyse grammaticale et sémantique complète.
  - **Listening (Partie 1) :** Capture visuelle automatique des photographies analysée par Gemini Vision.
  - **Gestion Multi-Quotas :** Bascule automatique entre plusieurs modèles Gemini (`Flash-Lite`, `Flash`, `Pro`) pour maximiser la disponibilité sur le niveau gratuit.

---

## 📥 Installation Rapide (Windows)

Aucune installation de Python n'est requise pour utiliser l'application compilée :

1. Rendez-vous dans l'onglet **[Releases](../../releases)** à droite de cette page et téléchargez **`GlobalExam_Studio.exe`**.
2. Placez le fichier dans un dossier dédié (par exemple sur votre Bureau) et double-cliquez dessus.
   > **Note Windows SmartScreen :** L'application n'étant pas signée numériquement, Windows peut afficher un écran de protection. Cliquez sur **« Informations complémentaires »** puis sur **« Exécuter quand même »**.
3. Renseignez vos identifiants **GlobalExam** ainsi que votre **clé API Google Gemini** (gratuite sur [Google AI Studio](https://aistudio.google.com/)).
4. Cliquez sur **Enregistrer & Ouvrir GlobalExam**, puis sélectionnez le mode souhaité depuis le tableau de bord.

---

## 🛠️ Utilisation depuis le Code Source (Développeurs)

Si vous souhaitez exécuter ou recompiler le projet vous-même :

```bash
# 1. Cloner le dépôt
git clone [https://github.com/hmhi212/VOTRE-DEPOT.git](https://github.com/hmhi212/VOTRE-DEPOT.git)
cd VOTRE-DEPOT

# 2. Installer les dépendances
pip install customtkinter playwright google-genai pydantic pyinstaller

# 3. Lancer l'application en Python
python globalexam_bot.py
