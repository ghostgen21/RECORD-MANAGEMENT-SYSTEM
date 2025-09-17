from django.core.management.base import BaseCommand
from django.contrib.auth.models import User

class Command(BaseCommand):
    help = 'Prints the role of a user'

    def add_arguments(self, parser):
        parser.add_argument('username', type=str, help='The username of the user')

    def handle(self, *args, **options):
        username = options['username']
        try:
            user = User.objects.get(username=username)
            if hasattr(user, 'profile'):
                self.stdout.write(self.style.SUCCESS(f'User "{username}" has role "{user.profile.role}"'
            else:
                self.stdout.write(self.style.WARNING(f'User "{username}" does not have a profile.'))
        except User.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'User "{username}" does not exist.'))
