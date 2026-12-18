# FastAPI + Keycloak Role-Based Access Control

A FastAPI backend secured with Keycloak using the OAuth2 Authorization Code flow. Access to endpoints is controlled by Keycloak realm roles (`professor` and `student`), and the project includes scripts to configure Keycloak automatically and Kubernetes manifests to deploy everything on Minikube.

## Features

- OAuth2 Authorization Code flow against a Keycloak realm (`edu-realm`) with the client `fastapi-client`
- JWT validation: the API fetches Keycloak's JWKS, builds the RSA public key and verifies the token signature, audience and issuer (RS256)
- Role-based route protection through a reusable `require_role()` dependency
- Swagger UI (`/docs`) configured with an OAuth2 security scheme so you can authorize and call protected routes from the browser
- CORS enabled for a React frontend running on `http://localhost:3000`
- Automated Keycloak setup:
  - `keycloak_full_setup.py` uses the Keycloak Admin REST API to create the realm, the client, the `professor` and `student` roles, a demo user for each role, and prints the client secret
  - `setup_keycloak_auto.sh` does a similar setup with Keycloak's `kcadm.sh` CLI from inside the Keycloak container
- Dockerfile for the API and Kubernetes manifests for both FastAPI and Keycloak

## Tech Stack

- Python 3.9
- FastAPI and Uvicorn
- python-jose (with `cryptography`) for JWT handling
- Requests
- Keycloak 21.1.1 (`quay.io/keycloak/keycloak`)
- Docker, Kubernetes, Minikube

## Project Structure

```
.
├── src/
│   └── main.py                   # FastAPI app, token validation and protected routes
├── kubernetes/
│   ├── fastapi-deployment.yaml   # FastAPI deployment (image: fastapi-app)
│   ├── fastapi-service.yaml      # NodePort service for the API (port 8000)
│   ├── keycloak-deployment.yaml  # Keycloak in dev mode
│   ├── keycloak-service.yaml     # NodePort service for Keycloak (port 8080)
│   └── keycloak-volume.yaml      # PersistentVolume and PersistentVolumeClaim for Keycloak data
├── keycloak_full_setup.py        # Keycloak setup via the Admin REST API
├── setup_keycloak_auto.sh        # Keycloak setup via kcadm.sh
├── Dockerfile                    # API container image
└── requirements.txt
```

## Getting Started

### Prerequisites

- Python 3.9+
- Docker
- Minikube and kubectl (for the Kubernetes deployment)

### 1. Deploy Keycloak and the API on Minikube

Build the API image (the deployment uses `imagePullPolicy: Never`, so the image must be available to the cluster's Docker daemon, for example after running `eval $(minikube docker-env)`):

```bash
docker build -t fastapi-app .
```

Apply the manifests:

```bash
kubectl apply -f kubernetes/keycloak-deployment.yaml
kubectl apply -f kubernetes/keycloak-service.yaml

kubectl apply -f kubernetes/fastapi-deployment.yaml
kubectl apply -f kubernetes/fastapi-service.yaml
```

The FastAPI deployment reads the client secret from a Kubernetes secret named `keycloak-secret` (key `client-secret`):

```bash
kubectl create secret generic keycloak-secret --from-literal=client-secret=<your-client-secret>
```

Check the pods:

```bash
kubectl get pods
```

After rebuilding the image, restart the API pod so it picks up the new version:

```bash
kubectl delete pod -l app=fastapi
```

### 2. Expose the services

Either open them through Minikube:

```bash
minikube service keycloak-service
minikube service fastapi-service
```

or forward them to local ports:

```bash
kubectl port-forward service/keycloak-service <keycloak-port>:8080
kubectl port-forward service/fastapi-service <api-port>:8000
```

### 3. Configure Keycloak

Set `KEYCLOAK_URL` and the admin credentials at the top of `keycloak_full_setup.py` to match your Keycloak instance, then run:

```bash
python3 -m venv venv
source venv/bin/activate
pip install requests
python keycloak_full_setup.py
```

The script creates the `edu-realm` realm, the `fastapi-client` client, the `professor` and `student` roles and one demo user per role, then prints the client secret. Change the demo users and passwords in the script before using it outside a local environment.

### 4. Run the API locally (optional)

Update `KEYCLOAK_URL` in `src/main.py` so it points to your realm (`<keycloak-base-url>/realms/edu-realm`), then:

```bash
pip install -r requirements.txt
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

## Usage

Open the interactive documentation at `/docs`, click **Authorize** and sign in through Keycloak. Then call the endpoints:

| Method | Endpoint        | Access                                   |
| ------ | --------------- | ---------------------------------------- |
| GET    | `/`             | Public                                   |
| GET    | `/protected`    | Any valid token, passed as the `token` query parameter (returns the username) |
| GET    | `/prof-only`    | Users with the `professor` realm role    |
| GET    | `/student-only` | Users with the `student` realm role      |

Requests to `/prof-only` and `/student-only` must include an `Authorization: Bearer <access_token>` header with a token issued by the `edu-realm` realm.
