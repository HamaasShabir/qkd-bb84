# =============================================================================
# classical/encryption.py — AES-256-CBC with HMAC-SHA256 authentication
# =============================================================================

import os
import hmac
import hashlib
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
