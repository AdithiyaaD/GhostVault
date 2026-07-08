# GhostVault — Zero-Knowledge Digital Inheritance

## 1. Project Overview & Features
GhostVault is a highly secure, zero-knowledge digital inheritance platform. It is designed to allow users to encrypt sensitive digital assets (files, documents, etc.) and ensure they are passed on to a designated beneficiary ONLY if the user becomes unresponsive (i.e., their "heartbeat" timer expires). 

**Key Features:**
- **Zero-Knowledge Architecture:** The server never knows or stores the encryption passwords. When a vault is created, the password is split into two visual shares.
- **Visual Cryptography & Steganography:** The encryption key is embedded into photos. It can only be revealed by visually overlaying Share A and Share B.
- **Dead-Man's Switch (Heartbeat):** A background scheduler continually monitors user logins. If a user doesn't check in within the configured time limit (e.g., 2 minutes for testing), the vault automatically releases to the beneficiary.
- **Two-Step Beneficiary Release:** To prevent accidental or malicious triggering, beneficiaries are sent a secure 6-digit OTP first. They must verify this OTP on the portal to receive their final key (Share A).
- **Physical Offline Security:** Share B is downloaded by the vault owner and must be stored completely offline (printed or saved to a USB drive) and handed to the beneficiary in the physical world.
- **Real-Time Dashboard Tracking:** Vault owners can track if their timer triggered, if the beneficiary verified the OTP, and if the vault was actually accessed/opened.

---

## 2. Cryptography Concepts Used
GhostVault relies on a stack of modern cryptographic concepts to ensure absolute data security:

- **AES-256-GCM (Advanced Encryption Standard - Galois/Counter Mode):** Used for encrypting the actual files uploaded to the vault. It provides both confidentiality (encryption) and authenticity (detecting if the file was tampered with).
- **Argon2id:** The industry standard for password hashing and key derivation. It is used to turn the visual cryptography password into a cryptographic key safe enough for AES-256-GCM.
- **Visual Cryptography (2-out-of-2 Secret Sharing):** The core security mechanism. The vault password is mathematically split into two separate image files. Share A looks like static noise (or a slight color shift on a photo). Share B looks like static noise. Neither share contains ANY information about the password on its own. Only when the two images are perfectly overlaid (XORed) does the human-readable password appear.
- **LSB Steganography (Least Significant Bit):** If the user uploads a custom "cover photo", the Visual Cryptography shares are embedded invisibly into the invisible minor bits of the photo pixels, allowing the keys to look like standard holiday photos instead of suspicious noise images.

---

## 3. Complete End-to-End Project Flow

1. **User Registration:**
   The user creates an account, defining their login credentials and explicitly setting a Beneficiary Email Address (the person they want to inherit their data).

2. **Creating a Vault:**
   - The user logs in and uploads a file they want to protect.
   - The user optionally uploads a "Cover Photo".
   - The system generates an extremely strong 8-character alphanumeric password.
   - The system encrypts the file using AES-256-GCM with this password.
   - The system uses Visual Cryptography to split the password into **Share A** and **Share B**.
   - **Share A** is saved in the server's database.
   - **Share B** is immediately downloaded to the user's computer alongside the Vault ID. The server deletes Share B from memory instantly. 
   - *The user gives the offline physical Share B to their beneficiary in person.*

3. **The Heartbeat Phase:**
   - The user goes about their life. Every time they log into GhostVault, their "Last Check-in" time resets.
   - A background server task (`heartbeat.py`) checks the database every 30 seconds.
   - If the user fails to log in before the timer expires, the server declares the user inactive.

4. **The Beneficiary Release Flow:**
   - The server instantly emails an **Unlock Request OTP** to the beneficiary's email address.
   - The beneficiary goes to the GhostVault website, opens the Beneficiary Portal, and enters the Vault ID and the 6-digit OTP.
   - Upon successful verification, the server emails the encrypted **Share A** image to the beneficiary.

