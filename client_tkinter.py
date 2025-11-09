# client_tkinter.py
import tkinter as tk
from tkinter import scrolledtext, messagebox
import requests
from config import SERVER_URL
from fpdf import FPDF
import os
from datetime import datetime


class TextAnalyzerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🔍 Client - Analyseur de Texte")
        self.root.geometry("700x650")
        self.root.configure(bg="#f0f0f0")

        tk.Label(root, text="Entrez votre texte :", bg="#f0f0f0", font=("Arial", 12)).pack(pady=5)

        self.text_area = scrolledtext.ScrolledText(root, wrap=tk.WORD, width=80, height=12, font=("Arial", 11))
        self.text_area.pack(padx=20, pady=5)

        # Boutons
        button_frame = tk.Frame(root, bg="#f0f0f0")
        button_frame.pack(pady=10)

        tk.Button(button_frame, text="🔍 Analyser", command=self.analyze_text, bg="#4CAF50", fg="white", font=("Arial", 12)).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="📥 Exporter en PDF", command=self.export_to_pdf, bg="#2196F3", fg="white", font=("Arial", 12)).pack(side=tk.LEFT, padx=5)

        tk.Label(root, text="Résultats :", bg="#f0f0f0", font=("Arial", 12)).pack(pady=5)

        self.result_area = scrolledtext.ScrolledText(root, wrap=tk.WORD, width=80, height=15, font=("Arial", 10))
        self.result_area.pack(padx=20, pady=5)
        self.result_area.config(state=tk.DISABLED)

    def export_to_pdf(self):
        if not hasattr(self, '_last_data') or not self._last_data:
            messagebox.showwarning("Attention", "Aucun résultat à exporter.")
            return

        data = self._last_data
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.set_font("Arial", size=12)

        # Titre
        pdf.set_font("Arial", 'B', 16)
        pdf.cell(0, 10, "Rapport d'analyse grammaticale", ln=True, align='C')
        pdf.ln(10)

        # Résumé
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(0, 10, "Résumé :", ln=True)
        pdf.set_font("Arial", size=12)
        summary = data["summary"]
        pdf.cell(0, 10, f"- Mots : {summary['word_count']}", ln=True)
        pdf.cell(0, 10, f"- Erreurs détectées : {summary['error_count']}", ln=True)
        pdf.ln(10)

        # Corrections
        if data["corrections"]:
            pdf.set_font("Arial", 'B', 12)
            pdf.cell(0, 10, "Corrections suggérées :", ln=True)
            pdf.set_font("Arial", size=12)
            for i, corr in enumerate(data["corrections"], 1):
                pdf.multi_cell(0, 10, f"{i}. {corr['message']}")
                sugg = ", ".join(corr["suggestions"]) if corr["suggestions"] else "Aucune suggestion"
                pdf.set_text_color(0, 100, 0)  # Vert foncé
                pdf.cell(0, 10, f"   → Suggestions : {sugg}", ln=True)
                pdf.set_text_color(0, 0, 0)
                pdf.ln(2)
        else:
            pdf.cell(0, 10, "✅ Aucune erreur détectée.", ln=True)

        # Sauvegarder
        filename = f"analyse_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        try:
            pdf.output(filename)
            messagebox.showinfo("PDF Exporté", f"Rapport sauvegardé sous :\n{os.path.abspath(filename)}")
        except Exception as e:
            messagebox.showerror("Erreur PDF", f"Impossible de créer le PDF :\n{str(e)}")

    def analyze_text(self):
        text = self.text_area.get("1.0", tk.END).strip()
        if not text:
            messagebox.showwarning("Attention", "Le texte est vide.")
            return

        try:
            response = requests.post(f"{SERVER_URL}/analyze", json={"text": text}, timeout=15)
            if response.status_code == 200:
                data = response.json()
                self.display_results(data)
            else:
                error = response.json().get("error", "Erreur inconnue")
                self.show_error(f"Erreur ({response.status_code}) : {error}")
        except requests.exceptions.ConnectionError:
            self.show_error("❌ Impossible de contacter le serveur. Vérifiez qu'il est lancé.")
        except Exception as e:
            self.show_error(f"❌ Erreur : {str(e)}")

    def display_results(self, data):
        self._last_data = data  # Stocke les données pour l'export PDF
        self.result_area.config(state=tk.NORMAL)
        self.result_area.delete("1.0", tk.END)

        summary = data["summary"]
        self.result_area.insert(tk.END, f"✅ Résumé : {summary['word_count']} mots, {summary['error_count']} erreur(s)\n\n")

        if not data["corrections"]:
            self.result_area.insert(tk.END, "Bravo ! Aucune erreur détectée.\n")
        else:
            for i, corr in enumerate(data["corrections"], 1):
                self.result_area.insert(tk.END, f"{i}. {corr['message']}\n")
                sugg = ", ".join(corr["suggestions"]) if corr["suggestions"] else "Aucune suggestion"
                self.result_area.insert(tk.END, f"   → Suggestions : {sugg}\n\n")

        self.result_area.config(state=tk.DISABLED)

    def show_error(self, msg):
        self.result_area.config(state=tk.NORMAL)
        self.result_area.delete("1.0", tk.END)
        self.result_area.insert(tk.END, msg)
        self.result_area.config(state=tk.DISABLED)


if __name__ == "__main__":
    root = tk.Tk()
    app = TextAnalyzerApp(root)
    root.mainloop()