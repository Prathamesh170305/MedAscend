import os
import io
import shutil
import fitz  # PyMuPDF
import chromadb
import time
import random
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from langchain.text_splitter import RecursiveCharacterTextSplitter
from uuid import uuid4
import socket
import ssl

# --- CONFIGURATION ---
SCOPES = ['https://www.googleapis.com/auth/drive.readonly']
CHROMA_PATH = "./chroma_db_storage"
TEMP_DIR = "./temp_processing"
ROOT_FOLDER_ID = "1Qu7AbJf_BqDP8W_ANViJxMhGrVAgKgsu"

# *** RESUME CONFIGURATION ***
# Add names of subjects you have completely finished to this list.
# They must match the folder name in Drive exactly.
ALREADY_PROCESSED = [
    "Anatomy", 
    "Anesthesia", 
    "Biochemistry", 
    "Dermatology", 
    "Forensic_Medicine", 
    "Medicine",
    "ENT",
    "Ophthalmology",
    "OBG",
    "Microbiology",
    "Pathology",   
    "Orthopaedics",
    "Pharmacology"
]

# Initialize ChromaDB
chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)

class GoogleDrivePipeline:
    def __init__(self):
        self.creds = self.authenticate()
        self.service = build('drive', 'v3', credentials=self.creds)

    def authenticate(self):
        creds = None
        if os.path.exists('token.json'):
            creds = Credentials.from_authorized_user_file('token.json', SCOPES)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
                creds = flow.run_local_server(port=0)
            with open('token.json', 'w') as token:
                token.write(creds.to_json())
        return creds

    # --- ROBUST RETRY LOGIC ADDED HERE ---
    def execute_with_retry(self, request_func, retries=5):
        """Helper to retry API calls if internet drops."""
        for attempt in range(retries):
            try:
                return request_func().execute()
            except (ssl.SSLEOFError, socket.timeout, ConnectionError) as e:
                wait_time = (2 ** attempt) + random.uniform(0, 1)
                print(f"\n   [NETWORK WARN] Connection dropped ({e}). Retrying in {wait_time:.1f}s...")
                time.sleep(wait_time)
            except Exception as e:
                # If it's a Google API error (like 500 or 429), also retry
                print(f"\n   [API WARN] Error: {e}. Retrying...")
                time.sleep(5)
        raise Exception("Max retries exceeded. Check internet connection.")

    def list_subject_folders(self, parent_folder_id):
        query = f"'{parent_folder_id}' in parents and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
        # Using the retry wrapper
        results = self.execute_with_retry(
            lambda: self.service.files().list(q=query, fields="files(id, name)")
        )
        return results.get('files', [])

    def list_books_in_folder(self, folder_id):
        query = f"'{folder_id}' in parents and mimeType = 'application/pdf' and trashed = false"
        # Using the retry wrapper
        results = self.execute_with_retry(
            lambda: self.service.files().list(q=query, fields="files(id, name)")
        )
        return results.get('files', [])

    def download_file(self, file_id, file_name):
        request = self.service.files().get_media(fileId=file_id)
        if not os.path.exists(TEMP_DIR):
            os.makedirs(TEMP_DIR)
        file_path = os.path.join(TEMP_DIR, file_name)
        
        # Retry logic specifically for downloading chunks
        for attempt in range(5):
            try:
                with io.FileIO(file_path, 'wb') as fh:
                    downloader = MediaIoBaseDownload(fh, request)
                    done = False
                    print(f"   [DOWNLOAD] Downloading: {file_name}...", end="\r") 
                    while done is False:
                        status, done = downloader.next_chunk()
                    print(f"   [DOWNLOAD] Complete: {file_name}      ")
                return file_path
            except (ssl.SSLEOFError, socket.timeout, ConnectionError) as e:
                print(f"\n   [DOWNLOAD FAILED] Network glitch. Retrying download ({attempt+1}/5)...")
                time.sleep(3)
        
        raise Exception(f"Failed to download {file_name} after 5 attempts.")

