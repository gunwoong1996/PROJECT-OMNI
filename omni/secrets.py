"""Windows Credential Manager via keyring; environment key also supported."""
import os
SERVICE = "PROJECT-OMNI"
ACCOUNT = "openai-api-key"

def load():
    if os.getenv("OPENAI_API_KEY"):
        return os.environ["OPENAI_API_KEY"]
    if os.name != "nt":
        return ""
    try:
        import keyring
        return keyring.get_password(SERVICE,ACCOUNT) or ""
    except Exception:
        return ""

def save(key):
    if os.name != "nt":
        return False
    try:
        import keyring
        if key:
            keyring.set_password(SERVICE,ACCOUNT,key)
        elif keyring.get_password(SERVICE,ACCOUNT):
            keyring.delete_password(SERVICE,ACCOUNT)
        return True
    except Exception:
        return False
