import os
import pickle
import base64
from email import message_from_bytes
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

# --- 1️⃣ Définir les permissions (lecture seule des emails) ---
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

# --- 2️⃣ Fonction pour authentifier et créer le service Gmail ---
def authenticate_gmail():
    creds = None
    # Vérifier si un token existe déjà
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)
    # Si pas de token ou token expiré
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        # Sauvegarder le token pour la prochaine fois
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)
    # Créer le service Gmail
    service = build('gmail', 'v1', credentials=creds)
    return service

# --- 3️⃣ Fonction pour récupérer les emails ---
def get_emails(service, max_results=549):
    emails = []
    next_page_token = None
    fetched = 0

    while True:
        results = service.users().messages().list(
            userId='me',
            labelIds=['INBOX'],
            maxResults=min(100, max_results - fetched),  # Gmail limite à 100 par requête
            pageToken=next_page_token
        ).execute()

        messages = results.get('messages', [])
        for msg in messages:
            msg_data = service.users().messages().get(userId='me', id=msg['id']).execute()
            payload = msg_data['payload']
            headers = payload.get('headers', [])
            
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'Sans sujet')

            body = ''
            if 'parts' in payload:
                for part in payload['parts']:
                    if part['mimeType'] == 'text/plain' and 'data' in part['body']:
                        body += base64.urlsafe_b64decode(part['body']['data']).decode()
            else:
                if 'data' in payload['body']:
                    body = base64.urlsafe_b64decode(payload['body']['data']).decode()

            emails.append({'subject': subject, 'body': body})
            fetched += 1

            if fetched >= max_results:
                return emails

        next_page_token = results.get('nextPageToken')
        if not next_page_token or fetched >= max_results:
            break

    return emails



# --- 4️⃣ Script principal ---
if __name__ == "__main__":
    service = authenticate_gmail()
    emails = get_emails(service, max_results=549)  # récupère jusqu'à 549 emails
    print(f"{len(emails)} emails récupérés.")
    
    # Exemple : afficher le premier ticket
    if emails:
        print("\nPremier ticket :")
        print("Sujet :", emails[0]['subject'])
        print("Contenu :", emails[0]['body'][:200], "...")  # affiche les 200 premiers caractères