class ContentExtractor:
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)

    def process_pdf(self, file_path, subject_name):
        extracted_chunks = []
        try:
            doc = fitz.open(file_path)
            total_pages = len(doc)
            print(f"   [PROCESS] Reading {total_pages} pages...")

            for i, page in enumerate(doc):
                page_num = i + 1
                if page_num % 50 == 0 or page_num == total_pages:
                    percent = int((page_num / total_pages) * 100)
                    print(f"      -> Progress: {percent}% (Page {page_num}/{total_pages})", end="\r")

                text = page.get_text("text", sort=True)
                if text:
                    chunks = self.text_splitter.split_text(text)
                    for chunk in chunks:
                        extracted_chunks.append({
                            "content": chunk,
                            "metadata": {
                                "type": "text", 
                                "page": page_num, 
                                "source": os.path.basename(file_path), 
                                "subject": subject_name
                            }
                        })

                image_list = page.get_images(full=False)
                if image_list:
                    extracted_chunks.append({
                        "content": f"Image/Diagram reference present on page {page_num}.",
                        "metadata": {
                            "type": "image_ref", 
                            "page": page_num, 
                            "source": os.path.basename(file_path), 
                            "subject": subject_name,
                            "image_count": len(image_list)
                        }
                    })

        except Exception as e:
            print(f"\n   [ERROR] Reading PDF {file_path}: {e}")
        
        print(f"\n   [PROCESS] Extraction finished for {os.path.basename(file_path)}")
        return extracted_chunks

def main_pipeline(drive_root_folder_id):
    drive = GoogleDrivePipeline()
    extractor = ContentExtractor()

    print("\n" + "="*60)
    print("   NEET PG DATA PIPELINE: RESUMED   ")
    print("="*60 + "\n")

    subjects = drive.list_subject_folders(drive_root_folder_id)
    print(f"Found {len(subjects)} Subject Folders.\n")

    for sub_idx, subject in enumerate(subjects):
        subject_name = subject['name']

        # --- SKIPPING LOGIC ---
        if subject_name in ALREADY_PROCESSED:
            print(f"[{sub_idx+1}/{len(subjects)}] SUBJECT: {subject_name} - SKIPPED (Already Done)")
            continue
        # ----------------------
        
        safe_name = "".join([c if c.isalnum() else "_" for c in subject_name])
        if not safe_name[0].isalpha(): safe_name = "sub_" + safe_name
        safe_name = safe_name[:63]
        
        collection = chroma_client.get_or_create_collection(name=safe_name)

        print(f"[{sub_idx+1}/{len(subjects)}] SUBJECT: {subject_name} (DB: {safe_name})")
        print("-" * 40)

        books = drive.list_books_in_folder(subject['id'])
        print(f"   Found {len(books)} books.")
        
        for book_idx, book in enumerate(books):
            try:
                print(f"\n   --- Book {book_idx+1} of {len(books)}: {book['name']} ---")
                
                local_path = drive.download_file(book['id'], book['name'])
                chunks = extractor.process_pdf(local_path, subject_name)
                
                documents = [c['content'] for c in chunks]
                metadatas = [c['metadata'] for c in chunks]
                ids = [f"{safe_name}_{uuid4()}" for _ in chunks]
                
                if documents:
                    print(f"   [STORE] Saving {len(documents)} data points to DB...", end="\r")
                    batch_size = 500 
                    for i in range(0, len(documents), batch_size):
                        collection.add(
                            documents=documents[i:i+batch_size], 
                            metadatas=metadatas[i:i+batch_size], 
                            ids=ids[i:i+batch_size]
                        )
                    print(f"   [STORE] Successfully saved {len(documents)} chunks.          ")

                os.remove(local_path) 
                print("_" * 60)
                
            except Exception as e:
                print(f"   [FAILED] Could not process {book['name']}: {e}")

    if os.path.exists(TEMP_DIR):
        shutil.rmtree(TEMP_DIR)
    
    print("\n" + "="*60)
    print("   PIPELINE COMPLETE. ALL DATA STORED.   ")
    print("="*60)

if __name__ == "__main__":
    main_pipeline(ROOT_FOLDER_ID)
    
    

# import chromadb

# # Initialize
# client = chromadb.PersistentClient(path="./chroma_db_storage")

# # The subject that got interrupted
# subject_to_reset = "Physiology" 

# print(f"Attempting to delete incomplete data for: {subject_to_reset}...")

# try:
#     client.delete_collection(name="Physiology") # The name is 'Physiology' because it is alphanumeric
#     print("SUCCESS: Deleted incomplete 'Physiology' collection.")
#     print("You can now restart the main pipeline.")
# except Exception as e:
#     print(f"Error: {e}")
#     print("(If the error says 'does not exist', that's fine. It means nothing was saved yet.)")