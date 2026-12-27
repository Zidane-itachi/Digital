import os
import uuid
from datetime import datetime, timedelta, timezone


def generate_download_token(order_item_id, expires_days=30):
    """Génère un token unique pour un téléchargement."""
    token = str(uuid.uuid4())
    expires_at = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=expires_days)
    return token, expires_at


def get_private_download_path(filename):
    """Retourne le chemin absolu vers un fichier de stockage privé."""
    base = os.environ.get('PRIVATE_STORAGE_PATH',
                          os.path.join(os.path.dirname(os.path.dirname(__file__)), 'private_storage', 'downloads'))
    return os.path.join(base, filename)


def file_exists_in_private_storage(filename):
    """Vérifie si un fichier existe dans le stockage privé."""
    path = get_private_download_path(filename)
    return os.path.exists(path)