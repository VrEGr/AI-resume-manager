import requests

API_KEY = "sk-aiai-WtCyXpWL1M9sKO-sBxQ8JSqNP5171oUGjsnPyGmWlTg"
BASE_URL = "https://api.aiai.by/v1"

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

response = requests.get(f"{BASE_URL}/models", headers=headers)
print(f"Status: {response.status_code}")
print(f"Response: {response.text}")

if response.status_code == 200:
    models = response.json().get("data", [])
    print(f"\nДоступно моделей: {len(models)}")
    for m in models:
        print(f"  - {m.get('id')}")