from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import json
from .models import Appointment, Patient, MedicalRecord, Prescription
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.decorators import login_required
from .forms import PatientForm, AppointmentForm, MedicalRecordForm, PrescriptionForm, SearchForm
from django.contrib.auth.models import User
from django.db.models import Q, Count
from django.db.models.functions import TruncMonth


@login_required
@csrf_exempt
@require_POST
def sync_data(request):
    try:
        data = json.loads(request.body)
        
        # Handle Patients
        unsynced_patients = data.get('patients', [])
        for patient_data in unsynced_patients:
            Patient.objects.update_or_create(
                patient_id=patient_data['patient_id'],
                defaults={
                    'first_name': patient_data['first_name'],
                    'last_name': patient_data['last_name'],
                    'date_of_birth': patient_data['date_of_birth'],
                    'gender': patient_data['gender'],
                    'phone_number': patient_data.get('phone_number', ''),
                    'emergency_contact': patient_data.get('emergency_contact', ''),
                    'status': patient_data.get('status', 'Active'),
                    'is_synced': True,
                }
            )

        # Handle Appointments
        unsynced_appointments = data.get('appointments', [])
        for appt_data in unsynced_appointments:
            patient = Patient.objects.get(patient_id=appt_data['patient_id'])
            doctor = User.objects.get(id=appt_data['doctor_id']) # Assuming doctor_id is sent and exists

            Appointment.objects.update_or_create(
                patient=patient,
                doctor=doctor,
                scheduled_time=appt_data['scheduled_time'],
                defaults={
                    'status': appt_data['status'],
                    'notes': appt_data.get('notes', ''),
                    'is_synced': True,
                }
            )

        return JsonResponse({'status': 'success', 'message': 'Data synced successfully'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)

@login_required
def dashboard(request):
    # Get real-time statistics from the database
    total_patients = Patient.objects.count()
    total_appointments_today = Appointment.objects.filter(scheduled_time__date=timezone.now().date()).count()
    # Example: Count upcoming appointments (next 7 days)
    upcoming_appointments = Appointment.objects.filter(
        scheduled_time__date__gte=timezone.now().date(),
        scheduled_time__date__lte=timezone.now().date() + timedelta(days=7)
    ).count()
    # Count pending syncs (optional advanced feature)
    # unsynced_records = Appointment.objects.filter(is_synced=False).count()

    # Get recent activities
    recent_patients = Patient.objects.order_by('-created_at')[:5]
    recent_appointments = Appointment.objects.order_by('-scheduled_time')[:5]
    recent_medical_records = MedicalRecord.objects.order_by('-record_date')[:5]
    recent_prescriptions = Prescription.objects.order_by('-prescription_date')[:5]

    # Pass the form and the stats to the template
    context = {
        'patient_form': PatientForm(),
        'total_patients': total_patients,
        'appointments_today': total_appointments_today,
        'upcoming_appointments': upcoming_appointments,
        'recent_patients': recent_patients,
        'recent_appointments': recent_appointments,
        'recent_medical_records': recent_medical_records,
        'recent_prescriptions': recent_prescriptions,
        # 'unsynced_records': unsynced_records,
    }
    return render(request, 'records/dashboard.html', context)

@login_required
def add_patient(request):
    if request.method == 'POST':
        form = PatientForm(request.POST)
        if form.is_valid():
            # Save the new patient to the central database
            new_patient = form.save()
            # You can add a success message here
            return redirect('dashboard') # Redirect back to the dashboard
    else:
        form = PatientForm()

    # Pass the form to the template
    return render(request, 'records/dashboard.html', {'patient_form': form})

@login_required
def add_appointment(request):
    if request.method == 'POST':
        form = AppointmentForm(request.POST)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.is_synced = False # Mark as unsynced for PWA sync logic
            appointment.save()
            return redirect('dashboard') # Redirect to dashboard after saving
    else:
        form = AppointmentForm()
    return render(request, 'records/add_appointment.html', {'form': form})

@login_required
def add_medical_record(request):
    if request.method == 'POST':
        form = MedicalRecordForm(request.POST)
        if form.is_valid():
            medical_record = form.save(commit=False)
            medical_record.is_synced = False # Mark as unsynced for PWA sync logic
            medical_record.save()
            return redirect('dashboard') # Redirect to dashboard after saving
    else:
        form = MedicalRecordForm()
    return render(request, 'records/add_medical_record.html', {'form': form})

@login_required
def add_prescription(request):
    if request.method == 'POST':
        form = PrescriptionForm(request.POST)
        if form.is_valid():
            prescription = form.save(commit=False)
            prescription.is_synced = False # Mark as unsynced for PWA sync logic
            prescription.save()
            return redirect('dashboard') # Redirect to dashboard after saving
    else:
        form = PrescriptionForm()
    return render(request, 'records/add_prescription.html', {'form': form})

@login_required
def patient_list(request):
    patients = Patient.objects.all()
    return render(request, 'records/patient_list.html', {'patients': patients})

@login_required
def appointment_list(request):
    appointments = Appointment.objects.all()
    return render(request, 'records/appointment_list.html', {'appointments': appointments})

@login_required
def medical_record_list(request):
    medical_records = MedicalRecord.objects.all()
    return render(request, 'records/medical_record_list.html', {'medical_records': medical_records})

@login_required
def prescription_list(request):
    prescriptions = Prescription.objects.all()
    return render(request, 'records/prescription_list.html', {'prescriptions': prescriptions})

from django.contrib.admin.views.decorators import staff_member_required

@staff_member_required
def admin_dashboard(request):
    """Custom admin dashboard for quick statistics and actions"""
    from django.contrib.auth.models import User
    from .models import Patient, Appointment
    
    context = {
        'total_users': User.objects.count(),
        'total_patients': Patient.objects.count(),
        'total_appointments': Appointment.objects.count(),
        'recent_patients': Patient.objects.order_by('-created_at')[:5],
    }
    return render(request, 'records/admin_dashboard.html', context)

def search_results(request):
    results = []
    form = SearchForm(request.GET or None)
    
    if form.is_valid():
        search_type = form.cleaned_data['search_type']
        query = form.cleaned_data['search_query']
        
        if search_type == 'patient':
            # Search patients by ID or name (case-insensitive)
            results = Patient.objects.filter(
                Q(patient_id__icontains=query) |
                Q(first_name__icontains=query) |
                Q(last_name__icontains=query)
            )
        elif search_type == 'doctor':
            # Search doctors by username, first name, or last name
            results = User.objects.filter(
                Q(groups__name='Doctors') & (  # Only users in Doctors group
                    Q(username__icontains=query) |
                    Q(first_name__icontains=query) |
                    Q(last_name__icontains=query)
                )
            )
    
    context = {
        'form': form,
        'results': results,
        'search_type': form['search_type'].value() or 'patient',
        'query': form['search_query'].value() or '',
    }
    return render(request, 'records/search_results.html', context)

@login_required
def patient_detail(request, patient_id):
    patient = get_object_or_404(Patient, patient_id=patient_id)
    appointments = Appointment.objects.filter(patient=patient).order_by('-scheduled_time')
    medical_records = MedicalRecord.objects.filter(patient=patient).order_by('-record_date')
    prescriptions = Prescription.objects.filter(patient=patient).order_by('-prescription_date')
    
    context = {
        'patient': patient,
        'appointments': appointments,
        'medical_records': medical_records,
        'prescriptions': prescriptions,
    }
    return render(request, 'records/patient_detail.html', context)

@login_required
def patient_edit(request, patient_id):
    patient = get_object_or_404(Patient, patient_id=patient_id)
    if request.method == 'POST':
        form = PatientForm(request.POST, instance=patient)
        if form.is_valid():
            form.save()
            return redirect('patient_detail', patient_id=patient.patient_id)
    else:
        form = PatientForm(instance=patient)
    
    context = {
        'form': form,
        'patient': patient,
    }
    return render(request, 'records/patient_edit.html', context)

@login_required
def reports_dashboard(request):
    return render(request, 'reports/dashboard.html')

@login_required
def patient_census_report(request):
    total_patients = Patient.objects.count()
    active_patients = Patient.objects.filter(status='Active').count()
    new_patients_this_month = Patient.objects.filter(created_at__month=timezone.now().month).count()
    
    context = {
        'total_patients': total_patients,
        'active_patients': active_patients,
        'new_patients_this_month': new_patients_this_month,
    }
    return render(request, 'reports/patient_census.html', context)

@login_required
def appointment_report(request):
    from django.db.models import Count, Q
    from datetime import timedelta

    today = timezone.now().date()
    start_of_week = today - timedelta(days=today.weekday())
    
    # Appointments by status
    by_status = Appointment.objects.values('status').annotate(count=Count('id'))
    
    # Daily appointments for this week
    daily_appointments = Appointment.objects.filter(
        scheduled_time__date__gte=start_of_week
    ).values('scheduled_time__date').annotate(count=Count('id')).order_by('scheduled_time__date')
    
    context = {
        'by_status': by_status,
        'daily_appointments': daily_appointments,
    }
    return render(request, 'reports/appointment_report.html', context)

@login_required
def doctor_productivity_report(request):
    from django.db.models import Count
    
    doctor_stats = Appointment.objects.values(
        'doctor__username', 
        'doctor__first_name', 
        'doctor__last_name'
    ).annotate(
        total_appointments=Count('id'),
        completed_appointments=Count('id', filter=Q(status='Completed'))
    ).order_by('-total_appointments')
    
    context = {'doctor_stats': doctor_stats}
    return render(request, 'reports/doctor_productivity.html', context)

@login_required
def registration_trend_report(request):
    from django.db.models.functions import TruncMonth
    from django.db.models import Count
    
    # Monthly registration trend
    monthly_trend = Patient.objects.annotate(
        month=TruncMonth('created_at')
    ).values('month').annotate(
        count=Count('id')
    ).order_by('month')
    
    context = {'monthly_trend': monthly_trend}
    return render(request, 'reports/registration_trend.html', context)
