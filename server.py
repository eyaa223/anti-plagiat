# server.py
import os
import logging
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string
import requests
from config import MAX_TEXT_LENGTH, LOG_FILE

os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

app = Flask(__name__)
LT_API_URL = "https://languagetool.org/api/v2/check"

def validate_text(text):
    if not text or not text.strip():
        return False, "Le texte ne peut pas être vide."
    if len(text) > MAX_TEXT_LENGTH:
        return False, f"Le texte dépasse la limite ({MAX_TEXT_LENGTH} caractères)."
    return True, ""

def log_request(text):
    preview = text[:50].replace('\n', ' ')
    logging.info(f"{request.remote_addr} | \"{preview}...\"")

@app.route('/')
def home():
    return render_template_string('''
    <!DOCTYPE html>
    <html lang="fr">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>✨ Correcteur Grammatical Intelligent</title>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
        <style>
            :root {
                --primary: #4361ee;
                --success: #06d6a0;
                --warning: #ffd166;
                --error: #ef476f;
                --bg: #f8f9fa;
                --card: #ffffff;
                --text: #212529;
            }
            * { box-sizing: border-box; }
            body {
                font-family: 'Segoe UI', system-ui, sans-serif;
                background-color: var(--bg);
                color: var(--text);
                line-height: 1.6;
                padding: 0;
                margin: 0;
            }
            .container {
                max-width: 900px;
                margin: 0 auto;
                padding: 20px;
            }
            header {
                text-align: center;
                margin-bottom: 30px;
                padding: 20px 0;
            }
            h1 {
                font-weight: 700;
                font-size: 2.2rem;
                color: var(--primary);
                margin: 0;
            }
            .subtitle {
                color: #6c757d;
                margin-top: 8px;
            }
            .card {
                background: var(--card);
                border-radius: 12px;
                box-shadow: 0 4px 12px rgba(0,0,0,0.08);
                padding: 25px;
                margin-bottom: 25px;
            }
            textarea {
                width: 100%;
                min-height: 150px;
                padding: 14px;
                border: 2px solid #e9ecef;
                border-radius: 10px;
                font-size: 16px;
                font-family: inherit;
                resize: vertical;
                transition: border-color 0.2s;
            }
            textarea:focus {
                outline: none;
                border-color: var(--primary);
                box-shadow: 0 0 0 3px rgba(67, 97, 238, 0.2);
            }
            .controls {
                display: flex;
                gap: 12px;
                flex-wrap: wrap;
                margin-top: 15px;
            }
            .btn {
                padding: 12px 24px;
                border: none;
                border-radius: 8px;
                font-size: 16px;
                font-weight: 600;
                cursor: pointer;
                display: flex;
                align-items: center;
                gap: 8px;
                transition: all 0.2s;
            }
            .btn-primary { background: var(--primary); color: white; }
            .btn-primary:hover { background: #3a56e4; }
            .btn-secondary { background: #6c757d; color: white; }
            .btn-secondary:hover { background: #5a6268; }
            .btn-success { background: var(--success); color: #000; }
            .btn-success:hover { background: #05c793; }
            #char-count {
                text-align: right;
                font-size: 14px;
                color: #6c757d;
                margin-top: 8px;
            }
            #result {
                display: none;
            }
            .result-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 15px;
            }
            .summary-box {
                background: #eef7ff;
                padding: 14px;
                border-radius: 10px;
                margin-bottom: 20px;
                border-left: 4px solid var(--primary);
            }
            .corrected-text {
                background: #f0fff4;
                padding: 16px;
                border-radius: 10px;
                margin: 20px 0;
                position: relative;
            }
            .copy-btn {
                position: absolute;
                top: 10px;
                right: 10px;
                background: var(--success);
                color: #000;
                border: none;
                width: 36px;
                height: 36px;
                border-radius: 8px;
                cursor: pointer;
                display: flex;
                align-items: center;
                justify-content: center;
            }
            .correction-item {
                background: #fff8e1;
                padding: 14px;
                border-radius: 10px;
                margin: 12px 0;
                border-left: 4px solid var(--warning);
            }
            .loading {
                text-align: center;
                color: var(--primary);
                padding: 20px;
            }
            .notification {
                position: fixed;
                top: 20px;
                right: 20px;
                background: var(--success);
                color: #000;
                padding: 12px 20px;
                border-radius: 8px;
                box-shadow: 0 4px 12px rgba(0,0,0,0.15);
                z-index: 1000;
                display: none;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <header>
                <h1><i class="fas fa-spell-check"></i> Correcteur Grammatical Intelligent</h1>
                <p class="subtitle">Corrigez vos fautes de français en un clic</p>
            </header>

            <div class="card">
                <textarea id="text" placeholder="Collez ou tapez votre texte ici..."></textarea>
                <div id="char-count">0 / {{ max_length }}</div>
                <div class="controls">
                    <button class="btn btn-primary" onclick="analyze()">
                        <i class="fas fa-check-circle"></i> Analyser
                    </button>
                    <button class="btn btn-secondary" onclick="clearAll()">
                        <i class="fas fa-trash"></i> Tout effacer
                    </button>
                </div>
            </div>

            <div id="result" class="card">
                <div class="result-header">
                    <h2><i class="fas fa-file-alt"></i> Résultats</h2>
                </div>
                <div class="summary-box" id="summary"></div>
                <div class="corrected-text">
                    <strong>Texte corrigé :</strong>
                    <div id="corrected-output" style="margin-top: 10px; white-space: pre-wrap;"></div>
                    <button class="copy-btn" onclick="copyCorrected()" title="Copier">
                        <i class="fas fa-copy"></i>
                    </button>
                </div>
                <div id="corrections-list"></div>
            </div>

            <div class="notification" id="notification">
                <i class="fas fa-check"></i> Texte copié dans le presse-papiers !
            </div>
        </div>

        <script>
            const textarea = document.getElementById('text');
            const charCount = document.getElementById('char-count');
            const resultDiv = document.getElementById('result');
            const notification = document.getElementById('notification');
            const maxLength = {{ max_length }};

            textarea.addEventListener('input', () => {
                const len = textarea.value.length;
                charCount.textContent = `${len} / ${maxLength}`;
                charCount.style.color = len > maxLength ? '#ef476f' : '#6c757d';
            });

            function clearAll() {
                textarea.value = '';
                charCount.textContent = '0 / ' + maxLength;
                resultDiv.style.display = 'none';
            }

            function applyCorrections(original, corrections) {
                let corrected = original;
                // Trier les corrections par offset décroissant pour ne pas décaler les positions
                corrections.sort((a, b) => b.offset - a.offset);
                for (const corr of corrections) {
                    if (corr.suggestions.length > 0) {
                        const replacement = corr.suggestions[0];
                        corrected = corrected.substring(0, corr.offset) + replacement + corrected.substring(corr.offset + corr.length);
                    }
                }
                return corrected;
            }

            async function analyze() {
                const text = textarea.value;
                if (!text.trim()) {
                    alert("Veuillez entrer un texte.");
                    return;
                }
                if (text.length > maxLength) {
                    alert("Le texte est trop long !");
                    return;
                }

                resultDiv.style.display = 'block';
                document.getElementById('summary').innerHTML = '<div class="loading">⏳ Correction en cours...</div>';
                document.getElementById('corrections-list').innerHTML = '';

                try {
                    const res = await fetch('/analyze', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ text: text })
                    });

                    const data = await res.json();
                    if (!res.ok) throw new Error(data.error || 'Erreur inconnue');

                    // Résumé
                    const summary = data.summary;
                    document.getElementById('summary').innerHTML = 
                        `<strong>📝 Résumé :</strong> ${summary.word_count} mots, ${summary.error_count} erreur(s) corrigée(s).`;

                    // Texte corrigé
                    const correctedText = applyCorrections(data.original_text, data.corrections);
                    document.getElementById('corrected-output').textContent = correctedText;

                    // Liste des corrections
                    const correctionsList = document.getElementById('corrections-list');
                    if (data.corrections.length === 0) {
                        correctionsList.innerHTML = '<p>✅ Aucune erreur détectée !</p>';
                    } else {
                        let html = '<h3><i class="fas fa-exclamation-triangle"></i> Détails des corrections :</h3>';
                        data.corrections.forEach(c => {
                            const context = data.original_text.substring(
                                Math.max(0, c.offset - 20),
                                Math.min(data.original_text.length, c.offset + c.length + 20)
                            );
                            const sugg = c.suggestions.length ? c.suggestions.join(', ') : '—';
                            html += `
                                <div class="correction-item">
                                    <strong>Contexte :</strong> «${context}»<br>
                                    <strong>Erreur :</strong> ${c.message}<br>
                                    <strong>Suggestions :</strong> ${sugg}
                                </div>
                            `;
                        });
                        correctionsList.innerHTML = html;
                    }

                } catch (e) {
                    document.getElementById('summary').innerHTML = 
                        `<div class="error" style="color:#ef476f;">❌ ${e.message}</div>`;
                    document.getElementById('corrections-list').innerHTML = '';
                }
            }

            function copyCorrected() {
                const text = document.getElementById('corrected-output').textContent;
                navigator.clipboard.writeText(text).then(() => {
                    notification.style.display = 'block';
                    setTimeout(() => { notification.style.display = 'none'; }, 2000);
                }).catch(err => {
                    alert('Impossible de copier : ' + err);
                });
            }
        </script>
    </body>
    </html>
    ''', max_length=MAX_TEXT_LENGTH)

