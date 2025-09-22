from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User

class Patient(models.Model):
    PATIENT_STATUS = (('Active', 'Active'), ('Inactive', 'Inactive'))
    patient_id = models.CharField(max_length=20, unique=True, blank=True, editable=False)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=10)
    phone_number = models.CharField(max_length=15, blank=True)
    emergency_contact = models.CharField(max_length=15, blank=True)
    status = models.CharField(max_length=10, choices=PATIENT_STATUS, default='Active')
    created_at = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)
    is_synced = models.BooleanField(default=True) # Added for sync logic

    def save(self, *args, **kwargs):
        # Generate the ID only when the object is first created (not on every save)
        if not self.patient_id:
            current_year = timezone.now().year
            # Find the highest ID for this year
            last_patient = Patient.objects.filter(
                patient_id__startswith=f'PAT-{current_year}-'
            ).order_by('-patient_id').first()

            if last_patient:
                # Extract the number part and increment it
                last_number = int(last_patient.patient_id.split('-')[-1])
                new_number = last_number + 1
            else:
                # This is the first patient of the year
                new_number = 1

            # Format the new ID (e.g., PAT-2025-0001)
            self.patient_id = f'PAT-{current_year}-{new_number:04d}'

        # Call the original save method
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.patient_id} - {self.first_name} {self.last_name}"

class Appointment(models.Model):
    STATUS_CHOICES = (('Scheduled', 'Scheduled'), ('Completed', 'Completed'), ('Cancelled', 'Cancelled'))
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE)
    doctor = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'groups__name': 'Doctors'})
    scheduled_time = models.DateTimeField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Scheduled')
    notes = models.TextField(blank=True)
    is_synced = models.BooleanField(default=True)

    def __str__(self):
        return f"Appointment for {self.patient} with Dr. {self.doctor.last_name}"

class MedicalRecord(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE)
    doctor = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'groups__name': 'Doctors'})
    record_date = models.DateTimeField(auto_now_add=True)
    diagnosis = models.TextField()
    treatment = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    is_synced = models.BooleanField(default=True)

    def __str__(self):
        return f"Medical Record for {self.patient} on {self.record_date.strftime('%Y-%m-%d')}"

class Prescription(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE)
    doctor = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'groups__name': 'Doctors'})
    medication = models.CharField(max_length=200)
    dosage = models.CharField(max_length=100)
    instructions = models.TextField()
    prescription_date = models.DateTimeField(auto_now_add=True)
    is_synced = models.BooleanField(default=True)

    def __str__(self):
        return f"Prescription for {self.patient}: {self.medication}"