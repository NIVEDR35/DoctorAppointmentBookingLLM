import csv
import os
from typing import List, Dict, Any, TypedDict
from langchain.llms import OpenAI
from langchain.tools import Tool
from langgraph.graph import StateGraph, END
import json
import re

DATA_FILE = 'data/doctor_schedules.csv'

class ConversationState(TypedDict):
    user_input: str
    messages: List[tuple]
    intent: str
    booking_successful: bool
    current_data: List[Dict[str, Any]]
    extracted_info: Dict[str, str]

class CSVTools:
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
                    appointment['is_available'] = str(appointment['is_available'])
                    writer.writerow(appointment)
    
    def read_available_slots(self, query: str = "") -> str:
        """Read available doctor slots from CSV file"""
        try:
            appointments = self._read_csv()
            available_slots = [apt for apt in appointments if apt['is_available']]
            
            if not available_slots:
                return "No available slots found."
            
            # Format the available slots nicely
            result = "Available Appointments:\n"
            for slot in available_slots[:10]:  # Show first 10 slots
                specialization = slot['specialization'].replace('_', ' ').title()
                result += f"- {slot['date_slot']} with {slot['doctor_name']} ({specialization})\n"
            
            if len(available_slots) > 10:
                result += f"... and {len(available_slots) - 10} more available slots"
            
            return result
        except Exception as e:
            return f"Error reading schedule: {str(e)}"
    
    def book_appointment(self, date_slot: str, doctor_name: str, patient_name: str, patient_id: str = "", appointment_notes: str = "") -> str:
        """Book an appointment by updating the CSV file"""
        try:
            appointments = self._read_csv()
            
            # Find the specific slot
            for i, appointment in enumerate(appointments):
                if (appointment['date_slot'] == date_slot and 
                    appointment['doctor_name'] == doctor_name and 
                    appointment['is_available']):
                    
                    # Book the appointment
                    appointments[i]['is_available'] = False
                    appointments[i]['patient_id'] = patient_id or f"P{i}"
                    appointments[i]['patient_name'] = patient_name
                    appointments[i]['appointment_notes'] = appointment_notes
                    
                    # Save back to CSV
                    self._write_csv(appointments)
                    
                    return f"✅ Appointment booked successfully!\nPatient: {patient_name}\nDoctor: {doctor_name}\nDate & Time: {date_slot}\nPatient ID: {appointments[i]['patient_id']}"
            
            return f"Slot {date_slot} with {doctor_name} is not available or doesn't exist."
        except Exception as e:
            return f"Error booking appointment: {str(e)}"
    
    def edit_appointment(self, patient_name: str, new_date_slot: str = "", new_doctor_name: str = "", new_notes: str = "") -> str:
        """Edit an existing appointment"""
        try:
            appointments = self._read_csv()
            
            # Find existing appointment
            old_appointment_index = -1
            for i, appointment in enumerate(appointments):
                if appointment['patient_name'] == patient_name and not appointment['is_available']:
                    old_appointment_index = i
                    break
            
            if old_appointment_index == -1:
                return f"No existing appointment found for {patient_name}."
            
            old_appointment = appointments[old_appointment_index]
            
            # If changing date/doctor, need to free old slot and book new one
            if new_date_slot or new_doctor_name:
                # Free the old slot
                appointments[old_appointment_index]['is_available'] = True
                appointments[old_appointment_index]['patient_id'] = ""
                appointments[old_appointment_index]['patient_name'] = ""
                appointments[old_appointment_index]['appointment_notes'] = ""
                
                # Find new slot
                target_date = new_date_slot or old_appointment['date_slot']
                target_doctor = new_doctor_name or old_appointment['doctor_name']
                
                new_slot_index = -1
                for i, appointment in enumerate(appointments):
                    if (appointment['date_slot'] == target_date and 
                        appointment['doctor_name'] == target_doctor and 
                        appointment['is_available']):
                        new_slot_index = i
                        break
                
                if new_slot_index == -1:
                    # Restore old appointment if new slot not available
                    appointments[old_appointment_index]['is_available'] = False
                    appointments[old_appointment_index]['patient_id'] = old_appointment['patient_id']
                    appointments[old_appointment_index]['patient_name'] = patient_name
                    appointments[old_appointment_index]['appointment_notes'] = old_appointment['appointment_notes']
                    return f"New slot {target_date} with {target_doctor} is not available. Appointment unchanged."
                
                # Book the new slot
                appointments[new_slot_index]['is_available'] = False
                appointments[new_slot_index]['patient_id'] = old_appointment['patient_id']
                appointments[new_slot_index]['patient_name'] = patient_name
                appointments[new_slot_index]['appointment_notes'] = new_notes or old_appointment['appointment_notes']
                
                self._write_csv(appointments)
                return f"✅ Appointment updated successfully!\nPatient: {patient_name}\nNew Date & Time: {target_date}\nNew Doctor: {target_doctor}"
            
            # Just updating notes
            elif new_notes:
                appointments[old_appointment_index]['appointment_notes'] = new_notes
                self._write_csv(appointments)
                return f"✅ Appointment notes updated for {patient_name}."
            
            return "No changes specified for the appointment."
        except Exception as e:
            return f"Error editing appointment: {str(e)}"
    
    def cancel_appointment(self, patient_name: str) -> str:
        """Cancel an existing appointment"""
        try:
            appointments = self._read_csv()
            
            # Find existing appointment
            for i, appointment in enumerate(appointments):
                if appointment['patient_name'] == patient_name and not appointment['is_available']:
                    appointment_details = appointment.copy()
                    
                    # Cancel the appointment (make slot available again)
                    appointments[i]['is_available'] = True
                    appointments[i]['patient_id'] = ""
                    appointments[i]['patient_name'] = ""
                    appointments[i]['appointment_notes'] = ""
                    
                    self._write_csv(appointments)
                    return f"✅ Appointment cancelled successfully!\nCancelled: {appointment_details['date_slot']} with {appointment_details['doctor_name']} for {patient_name}"
            
            return f"No existing appointment found for {patient_name}."
        except Exception as e:
            return f"Error cancelling appointment: {str(e)}"

