# GhostVault – Zero-Knowledge Digital Inheritance Platform

> A secure digital inheritance platform that ensures encrypted digital assets are released only to a designated beneficiary if the owner becomes inactive.

GhostVault combines modern cryptography, visual cryptography, steganography, and a Dead-Man's Switch mechanism to create a zero-knowledge inheritance system where even the server cannot recover user encryption keys.

---

## Overview

Traditional cloud storage solutions require users to trust service providers with their encryption keys. GhostVault eliminates this trust requirement by implementing a **Zero-Knowledge Architecture**, ensuring encryption keys are never permanently stored on the server.

Instead of storing passwords, GhostVault converts encryption secrets into **visual cryptographic image shares**, making digital inheritance both secure and practical.

If the vault owner fails to check in within a configured time period, GhostVault automatically initiates a secure inheritance workflow that releases the encrypted vault to the designated beneficiary.

---

# Features

## Zero-Knowledge Security

- Server never stores encryption passwords
- Encryption keys are generated locally
- Password exists only during encryption/decryption
- Immediate memory cleanup after key generation

---

## Visual Cryptography

The vault password is divided into **two independent image shares**.

- Share A → Stored securely by the server
- Share B → Downloaded by the vault owner

Neither image contains usable information independently.

Only when both images are combined does the original password become visible.

---

## LSB Steganography

Instead of suspicious-looking noise images, cryptographic shares can be hidden inside ordinary photographs using Least Significant Bit (LSB) steganography.

This allows users to securely disguise cryptographic materials as regular images.

---

## Dead-Man's Switch

GhostVault continuously monitors user activity.

Every successful login refreshes the user's heartbeat.

If the user becomes inactive for the configured timeout period:

- Vault enters inheritance mode
- Beneficiary receives an OTP
- Secure release workflow begins

---

## Two-Step Beneficiary Verification

To prevent accidental inheritance:

1. Beneficiary receives a secure OTP
2. OTP must be verified
3. Share A is released
4. Beneficiary combines Share A and Share B
5. Vault is decrypted

---

## Dashboard

Users can monitor:

- Vault status
- Heartbeat timer
- OTP status
- Beneficiary verification
- Vault access history
- Release state

---

# System Architecture

```
                  User
                    │
                    ▼
            Upload Secure File
                    │
                    ▼
           AES-256-GCM Encryption
                    │
                    ▼
          Random Vault Password
                    │
                    ▼
      Visual Cryptography Split
          ┌──────────────┐
          │              │
          ▼              ▼
     Share A         Share B
(Server Database)   (Offline Storage)
          │              │
          │              │
          └──────┬───────┘
                 │
          Dead-Man's Switch
                 │
       User becomes inactive
                 │
                 ▼
         OTP sent to Beneficiary
                 │
                 ▼
         Share A Released
                 │
                 ▼
      Combine Share A + Share B
                 │
                 ▼
       Recover Encryption Password
                 │
                 ▼
         AES File Decryption
```

---

# Security Design

GhostVault follows a layered security model.

## Encryption

- AES-256-GCM
- Authenticated Encryption
- Random Nonce generation
- Tamper detection

---

## Password Derivation

- Argon2id
- Memory-hard key derivation
- Salted password stretching
- Resistant to brute-force attacks

---

## Secret Sharing

Visual Cryptography (2-out-of-2)

Both image shares are required.

Without both images:

- Password cannot be reconstructed
- Server learns nothing
- Beneficiary learns nothing

---

## Authentication

- JWT Authentication
- Secure password hashing (bcrypt)
- OTP verification
- Rate limiting

---

# Technology Stack

## Frontend

- Streamlit
- HTML
- CSS
- Python

## Backend

- FastAPI
- Uvicorn
- REST APIs

## Database

- SQLite
- SQLAlchemy ORM

## Cryptography

- AES-256-GCM
- Argon2id
- Visual Cryptography
- LSB Steganography

## Authentication

- JWT
- Passlib
- Bcrypt

## Background Services

- APScheduler

## Email

- SMTP
- Gmail App Password

---

# Workflow

## Step 1

User creates an account.

↓

## Step 2

User uploads a confidential file.

↓

## Step 3

GhostVault

- Encrypts the file
- Generates a random password
- Splits the password into two visual shares

↓

## Step 4

Share A is securely stored.

Share B is downloaded by the user.

↓

## Step 5

User physically hands Share B to the beneficiary.

↓

## Step 6

Heartbeat monitoring begins.

↓

## Step 7

User inactivity triggers inheritance.

↓

## Step 8

Beneficiary receives OTP.

↓

## Step 9

Beneficiary verifies OTP.

↓

## Step 10

Share A is released.

↓

## Step 11

Both shares reconstruct the password.

↓

## Step 12

Vault is decrypted.

---

# Security Features

- Zero-Knowledge Architecture
- AES-256-GCM Encryption
- Argon2id Key Derivation
- Visual Cryptography
- LSB Steganography
- JWT Authentication
- Password Hashing
- OTP Verification
- Dead-Man's Switch
- Offline Key Storage
- Rate Limiting
- Secure File Handling

---

# Future Enhancements

- Multi-beneficiary inheritance
- Cloud storage integration
- Hardware security key support
- Multi-factor authentication
- Mobile application
- Time-locked vaults
- Blockchain-based audit logs
- End-to-end encrypted messaging
- Distributed key sharing
- Biometric authentication

---

# 👨‍💻 Author

**Adithiyaa D**

B.Tech Computer Science Engineering (Artificial Intelligence & Machine Learning)

Vellore Institute of Technology, Chennai

GitHub: https://github.com/AdithiyaaD

LinkedIn: https://www.linkedin.com/in/adithiyaa-d/

---
