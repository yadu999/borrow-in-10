from django.conf import settings
from django.core.management.base import BaseCommand

from community.models import Building, Item, Resident


class Command(BaseCommand):
    help = "Create a demo building and fake neighbours for local development."

    def handle(self, *args, **options):
        building, _ = Building.objects.get_or_create(
            invite_code=settings.BUILDING_INVITE_CODE,
            defaults={"name": "The Green House", "invite_code": settings.BUILDING_INVITE_CODE},
        )
        demo_items = {
            "2A": (("Hand drill", "Tools", "Cordless, with bits"), ("Step ladder", "Home", "Folds away")),
            "2B": (("Pressure cooker", "Kitchen", "Five litre"),),
            "3A": (("Picnic blanket", "Outdoor", "Big enough for four"),),
            "4C": (("Sewing kit", "Home", "Needles, thread, little scissors"),),
        }
        for name, flat in (("Asha", "2A"), ("Kabir", "2B"), ("Mina", "3A"), ("Dev", "4C")):
            resident, _ = Resident.objects.get_or_create(
                building=building,
                flat_number=flat,
                defaults={"username": f"{building.pk}-{flat.casefold()}", "display_name": name},
            )
            for item_name, category, description in demo_items[flat]:
                Item.objects.get_or_create(
                    owner=resident,
                    name=item_name,
                    defaults={"category": category, "description": description},
                )
        self.stdout.write(self.style.SUCCESS(f"Demo neighbours are ready for {building.name}. Invite code: {building.invite_code}"))
