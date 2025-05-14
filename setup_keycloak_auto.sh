#!/bin/bash

# ----------- CONFIG ----------- #
REALM="edu-realm"
ADMIN_USER="admin"
ADMIN_PASS="admin"
CLIENT_ID="fastapi-client"
TEACHER_USER="teacher"
TEACHER_PASS="123321"
# ------------------------------ #

# Login as admin
/opt/keycloak/bin/kcadm.sh config credentials \
  --server http://localhost:8080/auth \
  --realm master \
  --user $ADMIN_USER \
  --password $ADMIN_PASS

# Create realm
/opt/keycloak/bin/kcadm.sh create realms -s realm=$REALM -s enabled=true

# Create roles
/opt/keycloak/bin/kcadm.sh create roles -r $REALM -s name=student
/opt/keycloak/bin/kcadm.sh create roles -r $REALM -s name=professor

# Create client
CLIENT_UUID=$(
/opt/keycloak/bin/kcadm.sh create clients -r $REALM \
  -s clientId=$CLIENT_ID \
  -s enabled=true \
  -s publicClient=false \
  -s directAccessGrantsEnabled=true \
  -s protocol=openid-connect \
  -s redirectUris='["*"]' \
  -i
)

# Create user
/opt/keycloak/bin/kcadm.sh create users -r $REALM -s username=$TEACHER_USER -s enabled=true
/opt/keycloak/bin/kcadm.sh set-password -r $REALM --username $TEACHER_USER --new-password $TEACHER_PASS

# Assign role
/opt/keycloak/bin/kcadm.sh add-roles -r $REALM --uusername $TEACHER_USER --rolename professor

# Print client secret
echo "Client ID: $CLIENT_UUID"
/opt/keycloak/bin/kcadm.sh get clients/$CLIENT_UUID/client-secret -r $REALM

echo "✅ Keycloak configured: Realm=$REALM, Client=$CLIENT_ID, User=$TEACHER_USER"
