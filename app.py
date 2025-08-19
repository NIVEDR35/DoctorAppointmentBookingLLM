from flask import Flask, render_template, request, jsonify
from agent import DoctorAppointmentAgent
import os

app = Flask(__name__)

# Initialize the agent
try:
    agent = DoctorAppointmentAgent()
    print("✅ Doctor Appointment Agent initialized successfully!")
except Exception as e:
    print(f"❌ Error initializing agent: {e}")
    agent = None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    try:
        if not agent:
            return jsonify({'error': 'Agent not initialized properly'}), 500
            
        data = request.get_json()
        if not data or 'message' not in data:
            return jsonify({'error': 'No message provided'}), 400
        
        user_input = data['message'].strip()
        if not user_input:
            return jsonify({'error': 'Empty message'}), 400
        
        # Process the input through the agent
        response = agent.process_input(user_input)
        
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
        'agent_initialized': agent is not None,
        'csv_file_exists': os.path.exists('data/doctor_schedules.csv')
    })

if __name__ == '__main__':
    print("🏥 Starting Doctor Appointment System...")
    print("📊 CSV file exists:", os.path.exists('data/doctor_schedules.csv'))
    print("🤖 Agent initialized:", agent is not None)
    print("🌐 Server starting on http://127.0.0.1:5000")
    app.run(debug=True, host='127.0.0.1', port=5000)
