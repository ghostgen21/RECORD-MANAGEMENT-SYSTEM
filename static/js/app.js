let db;
const DB_NAME = 'HospitalHIS';
const DB_VERSION = 1;
const APPOINTMENT_STORE = 'appointments';
const PATIENT_STORE = 'patients'; // New constant

// 1. Initialize IndexedDB for offline storage
function initDatabase() {
    const request = indexedDB.open(DB_NAME, DB_VERSION);

    request.onupgradeneeded = function(event) {
        db = event.target.result;
        // Create object store for appointments if it doesn't exist
        if (!db.objectStoreNames.contains(APPOINTMENT_STORE)) {
            const store = db.createObjectStore(APPOINTMENT_STORE, { keyPath: 'localId', autoIncrement: true });
            store.createIndex('patient_id', 'patient_id', { unique: false });
            store.createIndex('isSynced', 'isSynced', { unique: false });
        }
        // Create 'patients' object store
        if (!db.objectStoreNames.contains(PATIENT_STORE)) {
            const store = db.createObjectStore(PATIENT_STORE, { keyPath: 'localId', autoIncrement: true });
            store.createIndex('patient_id', 'patient_id', { unique: true }); // patient_id should be unique
            store.createIndex('isSynced', 'isSynced', { unique: false });
        }
        // Create stores for Prescriptions, etc.
    };

    request.onsuccess = function(event) {
        db = event.target.result;
        console.log("IndexedDB initialized successfully.");
        checkNetworkStatus();
    };

    request.onerror = function(event) {
        console.error("IndexedDB error:", event.target.error);
    };
}

// 2. Network Status Check and UI Update (Updated for Bootstrap)
function checkNetworkStatus() {
    const statusElement = document.getElementById('network-status');
    const statusIcon = document.querySelector('.network-status-icon');

    if (navigator.onLine) {
        statusElement.textContent = 'Online';
        statusElement.classList.add('network-status-online');
        statusElement.classList.remove('network-status-offline');
        statusIcon.classList.add('text-success');
        statusIcon.classList.remove('text-danger');
        syncLocalData(); // Try to sync when coming back online
    } else {
        statusElement.textContent = 'Offline';
        statusElement.classList.add('network-status-offline');
        statusElement.classList.remove('network-status-online');
        statusIcon.classList.add('text-danger');
        statusIcon.classList.remove('text-success');
    }
}
window.addEventListener('online', checkNetworkStatus);
window.addEventListener('offline', checkNetworkStatus);

// 3. Function to save data OFFLINE
function saveAppointmentOffline(appointmentData) {
    if (!db) return Promise.reject("Database not initialized");

    appointmentData.isSynced = false; // Mark as unsynced
    const transaction = db.transaction([APPOINTMENT_STORE], 'readwrite');
    const store = transaction.objectStore(APPOINTMENT_STORE);
    return store.add(appointmentData);
}

// You need a new function to save a patient (not just an appointment)
function savePatientOffline(patientData) {
    if (!db) return Promise.reject("Database not initialized");

    patientData.isSynced = false;
    const transaction = db.transaction([PATIENT_STORE], 'readwrite'); // Use PATIENT_STORE
    const store = transaction.objectStore(PATIENT_STORE);
    return store.add(patientData);
}

// Helper function to mark records as synced in IndexedDB
function markAsSynced(syncedRecords, storeName) { // Added storeName parameter
    const transaction = db.transaction([storeName], 'readwrite'); // Use storeName
    const store = transaction.objectStore(storeName); // Use storeName
    syncedRecords.forEach(record => {
        record.isSynced = true;
        store.put(record); // Update the record
    });
    console.log(`Records marked as synced in ${storeName} IndexedDB.`);
}

