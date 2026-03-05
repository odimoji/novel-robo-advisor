import firebase_admin
from firebase_admin import credentials, firestore

# Global firebase app and db
firebase_app = None
db = None

# Only initialize if not already initialized
if not firebase_admin._apps:
    cred = credentials.Certificate("firebase-auth.json")
    firebase_app = firebase_admin.initialize_app(cred)
else:
    firebase_app = firebase_admin.get_app()

# Create Firestore DB instance
db = firestore.client(firebase_app)