class DoctorAppointmentAgent:
    def __init__(self):
        self.csv_tools = CSVTools()
        self.workflow = self._build_workflow()
        self.app = self.workflow.compile()

    def _build_workflow(self):
        workflow = StateGraph(ConversationState)

        # Add nodes
        workflow.add_node("start", self.start_node)
        workflow.add_node("information", self.information_node)
        workflow.add_node("booking", self.booking_node)
        workflow.add_node("editing", self.editing_node)
        workflow.add_node("end", self.end_node)

        # Add edges
        workflow.add_conditional_edges("start", self.route_from_start)
        workflow.add_conditional_edges("information", self.route_from_information)
        workflow.add_conditional_edges("booking", self.route_from_booking)
        workflow.add_conditional_edges("editing", self.route_from_editing)

        # Set entry point
        workflow.set_entry_point("start")

        return workflow

    def start_node(self, state: ConversationState) -> ConversationState:
        """Initial node to understand user intent"""
        user_input = state["user_input"].lower()
        
        # Simple intent detection
        if any(word in user_input for word in ["book", "schedule", "appointment", "reserve"]):
            state["intent"] = "booking"
        elif any(word in user_input for word in ["edit", "change", "modify", "update", "reschedule"]):
            state["intent"] = "editing"
        elif any(word in user_input for word in ["cancel", "delete", "remove"]):
            state["intent"] = "cancel"
        elif any(word in user_input for word in ["available", "slots", "free", "check", "see", "show", "list"]):
            state["intent"] = "information"
        else:
            state["intent"] = "information"  # Default to showing information
        
        welcome_msg = "Welcome to the Doctor Appointment System! I can help you check availability, book, edit, or cancel appointments."
        state["messages"].append(("assistant", welcome_msg))
        
        return state

    def information_node(self, state: ConversationState) -> ConversationState:
        """Node to provide information about available slots"""
        try:
            available_slots = self.csv_tools.read_available_slots()
            response = f"Here are the available appointment slots:\n\n{available_slots}\n\nWould you like to book any of these appointments?"
            state["messages"].append(("assistant", response))
        except Exception as e:
            error_msg = f"Sorry, I couldn't retrieve the appointment information. Error: {str(e)}"
            state["messages"].append(("assistant", error_msg))
        
        return state

    def booking_node(self, state: ConversationState) -> ConversationState:
        """Node to handle appointment booking"""
        user_input = state["user_input"]
        
        # Try to extract booking information from user input
        extracted_info = self._extract_booking_info(user_input)
        
        if all(extracted_info.get(key) for key in ["date_slot", "doctor_name", "patient_name"]):
            # We have enough info to book
            result = self.csv_tools.book_appointment(
                extracted_info['date_slot'],
                extracted_info['doctor_name'],
                extracted_info['patient_name'],
                extracted_info.get('patient_id', ''),
                extracted_info.get('notes', '')
            )
            state["messages"].append(("assistant", result))
            
            if "successfully" in result:
                state["booking_successful"] = True
        else:
            # Ask for missing information
            missing_info = []
            if not extracted_info.get("patient_name"):
                missing_info.append("your name")
            if not extracted_info.get("date_slot"):
                missing_info.append("preferred date and time")
            if not extracted_info.get("doctor_name"):
                missing_info.append("doctor name")
            
            response = f"To book your appointment, I need the following information: {', '.join(missing_info)}. Please provide these details."
            state["messages"].append(("assistant", response))
        
        return state

    def editing_node(self, state: ConversationState) -> ConversationState:
        """Node to handle appointment editing"""
        user_input = state["user_input"]
        
        # Try to extract editing information
        extracted_info = self._extract_editing_info(user_input)
        
        if extracted_info.get("patient_name"):
            if extracted_info.get("action") == "cancel":
                # Handle cancellation
                result = self.csv_tools.cancel_appointment(extracted_info['patient_name'])
            else:
                # Handle editing
                result = self.csv_tools.edit_appointment(
                    extracted_info['patient_name'],
                    extracted_info.get('new_date_slot', ''),
                    extracted_info.get('new_doctor_name', ''),
                    extracted_info.get('new_notes', '')
                )
            state["messages"].append(("assistant", result))
        else:
            response = "To edit or cancel an appointment, I need your name. Please provide your name so I can find your existing appointment."
            state["messages"].append(("assistant", response))
        
        return state

    def end_node(self, state: ConversationState) -> ConversationState:
        """Final node to end conversation"""
        response = "Thank you for using the Doctor Appointment System! Is there anything else I can help you with?"
        state["messages"].append(("assistant", response))
        return state

    def route_from_start(self, state: ConversationState) -> str:
        """Route from start node based on intent"""
        intent = state["intent"]
        if intent == "booking":
            return "booking"
        elif intent == "editing" or intent == "cancel":
            return "editing"
        elif intent == "information":
            return "information"
        else:
            return "information"

    def route_from_information(self, state: ConversationState) -> str:
        """Route from information node"""
        user_input = state["user_input"].lower()
        if any(word in user_input for word in ["book", "yes", "schedule"]):
            return "booking"
        else:
            return "end"

    def route_from_booking(self, state: ConversationState) -> str:
        """Route from booking node"""
        return "end"

    def route_from_editing(self, state: ConversationState) -> str:
        """Route from editing node"""
        return "end"

    def _extract_booking_info(self, user_input: str) -> Dict[str, str]:
        """Extract booking information from user input"""
        info = {}
        
        # Try to extract patient name (look for "my name is" or "I'm")
        name_patterns = [
            r"my name is (\w+(?:\s+\w+)*)",
            r"i'm (\w+(?:\s+\w+)*)",
            r"name:\s*(\w+(?:\s+\w+)*)",
            r"patient:\s*(\w+(?:\s+\w+)*)"
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, user_input.lower())
            if match:
                info["patient_name"] = match.group(1).title()
                break
        
        # Try to extract date/time
        date_patterns = [
            r"(\d{2}-\d{2}-\d{4}\s+\d{2}:\d{2})",
            r"on (\d{2}-\d{2}-\d{4})",
            r"at (\d{2}:\d{2})"
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, user_input)
            if match:
                info["date_slot"] = match.group(1)
                break
        
        # Try to extract doctor name
        doctor_patterns = [
            r"dr\.?\s+(\w+(?:\s+\w+)*)",
            r"doctor\s+(\w+(?:\s+\w+)*)"
        ]
        
        for pattern in doctor_patterns:
            match = re.search(pattern, user_input.lower())
            if match:
                info["doctor_name"] = f"Dr. {match.group(1).title()}"
                break
        
        return info

    def _extract_editing_info(self, user_input: str) -> Dict[str, str]:
        """Extract editing information from user input"""
        info = {}
        
        # Extract patient name
        name_patterns = [
            r"my name is (\w+(?:\s+\w+)*)",
            r"i'm (\w+(?:\s+\w+)*)",
            r"for (\w+(?:\s+\w+)*)",
            r"patient:\s*(\w+(?:\s+\w+)*)"
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, user_input.lower())
            if match:
                info["patient_name"] = match.group(1).title()
                break
        
        # Extract new date/time if mentioned
        if "change" in user_input.lower() or "reschedule" in user_input.lower():
            date_patterns = [
                r"to (\d{2}-\d{2}-\d{4}\s+\d{2}:\d{2})",
                r"new time (\d{2}-\d{2}-\d{4}\s+\d{2}:\d{2})"
            ]
            
            for pattern in date_patterns:
                match = re.search(pattern, user_input)
                if match:
                    info["new_date_slot"] = match.group(1)
                    break
        
        # Check if it's a cancellation
        if any(word in user_input.lower() for word in ["cancel", "delete", "remove"]):
            info["action"] = "cancel"
        
        return info

    def process_input(self, user_input: str) -> str:
        """Process user input and return response"""
        try:
            initial_state = ConversationState(
                user_input=user_input,
                messages=[("user", user_input)],
                intent="unknown",
                booking_successful=False,
                current_data=[],
                extracted_info={}
            )
            
            result = self.app.invoke(initial_state)
            
            # Return the last assistant message
            assistant_messages = [msg[1] for msg in result["messages"] if msg[0] == "assistant"]
            return assistant_messages[-1] if assistant_messages else "I'm sorry, I couldn't process your request."
            
        except Exception as e:
            return f"I apologize, but I encountered an error: {str(e)}. Please try again."