5. **Decrypting the Vault:**
   - The beneficiary now has Share A (from their email) and Share B (given to them physically by the owner months/years prior).
   - They navigate to the "Decrypt Vault" screen.
   - They upload both images. The system XORs the pixels together, visually revealing the hidden 8-character password on the screen.
   - They enter the revealed password and the Vault ID into the final decryption form, which successfully unlocks and downloads the original AES-encrypted file.

---

## 4. Complete File Structure & Explanations

### Frontend UI
- `app.py`
  - **Purpose:** The entire frontend graphical user interface (GUI). It uses the Streamlit framework.
  - **Contents:** Contains the code for all visual pages: Home, Login, Register, Dashboard, Settings, Create Vault, and Decrypt Vault. It handles the API calls to the backend via `httpx` and contains the logic for visually overlaying Share A and Share B entirely offline in the client tab.

### Backend Infrastructure
- `backend/main.py`
  - **Purpose:** The core FastAPI web server that handles all incoming HTTP requests.
  - **Contents:** Defines all the REST API endpoints (`/auth/login`, `/vault/create`, `/vault/decrypt`, `/heartbeat/status`, `/vault/release-verify`, etc.). It bridges the frontend UI to the database and runs the encryption functions.

- `backend/auth.py`
  - **Purpose:** Handles application security, user authentication, and web sessions.
  - **Contents:** Contains the logic for hashing user login passwords (using bcrypt via `passlib`), generating secure JWT (JSON Web Tokens) for session management, and verifying logged-in users.

- `backend/database.py`
  - **Purpose:** Database schema definitions.
  - **Contents:** Uses SQLAlchemy to define the PostgreSQL/SQLite database tables. Contains the schema for `User` (email, hashed password, last check-in), `Vault` (encrypted file bytes, AES nonce/tag, Share A), and `BeneficiaryRelease` (stores the 6-digit OTP codes sent to beneficiaries).

- `backend/heartbeat.py`
  - **Purpose:** The "Dead-Man's Switch" background worker scheduler.
  - **Contents:** Uses the `apscheduler` library to run a continuously looping background task. It compares the current time against every user's `last_checkin`. If the time difference exceeds `TIMEOUT_MINUTES`, it uses Python's `smtplib` to generate and email an OTP to the user's beneficiary.

- `backend/vault.py`
  - **Purpose:** The AES encryption and decryption engines.
  - **Contents:** Contains `encrypt_file()` and `decrypt_file()`. Takes the 8-character visual cryptography password, pushes it through the Argon2 key derivation function with a highly secure salt, and uses the resulting 256-bit key to lock/unlock the files via `cryptography.hazmat.primitives.ciphers.aead.AESGCM`.

- `backend/visual_crypto.py`
  - **Purpose:** The core mathematical logic for Visual Cryptography and Steganography.
  - **Contents:** Contains `generate_shares()` and `reveal_secret()`. Using the `Pillow` (PIL) and `numpy` libraries, it takes a text password, converts it into a black-and-white pixel image, duplicates the pixels into two 320x70 pixel noise masks, and invisibly embeds those masks into the LSB (Least Significant Bits) of the user's uploaded cover photo.

### Configuration & Deployment
- `.env`
  - **Contains:** Environment variables. Controls the application state securely without hardcoding passwords into the git repository. Stores the `TIMEOUT_MINUTES`, JWT secret keys, and the SMTP Email credentials required for sending beneficiary alerts.
- `requirements.txt`
  - **Contains:** The list of all external Python libraries required to run the project (FastAPI, Streamlit, SQLAlchemy, Cryptography, Numpy, Pillow).
- `Procfile` / `railway.toml`
  - **Contains:** Instructions for cloud hosting platforms (like Render, Heroku, or Railway) on exactly what CLI commands to run to boot up the `uvicorn` backend and `streamlit` frontend servers in a production environment.
