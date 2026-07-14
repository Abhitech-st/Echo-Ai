"""Gmail integration via OAuth (free tier)."""
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from email.mime.text import MIMEText
import base64, os, pickle
from pathlib import Path

SCOPES = ['https://www.googleapis.com/auth/gmail.modify',
          'https://www.googleapis.com/auth/gmail.send']
TOKEN_PATH = Path("token.pickle")
CREDS_PATH = Path("credentials.json")

def _service():
    creds = None
    if TOKEN_PATH.exists():
        with open(TOKEN_PATH, 'rb') as f: creds = pickle.load(f)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDS_PATH.exists():
                raise FileNotFoundError(
                    "Drop your Gmail OAuth credentials.json in the repo root. "
                    "See docs/SETUP.md.")
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDS_PATH), SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_PATH, 'wb') as f: pickle.dump(creds, f)
    return build('gmail', 'v1', credentials=creds)

# ============ READ ============
def list_emails(query="is:unread", max_results=10):
    s = _service()
    res = s.users().messages().list(userId='me', q=query, maxResults=max_results).execute()
    out = []
    for m in res.get('messages', []):
        full = s.users().messages().get(userId='me', id=m['id'], format='metadata',
                metadataHeaders=['From','Subject','Date']).execute()
        h = {x['name']: x['value'] for x in full['payload']['headers']}
        out.append({
            "id": m['id'],
            "from": h.get("From",""),
            "subject": h.get("Subject",""),
            "date": h.get("Date",""),
            "snippet": full.get("snippet","")[:150]
        })
    return out

def read_email(msg_id):
    s = _service()
    msg = s.users().messages().get(userId='me', id=msg_id, format='full').execute()
    def extract(payload):
        if 'data' in payload.get('body', {}):
            return base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8', errors='ignore')
        for part in payload.get('parts', []):
            if part.get('mimeType') == 'text/plain' and 'data' in part.get('body',{}):
                return base64.urlsafe_b64decode(part['body']['data']).decode('utf-8', errors='ignore')
        return ""
    return extract(msg['payload'])[:5000]

# ============ WRITE ============
def send_email(to, subject, body):
    s = _service()
    m = MIMEText(body); m['to'] = to; m['subject'] = subject
    raw = base64.urlsafe_b64encode(m.as_bytes()).decode()
    sent = s.users().messages().send(userId='me', body={'raw': raw}).execute()
    return f"Sent to {to} (id: {sent['id']})"

def reply(msg_id, body):
    s = _service()
    orig = s.users().messages().get(userId='me', id=msg_id, format='metadata',
            metadataHeaders=['From','Subject','Message-ID']).execute()
    h = {x['name']: x['value'] for x in orig['payload']['headers']}
    m = MIMEText(body)
    m['to'] = h.get('From','')
    m['subject'] = "Re: " + h.get('Subject','')
    m['In-Reply-To'] = h.get('Message-ID','')
    m['References'] = h.get('Message-ID','')
    raw = base64.urlsafe_b64encode(m.as_bytes()).decode()
    s.users().messages().send(userId='me', body={'raw': raw, 'threadId': orig['threadId']}).execute()
    return f"Replied to {h.get('From','')}"

# ============ ORGANIZE ============
def archive(msg_id):
    _service().users().messages().modify(userId='me', id=msg_id,
        body={'removeLabelIds': ['INBOX']}).execute()
    return "Archived"

def mark_read(msg_id):
    _service().users().messages().modify(userId='me', id=msg_id,
        body={'removeLabelIds': ['UNREAD']}).execute()
    return "Marked read"

def add_label(msg_id, label):
    _service().users().messages().modify(userId='me', id=msg_id,
        body={'addLabelIds': [label]}).execute()
    return f"Labeled {label}"