import base64
from cryptography.hazmat.primitives import serialization
from django.core.management.base import BaseCommand
from py_vapid import Vapid


class Command(BaseCommand):
    help = "Print a VAPID public/private key pair for local .env setup."

    def handle(self, *args, **options):
        vapid = Vapid()
        vapid.generate_keys()
        raw_public = vapid.public_key.public_bytes(
            encoding=serialization.Encoding.X962,
            format=serialization.PublicFormat.UncompressedPoint,
        )
        public = base64.urlsafe_b64encode(raw_public).rstrip(b"=").decode("ascii")
        private = vapid.private_pem().decode("ascii")
        self.stdout.write("Add these values to your private .env file:")
        self.stdout.write(f"VAPID_PUBLIC_KEY={public}")
        self.stdout.write('VAPID_PRIVATE_KEY="' + private.replace("\n", "\\n") + '"')
