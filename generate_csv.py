import pandas as pd
from datetime import datetime, timedelta

# Check current CSV
try:
    df = pd.read_csv('data/doctor_schedules.csv')
    print(f'Current CSV has {len(df)} rows')
    print(f'Unique doctors: {df["doctor_name"].nunique()}')
    if len(df) >= 300:
        print('CSV already has 300+ rows, no need to regenerate')
        exit()
except:
    print('CSV not found or error reading, will generate new one')

# Define doctors and their specializations
doctors = [
    ('Dr. John Smith', 'general_dentist'),
    ('Dr. Emily Brown', 'orthodontist'),
    ('Dr. Michael Johnson', 'cardiologist'),
    ('Dr. Sarah Wilson', 'dermatologist'),
    ('Dr. David Lee', 'neurologist'),
    ('Dr. Lisa Garcia', 'pediatrician'),
    ('Dr. Robert Chen', 'ophthalmologist'),
    ('Dr. Amanda Taylor', 'psychiatrist'),
    ('Dr. James Rodriguez', 'orthopedic_surgeon'),
    ('Dr. Maria Martinez', 'gynecologist'),
    ('Dr. Kevin Thompson', 'urologist'),
    ('Dr. Rachel Adams', 'endocrinologist'),
    ('Dr. Thomas White', 'gastroenterologist'),
    ('Dr. Jennifer Davis', 'rheumatologist'),
    ('Dr. Christopher Lee', 'pulmonologist')
]

# Generate appointment slots
appointments = []
start_date = datetime(2024, 9, 5)

# Generate 300 rows
for i in range(300):
    # Cycle through doctors
    doctor_name, specialization = doctors[i % len(doctors)]
    
    # Generate date (spread across multiple days)
    day_offset = i // 20  # 20 appointments per day
    date = start_date + timedelta(days=day_offset)
    
    # Generate time slots
    hour = 8 + (i % 10)  # Hours from 8 to 17
    minute = 0 if (i % 2 == 0) else 30  # Either :00 or :30
    
    # Skip lunch hour (12:00-13:00)
    if hour == 12:
        hour = 14
    if hour > 17:
        hour = 8 + (hour - 18)
    
    time_slot = f'{date.strftime("%d-%m-%Y")} {hour:02d}:{minute:02d}'
    
    appointments.append({
        'date_slot': time_slot,
        'specialization': specialization,
        'doctor_name': doctor_name,
        'is_available': True,
        'patient_id': '',
        'patient_name': '',
        'appointment_notes': ''
    })

# Create DataFrame and save to CSV
df = pd.DataFrame(appointments)
df.to_csv('data/doctor_schedules.csv', index=False)
print(f'Generated {len(df)} appointment slots')
print(f'Unique doctors: {df["doctor_name"].nunique()}')
print(f'Date range: {df["date_slot"].min()} to {df["date_slot"].max()}')
print('CSV file updated successfully!')
