from django.core.management.base import BaseCommand
from app.models import Prefix, JobPosition, Profile, User

class Command(BaseCommand):
    help = 'Create initial data for the application'

    def handle(self, *args, **options):

        prefix, created = Prefix.objects.get_or_create(code='000',
                                                       country='Venezuela',
                                                       company='XXX',)
        created = Prefix.objects.get_or_create(code='416',
                                                       country='Venezuela',
                                                       company='Movilnet',)
        created = Prefix.objects.get_or_create(code='426',
                                                       country='Venezuela',
                                                       company='Movilnet',)
        created = Prefix.objects.get_or_create(code='414',
                                                       country='Venezuela',
                                                       company='Movistar',)
        created = Prefix.objects.get_or_create(code='424',
                                                       country='Venezuela',
                                                       company='Movistar')
        created = Prefix.objects.get_or_create(code='412',
                                                       country='Venezuela',
                                                       company='Digitel')
        created = Prefix.objects.get_or_create(code='422',
                                                       country='Venezuela',
                                                       company='Digitel')
        if created:
            self.stdout.write(self.style.SUCCESS('Prefijo creado exitosamente'))

        job_position, created = JobPosition.objects.get_or_create(name='Superadministrador', description='Superadministrador del sistema')
        created = JobPosition.objects.get_or_create(name='Administrador', description='Administrador del sistema')
        created = JobPosition.objects.get_or_create(name='Almacenista', description='Encargado del almacen')
        created = JobPosition.objects.get_or_create(name='Cajero', description='Encargado de las ventas y cobros')
        if created:
            self.stdout.write(self.style.SUCCESS('Puesto de Trabajo creado exitosamente'))

        profile, created = Profile.objects.get_or_create(
            identity_card='0000000',
            last_name='XXX',
            gender='M',
            prefix=prefix,
            contact_phone='0000000',
            address='XXX'
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Perfil creado exitosamente'))

        user, created = User.objects.get_or_create(
            username='admin',
            email='admin@example.com',
            is_staff=True,
            is_superuser=True,
            profile=profile,
            job_position=job_position
        )
        if created:
            user.set_password('Admin1234.*')
            user.save()
            self.stdout.write(self.style.SUCCESS('Usuario creado exitosamente'))