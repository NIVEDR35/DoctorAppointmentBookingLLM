from flask import Flask, render_template, request, jsonify
import csv
import os
import re

app = Flask(__name__)

DATA_FILE = 'data/doctor_schedules.csv'

class SimpleCSVManager:
    def __init__(self):
        pass
    
    def _read_csv(self):
        """Read CSV file and return list of dictionaries"""
        appointments = []
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    # Convert string 'True'/'False' to boolean
                    row['is_available'] = row['is_available'].lower() == 'true'
                    appointments.append(row)
        return appointments
    
    def _write_csv(self, appointments):
        """Write list of dictionaries to CSV file"""
        if appointments:
            with open(DATA_FILE, 'w', newline='', encoding='utf-8') as file:
                fieldnames = ['date_slot', 'specialization', 'doctor_name', 'is_available', 'patient_id', 'patient_name', 'appointment_notes']
                writer = csv.DictWriter(file, fieldnames=fieldnames)
                writer.writeheader()
                for appointment in appointments:
                    # Convert boolean to string for CSV
                    appointment_copy = appointment.copy()
                    appointment_copy['is_available'] = str(appointment_copy['is_available'])
                    writer.writerow(appointment_copy)
    
    def get_available_slots(self):
        """Get available appointment slots"""
        appointments = self._read_csv()
        available_slots = [apt for apt in appointments if apt['is_available']]
        return available_slots[:10]  # Return first 10 available slots
    
    def book_appointment(self, date_slot, doctor_name, patient_name, patient_id="", appointment_notes=""):
        """Book an appointment"""
        appointments = self._read_csv()
        
        for i, appointment in enumerate(appointments):
            if (appointment['date_slot'] == date_slot and 
                appointment['doctor_name'] == doctor_name and 
                appointment['is_available']):
                
                # Book the appointment
                appointments[i]['is_available'] = False
                appointments[i]['patient_id'] = patient_id or f"P{i+1}"
                appointments[i]['patient_name'] = patient_name
                appointments[i]['appointment_notes'] = appointment_notes
                
                # Save back to CSV
                self._write_csv(appointments)
                
                return True, f"✅ Appointment booked successfully!\nPatient: {patient_name}\nDoctor: {doctor_name}\nDate & Time: {date_slot}\nPatient ID: {appointments[i]['patient_id']}"
        
        return False, f"❌ Slot {date_slot} with {doctor_name} is not available or doesn't exist."
    
    def cancel_appointment(self, patient_name):
        """Cancel an appointment"""
        appointments = self._read_csv()
        
        for i, appointment in enumerate(appointments):
            if appointment['patient_name'].lower() == patient_name.lower() and not appointment['is_available']:
                appointment_details = appointment.copy()
                
                # Cancel the appointment
                appointments[i]['is_available'] = True
                appointments[i]['patient_id'] = ""
                appointments[i]['patient_name'] = ""
                appointments[i]['appointment_notes'] = ""
                
                self._write_csv(appointments)
                return True, f"✅ Appointment cancelled successfully!\nCancelled: {appointment_details['date_slot']} with {appointment_details['doctor_name']} for {patient_name}"
        
        return False, f"❌ No existing appointment found for {patient_name}."

# Initialize CSV manager
csv_manager = SimpleCSVManager()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    try:
        data = request.get_json()
        print(f"Received data: {data}")  # Debug log
        
        if not data or 'message' not in data:
            return jsonify({'error': 'No message provided'}), 400
        
        user_input = data['message']
        if not user_input or not user_input.strip():
            return jsonify({'error': 'Empty message'}), 400
        
        user_input_lower = user_input.strip().lower()
        print(f"Processing input: {user_input_lower}")  # Debug log
        
        response = ""
        
        # Simple intent detection and response
        if any(word in user_input_lower for word in ["available", "slots", "free", "check", "see", "show", "list"]):
            print("Detected: Show available slots")  # Debug log
            # Show available appointments
            available_slots = csv_manager.get_available_slots()
            if available_slots:
                response = "📅 Here are the available appointment slots:\n\n"
                for slot in available_slots:
                    specialization = slot['specialization'].replace('_', ' ').title()
                    response += f"• {slot['date_slot']} with {slot['doctor_name']} ({specialization})\n"
                response += "\n💡 To book an appointment, please say:\n'Book appointment with [Doctor Name] on [Date Time] for [Your Name]'"
            else:
                response = "❌ No available slots found."
        
        elif any(word in user_input_lower for word in ["book", "schedule", "appointment", "reserve"]):
            print("Detected: Book appointment")  # Debug log
            # Try to extract booking information
            name_match = re.search(r'for (\w+(?:\s+\w+)*)', user_input_lower)
            doctor_match = re.search(r'with (dr\.?\s+\w+(?:\s+\w+)*)', user_input_lower)
            date_match = re.search(r'on (\d{2}-\d{2}-\d{4}\s+\d{2}:\d{2})', user_input)
            
            if name_match and doctor_match and date_match:
                patient_name = name_match.group(1).title()
                doctor_name = doctor_match.group(1).title()
                date_slot = date_match.group(1)
                
                success, message = csv_manager.book_appointment(date_slot, doctor_name, patient_name)
                response = message
            else:
                response = "📝 To book an appointment, please provide:\n• Doctor name (e.g., 'with Dr. John Smith')\n• Date and time (e.g., 'on 05-09-2024 08:00')\n• Your name (e.g., 'for John Doe')\n\n📋 Example: 'Book appointment with Dr. John Smith on 05-09-2024 08:00 for John Doe'"
        
        elif any(word in user_input_lower for word in ["cancel", "delete", "remove"]):
            print("Detected: Cancel appointment")  # Debug log
            # Try to extract patient name for cancellation
            name_match = re.search(r'for (\w+(?:\s+\w+)*)', user_input_lower)
            if not name_match:
                name_match = re.search(r'cancel (\w+(?:\s+\w+)*)', user_input_lower)
            
            if name_match:
                patient_name = name_match.group(1).title()
                success, message = csv_manager.cancel_appointment(patient_name)
                response = message
            else:
                response = "❌ To cancel an appointment, please provide your name.\n📋 Example: 'Cancel appointment for John Doe'"
        
        else:
            response = """🏥 Welcome to the Doctor Appointment System!

I can help you with:
• 📅 Check available appointment slots - say "show available slots"
• 📝 Book new appointments - say "book appointment with [Doctor] on [Date Time] for [Name]"
• ❌ Cancel appointments - say "cancel appointment for [Name]"

What would you like to do today?"""
        
        print(f"Sending response: {response}")  # Debug log
        
        return jsonify({
            'response': response,
            'status': 'success'
        })
        
    except Exception as e:
        print(f"Error in chat endpoint: {e}")
        return jsonify({
            'error': f'An error occurred: {str(e)}',
            'status': 'error'
        }), 500

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'csv_file_exists': os.path.exists(DATA_FILE)
    })

if __name__ == '__main__':
    print("🏥 Starting Doctor Appointment System...")
    print("📊 CSV file exists:", os.path.exists(DATA_FILE))
    print("🌐 Server starting on http://127.0.0.1:5000")
    app.run(debug=True, host='127.0.0.1', port=5000)
