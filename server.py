# -*- coding: utf-8 -*-
"""
Serveur InstaGrowth AgentSkill - Backend IA Instagram avec Authentification & Gestion de Comptes (Payload JWT)
Port: 8082
"""
import http.server
import socketserver
import os
import sys
import json
import urllib.request
import urllib.parse
import itertools

sys.stdout.reconfigure(encoding='utf-8')

PORT = 8082
DIRECTORY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIRECTORY)

from auth_engine import AuthEngine, handle_auth_routes, get_authenticated_user

auth_engine = AuthEngine(os.path.join(DIRECTORY, "accounts.db"))

GEMINI_KEYS = [
    "AQ.Ab8RN6KlJXPmg_2BfCfDwFyfOxIcp_gomojdrtMm3o44GK27_g",
    "AQ.Ab8RN6LGHulf17zwOVx7FATaQI6uH3KaAUFc2SiVZIKoQ8u37w"
]
KEY_CYCLE = itertools.cycle(GEMINI_KEYS)

def call_gemini(prompt):
    models = ['gemini-3.5-flash-lite', 'gemini-flash-lite-latest', 'gemini-3.1-flash-lite']
    for _ in range(len(GEMINI_KEYS)):
        api_key = next(KEY_CYCLE)
        for model in models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.3, "maxOutputTokens": 1000}
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode('utf-8'),
                headers={'Content-Type': 'application/json', 'x-goog-api-key': api_key}
            )
            try:
                with urllib.request.urlopen(req, timeout=8) as resp:
                    data = json.loads(resp.read().decode('utf-8'))
                    return data['candidates'][0]['content']['parts'][0]['text'].strip()
            except Exception:
                continue
    return None

class InstaHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "healthy", "service": "InstaGrowth_AgentSkill", "port": PORT, "auth": "enabled"}).encode("utf-8"))
            return
        
        if parsed.path == "/api/auth/me":
            ok, user_payload = get_authenticated_user(self, auth_engine)
            if not ok:
                self.send_response(401)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": user_payload}).encode("utf-8"))
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "user": user_payload}).encode("utf-8"))
            return

        return super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8') if content_length > 0 else "{}"
        try:
            data = json.loads(body)
        except Exception:
            data = {}

        # 1. Routes Auth
        if handle_auth_routes(self, parsed, data, auth_engine):
            return

        # 2. Execution de skill IA
        if parsed.path == '/api/skill':
            auth_header = self.headers.get("Authorization", "")
            user_info = None
            if "Bearer " in auth_header:
                ok, user_payload = get_authenticated_user(self, auth_engine)
                if ok:
                    user_info = user_payload
                    auth_engine.deduct_credits(user_payload["sub"], amount=1)

            skill = data.get('skill', 'canva')
            user_input = data.get('input', 'IA')

            prompt = (
                f"Tu es l'expert d'InstaGrowth AgentSkill (methode Damien MAPT).\n"
                f"Competence demandee : {skill}\nEntree utilisateur : {user_input}\n"
                f"Genere une reponse ultra-pertinente, actionnable, sans blabla, directement exploitable pour Instagram."
            )

            result = call_gemini(prompt)
            if not result:
                result = f"Generation prete pour la competence {skill} : {user_input}."

            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(json.dumps({
                'result': result,
                'user_authenticated': user_info is not None,
                'user_tier': user_info['tier'] if user_info else 'guest'
            }, ensure_ascii=False).encode('utf-8'))
            return

        self.send_response(404)
        self.end_headers()

class ThreadedServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True

if __name__ == '__main__':
    with ThreadedServer(("", PORT), InstaHandler) as httpd:
        print(f"InstaGrowth AgentSkill avec Auth demarre sur http://localhost:{PORT}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            httpd.server_close()
