import csv
from datetime import datetime, timedelta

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
    
    appointments.append([
        time_slot,
        specialization,
        doctor_name,
        'True',
        '',
        '',
        ''
    ])

# Write to CSV file
with open('data/doctor_schedules.csv', 'w', newline='', encoding='utf-8') as csvfile:
    writer = csv.writer(csvfile)
    
    # Write header
    writer.writerow(['date_slot', 'specialization', 'doctor_name', 'is_available', 'patient_id', 'patient_name', 'appointment_notes'])
    
    # Write data
    writer.writerows(appointments)

print(f'Generated {len(appointments)} appointment slots')
print(f'Unique doctors: {len(doctors)}')
print(f'Date range: {appointments[0][0]} to {appointments[-1][0]}')
print('CSV file created successfully!')

# Show sample data
print('\nSample appointments:')
for i in range(min(5, len(appointments))):
    print(f'{appointments[i][0]} - {appointments[i][2]} ({appointments[i][1]})')
