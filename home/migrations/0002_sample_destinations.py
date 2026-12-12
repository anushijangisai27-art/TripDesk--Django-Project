from django.db import migrations


DESTINATIONS = [
    {
        "name": "Bali",
        "slug": "bali",
        "country": "Indonesia",
        "short_description": "Green rice terraces, warm beaches, and slow island mornings.",
        "description": (
            "Spend your days exploring Ubud's rice terraces, finding quiet waterfalls, "
            "and watching the sunset by the sea. Bali is an easy-going island escape "
            "with something new around every corner."
        ),
        "price": "499.00",
        "duration_days": 6,
        "image_url": "https://images.unsplash.com/photo-1537996194471-e657df975ab4?auto=format&fit=crop&w=1200&q=85",
        "featured": True,
    },
    {
        "name": "Kyoto",
        "slug": "kyoto",
        "country": "Japan",
        "short_description": "Temple paths, tiny tea houses, and peaceful old streets.",
        "description": (
            "Walk through the red gates of Fushimi Inari, visit quiet gardens, and "
            "discover the small lanes of historic Gion. Kyoto is a lovely mix of "
            "traditional culture and everyday city life."
        ),
        "price": "699.00",
        "duration_days": 5,
        "image_url": "https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?auto=format&fit=crop&w=1200&q=85",
        "featured": True,
    },
    {
        "name": "Swiss Alps",
        "slug": "swiss-alps",
        "country": "Switzerland",
        "short_description": "Mountain air, clear lakes, and postcard-worthy train rides.",
        "description": (
            "Take a scenic train between mountain towns, enjoy a lakeside picnic, "
            "and choose a walking trail that suits your pace. The Swiss Alps are "
            "made for fresh air and unhurried views."
        ),
        "price": "899.00",
        "duration_days": 7,
        "image_url": "https://images.unsplash.com/photo-1531366936337-7c912a4589a7?auto=format&fit=crop&w=1200&q=85",
        "featured": True,
    },
    {
        "name": "Santorini",
        "slug": "santorini",
        "country": "Greece",
        "short_description": "Whitewashed lanes, blue seas, and sunset on the caldera.",
        "description": (
            "Spend a few days wandering the island's whitewashed villages, swimming "
            "in clear water, and taking in the view from the caldera. Santorini "
            "makes a relaxed and memorable island break."
        ),
        "price": "749.00",
        "duration_days": 4,
        "image_url": "https://images.unsplash.com/photo-1533105079780-92b9be482077?auto=format&fit=crop&w=1200&q=85",
        "featured": False,
    },
    {
        "name": "Jaipur",
        "slug": "jaipur",
        "country": "India",
        "short_description": "Pink city palaces, colourful markets, and rich local food.",
        "description": (
            "Explore Jaipur's historic forts and palaces, browse lively local "
            "markets, and make time for a meal of Rajasthani favourites. The city "
            "is full of colour, craft, and stories."
        ),
        "price": "299.00",
        "duration_days": 3,
        "image_url": "https://images.unsplash.com/photo-1599661046827-dacff0c0f09a?auto=format&fit=crop&w=1200&q=85",
        "featured": False,
    },
    {
        "name": "Amalfi Coast",
        "slug": "amalfi-coast",
        "country": "Italy",
        "short_description": "Cliffside villages, lemon groves, and a sparkling coastline.",
        "description": (
            "Follow the coast between small seaside towns, pause for a long lunch, "
            "and take a boat out for a different view of the cliffs. The Amalfi "
            "Coast is best enjoyed slowly."
        ),
        "price": "799.00",
        "duration_days": 5,
        "image_url": "https://images.unsplash.com/photo-1516483638261-f4dbaf036963?auto=format&fit=crop&w=1200&q=85",
        "featured": False,
    },
]


def add_destinations(apps, schema_editor):
    Destination = apps.get_model("home", "Destination")
    Destination.objects.using(schema_editor.connection.alias).bulk_create(
        [Destination(**destination) for destination in DESTINATIONS]
    )


def remove_destinations(apps, schema_editor):
    Destination = apps.get_model("home", "Destination")
    Destination.objects.using(schema_editor.connection.alias).filter(
        slug__in=[destination["slug"] for destination in DESTINATIONS]
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("home", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(add_destinations, remove_destinations),
    ]
