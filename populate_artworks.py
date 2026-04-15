import os
import django
import random
from decimal import Decimal

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'auth_project.settings')
django.setup()

from accounts.models import Artwork

def populate():
    artworks_data = [
        {
            "title": "Midnight Reflections",
            "artist_name": "Elena Vance",
            "price": Decimal("1200.00"),
            "category": "Painting",
            "description": "A stunning oil painting capturing the ethereal beauty of a moonlit lake.",
            "is_sold": False,
            "is_hidden": False
        },
        {
            "title": "Urban Symmetry",
            "artist_name": "Marcus Thorne",
            "price": Decimal("850.00"),
            "category": "Photography",
            "description": "Black and white architectural photography focusing on geometric patterns in modern skyscrapers.",
            "is_sold": True,
            "is_hidden": False
        },
        {
            "title": "Digital Dreams",
            "artist_name": "Saiya Kim",
            "price": Decimal("450.00"),
            "category": "Digital Art",
            "description": "A vibrant digital composition exploring the intersection of nature and technology.",
            "is_sold": False,
            "is_hidden": False
        },
        {
            "title": "Solidified Silence",
            "artist_name": "Julian Rossi",
            "price": Decimal("3200.00"),
            "category": "Sculpture",
            "description": "A minimalist marble sculpture representing the concept of inner peace.",
            "is_sold": False,
            "is_hidden": False
        },
        {
            "title": "The Golden Hour",
            "artist_name": "Elena Vance",
            "price": Decimal("1500.00"),
            "category": "Painting",
            "description": "Impressionist landscape depicting a field of sunflowers at sunset.",
            "is_sold": False,
            "is_hidden": True
        },
        {
            "title": "Fragmented Soul",
            "artist_name": "David Chen",
            "price": Decimal("600.00"),
            "category": "Drawing",
            "description": "Intricate charcoal drawing exploring the complexity of human emotions.",
            "is_sold": False,
            "is_hidden": False
        },
        {
            "title": "Neon Pulse",
            "artist_name": "Saiya Kim",
            "price": Decimal("550.00"),
            "category": "Digital Art",
            "description": "Cyberpunk-inspired digital painting with glowing neon aesthetics.",
            "is_sold": True,
            "is_hidden": False
        },
        {
            "title": "Ancient Echoes",
            "artist_name": "Marcus Thorne",
            "price": Decimal("950.00"),
            "category": "Photography",
            "description": "Close-up shot of ancient ruins, highlighting the texture and history of weathered stone.",
            "is_sold": False,
            "is_hidden": False
        }
    ]

    print("Populating artworks...")
    for data in artworks_data:
        artwork, created = Artwork.objects.get_or_create(
            title=data["title"],
            defaults=data
        )
        if created:
            print(f"Created: {artwork.title}")
        else:
            print(f"Skipped (exists): {artwork.title}")

    print("Done!")

if __name__ == '__main__':
    populate()