@app.route('/analyze', methods=['POST'])
def analyze():
    data = request.get_json()
    if not data or 'text' not in data:
        return jsonify({"error": "Champ 'text' manquant"}), 400

    text = data['text']
    valid, msg = validate_text(text)
    if not valid:
        return jsonify({"error": msg}), 400

    log_request(text)

    try:
        headers = {'User-Agent': 'TextAnalyzer/1.0'}
        response = requests.post(LT_API_URL, data={'text': text, 'language': 'fr'}, headers=headers, timeout=15)

        if response.status_code != 200:
            return jsonify({"error": "Erreur LanguageTool"}), 500

        lt_data = response.json()
        corrections = []
        for match in lt_data.get('matches', []):
            corrections.append({
                "message": match.get('message', ''),
                "offset": match.get('offset', 0),
                "length": match.get('length', 0),
                "suggestions": [r.get('value') for r in match.get('replacements', [])][:3] or []
            })

        return jsonify({
            "original_text": text,
            "corrections": corrections,
            "summary": {
                "word_count": len(text.split()),
                "error_count": len(corrections),
                "language": "fr"
            }
        })

    except Exception as e:
        return jsonify({"error": "Erreur serveur"}), 500

@app.route('/status')
def status():
    return jsonify({"status": "✅ Serveur actif", "max_length": MAX_TEXT_LENGTH})

if __name__ == '__main__':
    print("✨ Serveur lancé → http://localhost:5000")
    app.run(host='127.0.0.1', port=5000, debug=True)