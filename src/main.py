from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2AuthorizationCodeBearer
from fastapi.openapi.utils import get_openapi
from fastapi.middleware.cors import CORSMiddleware
from jose import jwt
import requests
from jose.utils import base64url_decode
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.backends import default_backend

KEYCLOAK_URL = "http://127.0.0.1:34345/realms/edu-realm"
CLIENT_ID = "fastapi-client"

app = FastAPI(
    title="FastAPI + Keycloak Roles hamza",
    description="OAuth2 AuthorizationCode Flow using Keycloak",
    version="1.0.0",
)

# ✅ CORS middleware to allow React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ OAuth2 flow
oauth2_scheme = OAuth2AuthorizationCodeBearer(
    authorizationUrl=f"{KEYCLOAK_URL}/protocol/openid-connect/auth",
    tokenUrl=f"{KEYCLOAK_URL}/protocol/openid-connect/token"
)

# ✅ OpenAPI security schema config
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )

    openapi_schema["components"]["securitySchemes"] = {
        "OAuth2": {
            "type": "oauth2",
            "flows": {
                "authorizationCode": {
                    "authorizationUrl": f"{KEYCLOAK_URL}/protocol/openid-connect/auth",
                    "tokenUrl": f"{KEYCLOAK_URL}/protocol/openid-connect/token",
                    "scopes": {}
                }
            }
        }
    }

    for path in openapi_schema["paths"].values():
        for method in path.values():
            method["security"] = [{"OAuth2": []}]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

# ✅ Construct RSA public key from JWK
def construct_rsa_key(jwk_data):
    exponent = int.from_bytes(base64url_decode(jwk_data['e']), 'big')
    modulus = int.from_bytes(base64url_decode(jwk_data['n']), 'big')
    public_key = rsa.RSAPublicNumbers(exponent, modulus).public_key(default_backend())
    return public_key

# ✅ Token decoder
def decode_token(token: str):
    try:
        jwks_url = f"{KEYCLOAK_URL}/protocol/openid-connect/certs"
        jwks = requests.get(jwks_url).json()
        unverified_header = jwt.get_unverified_header(token)
        for key in jwks["keys"]:
            if key["kid"] == unverified_header["kid"]:
                rsa_key = construct_rsa_key(key)
                return jwt.decode(
                    token,
                    rsa_key,
                    algorithms=["RS256"],
                    audience=CLIENT_ID,
                    issuer=KEYCLOAK_URL
                )
        raise HTTPException(status_code=401, detail="Invalid token signature")
    except Exception as e:
        print("❌ Token decode error:", e)
        raise HTTPException(status_code=500, detail="Internal error")

# ✅ Role checker
def require_role(required_role: str):
    def role_checker(token: str = Depends(oauth2_scheme)):
        try:
            decoded = decode_token(token)
            roles = decoded.get("realm_access", {}).get("roles", [])
            print(f"🧾 Roles from token: {roles}")
            print(f"🎯 Required role: {required_role}")
            if required_role not in roles:
                raise HTTPException(status_code=403, detail="Access forbidden: insufficient role")
            return decoded
        except Exception as e:
            print("❌ Error in role_checker:", str(e))
            raise HTTPException(status_code=500, detail="Internal Server Error")
    return role_checker

# ✅ Public route
@app.get("/")
def public():
    return {"message": "Public access"}

# ✅ Any authenticated user
@app.get("/protected")
def protected(token_data=Depends(decode_token)):
    return {"message": "Authenticated", "user": token_data["preferred_username"]}


# ✅ Professor only
@app.get("/prof-only")
def prof_only(user=Depends(require_role("professor"))):
    return {"message": "Welcome, Professor!", "user": user["preferred_username"]}

# ✅ Student only
@app.get("/student-only")
def student_only(user=Depends(require_role("student"))):
    return {"message": "Welcome, Student!", "user": user["preferred_username"]}
