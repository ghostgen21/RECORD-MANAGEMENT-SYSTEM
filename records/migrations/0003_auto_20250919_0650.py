from django.db import migrations
from django.utils import timezone

def generate_patient_ids(apps, schema_editor):
    Patient = apps.get_model('records', 'Patient')
    for patient in Patient.objects.filter(patient_id__isnull=True):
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
        ('records', '0002_alter_patient_patient_id'),
    ]

    operations = [
        migrations.RunPython(generate_patient_ids),
    ]