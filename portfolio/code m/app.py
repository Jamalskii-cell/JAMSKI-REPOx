from flask import Flask, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
from pathlib import Path
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

app = Flask(__name__)
root_dir = Path(__file__).resolve().parent
upload_dir = root_dir / 'uploads'
upload_dir.mkdir(exist_ok=True)

# Email configuration
SMTP_SERVER = 'smtp.gmail.com'
SMTP_PORT = 587
SENDER_EMAIL = 'jamaludeenakala@gmail.com'
SENDER_PASSWORD = 'jamskii1234'
RECEIVER_EMAIL = 'jamaludeenakala@gmail.com'

def send_admission_email(full_name, email_address, phone_number, program, olevel_path, jamb_path):
    """Send admission submission email with attachments"""
    try:
        msg = MIMEMultipart()
        msg['From'] = SENDER_EMAIL
        msg['To'] = RECEIVER_EMAIL
        msg['Subject'] = f'New Admission Application - {full_name}'

        body = f"""New Admission Application Received

--- APPLICANT DETAILS ---
Name: {full_name}
Email: {email_address}
Phone: {phone_number}
Program: {program}

--- ATTACHED DOCUMENTS ---
- O'Level Result (PDF)
- JAMB Result (PDF)

Please review the attached documents and contact the applicant at {email_address} or {phone_number}.

Best regards,
Fountain University Admissions Portal
        """

        msg.attach(MIMEText(body, 'plain'))

        # Attach O'Level file
        if olevel_path.exists():
            with open(olevel_path, 'rb') as attachment:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(attachment.read())
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', f'attachment; filename= {olevel_path.name}')
                msg.attach(part)

        # Attach JAMB file
        if jamb_path.exists():
            with open(jamb_path, 'rb') as attachment:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(attachment.read())
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', f'attachment; filename= {jamb_path.name}')
                msg.attach(part)

        # Send email
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.send_message(msg)
        server.quit()

        return True
    except Exception as e:
        print(f'Email sending failed: {e}')
        return False

@app.route('/submit-admission', methods=['POST'])
def submit_admission():
    try:
        full_name = request.form.get('fullName', '').strip()
        email_address = request.form.get('emailAddress', '').strip()
        phone_number = request.form.get('phoneNumber', '').strip()
        program = request.form.get('program', '').strip()

        olevel_file = request.files.get('olevelUpload')
        jamb_file = request.files.get('jambUpload')

        if not full_name or not email_address or not phone_number or not program:
            return jsonify({'error': 'Please complete all required fields.'}), 400

        olevel_path = None
        jamb_path = None

        if olevel_file and olevel_file.filename:
            olevel_name = secure_filename(f"{full_name}_olevel_{olevel_file.filename}")
            olevel_path = upload_dir / olevel_name
            olevel_file.save(olevel_path)
        else:
            return jsonify({'error': 'O Level result is required.'}), 400

        if jamb_file and jamb_file.filename:
            jamb_name = secure_filename(f"{full_name}_jamb_{jamb_file.filename}")
            jamb_path = upload_dir / jamb_name
            jamb_file.save(jamb_path)
        else:
            return jsonify({'error': 'JAMB result is required.'}), 400

        # Try to send email
        email_sent = send_admission_email(full_name, email_address, phone_number, program, olevel_path, jamb_path)

        # Save locally as backup
        submission = {
            'fullName': full_name,
            'emailAddress': email_address,
            'phoneNumber': phone_number,
            'program': program,
            'olevelFile': olevel_path.name if olevel_path else None,
            'jambFile': jamb_path.name if jamb_path else None,
            'emailSent': email_sent
        }

        submissions_file = root_dir / 'admissions.json'
        if submissions_file.exists():
            existing = submissions_file.read_text(encoding='utf-8')
            submissions = [] if not existing.strip() else __import__('json').loads(existing)
        else:
            submissions = []

        submissions.append(submission)
        submissions_file.write_text(__import__('json').dumps(submissions, indent=2), encoding='utf-8')

        if email_sent:
            return jsonify({'message': 'Your admission requirements have been submitted and sent to admissions@fountainuniversity.edu. Our team will contact you shortly.'})
        else:
            return jsonify({'message': 'Your application has been saved. We will review it shortly.'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/')
def home():
    return send_from_directory(root_dir, 'LEARNING.html')

@app.route('/<path:filename>')
def serve_static(filename):
    return send_from_directory(root_dir, filename)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=3000, debug=True)
