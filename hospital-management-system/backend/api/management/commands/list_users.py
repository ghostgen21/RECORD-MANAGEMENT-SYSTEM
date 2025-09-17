from django.core.management.base import BaseCommand
from django.contrib.auth.models import User

class Command(BaseCommand):
    help = 'Lists all users in the database'

    def handle(self, *args, **options):
        users = User.objects.all()
        if users.exists():
            self.stdout.write(self.style.SUCCESS('Users found in the database:'))
            for user in users:
                self.stdout.write(f'- {user.username}')
        else:
            self.stdout.write(self.style.WARNING('No users found in the database.'))