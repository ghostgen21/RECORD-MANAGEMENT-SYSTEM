from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from api.models import Profile

class Command(BaseCommand):
    help = 'Creates a Profile for existing users who do not have one'

    def handle(self, *args, **options):
        users_without_profile = User.objects.filter(profile__isnull=True)
        if users_without_profile:
            self.stdout.write(self.style.SUCCESS('Creating profiles for the following users:'))
            for user in users_without_profile:
                Profile.objects.create(user=user, role='admin') # Default to admin role
                self.stdout.write(f'- Profile created for {user.username}')
            self.stdout.write(self.style.SUCCESS('All missing profiles created successfully.'))
        else:
            self.stdout.write(self.style.WARNING('All existing users already have a profile.'))