import requests
import json
import os
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

queries = [
    "Generate audio on supervised learning",
    "Generate infographic for Machine Learning & AI",
    "Generate slides for Machine Learning & AI",
    "Generate quiz for Machine Learning & AI",
    "What is machine learning?",
    "help"
]

for q in queries:
    try:
        res = requests.post(
            "http://127.0.0.1:8000/api/whatsapp/simulate",
            json={"message": q, "phone": "918688010511", "name": "Tester"},
            timeout=10
        )
        data = res.json()
        print(f"==================================================")
        print(f"QUERY: {q}")
        print(f"SUCCESS: {data.get('success')}")
        print(f"REPLY: {data.get('reply_text', '')[:100]}...")
        art = data.get('artifact_file')
        if art:
            path_exists = os.path.exists(art.get('file_path', ''))
            size = os.path.getsize(art.get('file_path', '')) if path_exists else 0
            print(f"ARTIFACT: {art.get('file_name')} | Type: {art.get('media_type')} | Path exists: {path_exists} ({size} bytes)")
        else:
            print(f"ARTIFACT: None")
    except Exception as e:
        print(f"ERROR for {q}: {e}")
