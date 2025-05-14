import requests


# python3 -m venv venv
# source venv/bin/activate
# pip install requests
# python keycloak_full_setup.py

KEYCLOAK_URL = "http://127.0.0.1:35497"
REALM = "edu-realm"
ADMIN_USER = "admin"
ADMIN_PASS = "admin"
CLIENT_ID = "fastapi-client"
CLIENT_REDIRECT_URI = "http://localhost:8000/docs/oauth2-redirect"
CLIENT_WEB_ORIGIN = "http://localhost:8000"

USERS = [
    {"username": "teacher", "password": "123321", "email": "teacher@example.com", "role": "professor"},
    {"username": "student", "password": "123456", "email": "student@example.com", "role": "student"},
]

def get_token():
    url = f"{KEYCLOAK_URL}/realms/master/protocol/openid-connect/token"
    data = {
        "grant_type": "password",
        "client_id": "admin-cli",
        "username": ADMIN_USER,
        "password": ADMIN_PASS,
    }
    return requests.post(url, data=data).json()["access_token"]

def create_realm(token):
    url = f"{KEYCLOAK_URL}/admin/realms"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    data = {"realm": REALM, "enabled": True}
    requests.post(url, json=data, headers=headers)

def create_client(token):
    url = f"{KEYCLOAK_URL}/admin/realms/{REALM}/clients"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    data = {
        "clientId": CLIENT_ID,
        "enabled": True,
        "protocol": "openid-connect",
        "publicClient": False,
        "redirectUris": [CLIENT_REDIRECT_URI],
        "webOrigins": [CLIENT_WEB_ORIGIN],
        "standardFlowEnabled": True,
        "directAccessGrantsEnabled": True,
    }
    requests.post(url, json=data, headers=headers)

def create_role(token, role_name):
    url = f"{KEYCLOAK_URL}/admin/realms/{REALM}/roles"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    requests.post(url, json={"name": role_name}, headers=headers)

def get_role(token, role_name):
    url = f"{KEYCLOAK_URL}/admin/realms/{REALM}/roles/{role_name}"
    headers = {"Authorization": f"Bearer {token}"}
    return requests.get(url, headers=headers).json()

def get_client_id(token):
    url = f"{KEYCLOAK_URL}/admin/realms/{REALM}/clients"
    headers = {"Authorization": f"Bearer {token}"}
    clients = requests.get(url, headers=headers).json()
    return next((client["id"] for client in clients if client["clientId"] == CLIENT_ID), None)

def get_client_secret(token, client_id):
    url = f"{KEYCLOAK_URL}/admin/realms/{REALM}/clients/{client_id}/client-secret"
    headers = {"Authorization": f"Bearer {token}"}
    return requests.get(url, headers=headers).json().get("value")

def create_user(token, username, password, email):
    url = f"{KEYCLOAK_URL}/admin/realms/{REALM}/users"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    data = {
        "username": username,
        "enabled": True,
        "email": email,
        "credentials": [{
            "type": "password",
            "value": password,
            "temporary": False
        }]
    }
    requests.post(url, json=data, headers=headers)

def get_user_id(token, username):
    url = f"{KEYCLOAK_URL}/admin/realms/{REALM}/users"
    headers = {"Authorization": f"Bearer {token}"}
    users = requests.get(url, headers=headers).json()
    return next((u["id"] for u in users if u["username"] == username), None)

def assign_role_to_user(token, user_id, role):
    url = f"{KEYCLOAK_URL}/admin/realms/{REALM}/users/{user_id}/role-mappings/realm"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    role_obj = get_role(token, role)
    requests.post(url, json=[role_obj], headers=headers)

if __name__ == "__main__":
    token = get_token()
    create_realm(token)
    create_client(token)
    create_role(token, "professor")
    create_role(token, "student")

    for user in USERS:
        create_user(token, user["username"], user["password"], user["email"])
        user_id = get_user_id(token, user["username"])
        assign_role_to_user(token, user_id, user["role"])

    client_id = get_client_id(token)
    secret = get_client_secret(token, client_id)
    print(f"✅ Client secret: {secret}")