// 4. Function to SYNC data when online
async function syncLocalData() { // Made async
    if (!db || !navigator.onLine) return;

    await syncPatients(); // Sync patients first
    // await syncMedicalRecords(); // To be implemented
    // await syncPrescriptions(); // To be implemented

    const transaction = db.transaction([APPOINTMENT_STORE], 'readonly');
    const store = transaction.objectStore(APPOINTMENT_STORE);
    const index = store.index('isSynced');
    const request = index.getAll(false); // Get all unsynced records

    request.onsuccess = async function() {
        const unsyncedAppointments = request.result;
        if (unsyncedAppointments.length === 0) return;

        try {
            // Send data to Django backend
            const response = await fetch('/api/sync/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ appointments: unsyncedAppointments }),
            });

            const result = await response.json();
            if (result.status === 'success') {
                console.log('Appointments Sync successful!');
                // Mark records as synced in IndexedDB
                markAsSynced(unsyncedAppointments, APPOINTMENT_STORE); // Pass store name
            } else {
                console.error('Appointments Sync failed:', result.message);
            }
        } catch (error) {
            console.error('Fetch error during appointments sync:', error);
        }
    };
}

// Function to sync patients
async function syncPatients() {
    const transaction = db.transaction([PATIENT_STORE], 'readonly');
    const store = transaction.objectStore(PATIENT_STORE);
    const index = store.index('isSynced');
    const request = index.getAll(false); // Get all unsynced records

    request.onsuccess = async function() {
        const unsyncedPatients = request.result;
        if (unsyncedPatients.length === 0) return;

        try {
            const response = await fetch('/api/sync/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ patients: unsyncedPatients }),
            });

            const result = await response.json();
            if (result.status === 'success') {
                console.log('Patients Sync successful!');
                markAsSynced(unsyncedPatients, PATIENT_STORE); // Pass store name
            } else {
                console.error('Patients Sync failed:', result.message);
            }
        } catch (error) {
            console.error('Fetch error during patients sync:', error);
        }
    };
}

// Helper function to get form data
function getFormData(formId) {
    const form = document.getElementById(formId);
    const formData = new FormData(form);
    const data = {};
    for (let [key, value] of formData.entries()) {
        data[key] = value;
    }
    return data;
}

// 5. Example function called from the HTML button
function registerPatient() {
    const patientData = getFormData('patientForm'); // Get data from the patient form
    patientData.patient_id = 'PAT' + Date.now(); // Generate a unique patient_id for offline record

    // For now, we are saving patient data as an appointment for simplicity in sync logic.
    // In a real app, you'd have separate stores and sync logic for different models.
    const testAppointment = {
        patient_id: patientData.patient_id,
        first_name: patientData.first_name,
        last_name: patientData.last_name,
        date_of_birth: patientData.date_of_birth,
        gender: patientData.gender,
        phone_number: patientData.phone_number,
        emergency_contact: patientData.emergency_contact || '', // Assuming it might be missing
        status: patientData.status || 'Active', // Assuming it might be missing
        doctor_id: 1, // Placeholder, as doctor is not in patient form
        scheduled_time: new Date().toISOString(), // Placeholder
        notes: 'Created while offline via form'
    };

    saveAppointmentOffline(testAppointment).then(() => {
        alert('Patient appointment saved locally!');
        document.getElementById('patientForm').reset(); // Clear the form
    }).catch(err => {
        alert('Error saving locally: ' + err);
    });
}

// Add an event listener to the form to catch submissions
document.getElementById('patientForm').addEventListener('submit', function(event) {
    if (!navigator.onLine) {
        // If we are offline, prevent the normal form submission
        event.preventDefault();
        // Capture the form data
        const formData = new FormData(event.target);
        const patientData = Object.fromEntries(formData.entries());
        patientData.patient_id = 'PAT' + Date.now(); // Generate a unique patient_id for offline record

        // Save it offline using your existing function
        savePatientOffline(patientData).then(() => {
            alert('Patient saved locally! Will sync when online.');
            event.target.reset(); // Clear the form
        }).catch(err => {
            alert('Error saving locally: ' + err);
        });
    }
    // If online, the form submits normally to Django
});

// Initialize the app when the page loads
window.onload = initDatabase;