import os
from app import create_app

# Créer l'application Flask avec la configuration production
app = create_app('production')

# Vercel s'attend à ce que l'application soit exportée comme variable
# L'application est automatiquement exportée par Vercel