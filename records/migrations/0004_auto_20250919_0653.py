from django.db import migrations
from django.utils import timezone
from django.db.models import Q

def generate_patient_ids(apps, schema_editor):
    Patient = apps.get_model('records', 'Patient')
    for patient in Patient.objects.filter(Q(patient_id__isnull=True) | Q(patient_id='')):
        current_year = timezone.now().year
        last_patient = Patient.objects.filter(
            patient_id__startswith=f'PAT-{current_year}-'
        ).order_by('-patient_id').first()

        if last_patient:
            last_number = int(last_patient.patient_id.split('-')[-1])
            new_number = last_number + 1
        else:
            new_number = 1
        
        patient.patient_id = f'PAT-{current_year}-{new_number:04d}'
        patient.save()

class Migration(migrations.Migration):

    dependencies = [
        ('records', '0003_auto_20250919_0650'),
    ]

    operations = [
        migrations.RunPython(generate_patient_ids),
    ]
