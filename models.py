from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

ROLE_TECH = 'tech_director'
ROLE_PRESIDENT = 'president'
ROLE_DOCTOR = 'doctor'
ROLE_CLERK = 'clerk'
ROLE_PATIENT = 'patient'

ROLE_CHOICES = [
    (ROLE_TECH, 'Hospital Tech Director'),
    (ROLE_PRESIDENT, 'Hospital President'),
    (ROLE_DOCTOR, 'Doctor'),
    (ROLE_CLERK, 'Admin Clerk'),
    (ROLE_PATIENT, 'Patient'),
]

SPECIALTY_CHOICES = [
    ('', 'Select Specialty (Optional)'), # Default empty choice for optional field
    ('Cardiology', 'Cardiology - Heart and cardiovascular health specialists.'),
    ('Respiratory', 'Respiratory - Lung and respiratory system care.'),
    ('Orthopedics', 'Orthopedics - Bone and joint specialists.'),
    ('Pharmacy', 'Pharmacy - Medication and prescription services.'),
    ('Physiotherapy', 'Physiotherapy - Movement and physical function specialists.'),
]

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    id_number = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(32), nullable=True)
    role = db.Column(db.String(32), nullable=False)
    specialty = db.Column(db.String(120), nullable=True)
    password_hash = db.Column(db.String(255), nullable=False) # Increased length for modern bcrypt hashes
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    patient_file = db.relationship('PatientFile', back_populates='patient', uselist=False, foreign_keys='PatientFile.patient_id')
    notes = db.relationship('Note', back_populates='doctor', lazy='dynamic')
    appointments = db.relationship('Appointment', foreign_keys='Appointment.patient_id', back_populates='patient', lazy='dynamic')
    doctor_appointments = db.relationship('Appointment', foreign_keys='Appointment.doctor_id', back_populates='doctor', lazy='dynamic')
    actions = db.relationship('ActionLog', back_populates='user', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        return self.role in {ROLE_TECH, ROLE_PRESIDENT}

    def is_tech(self):
        return self.role == ROLE_TECH

    def is_doctor(self):
        return self.role == ROLE_DOCTOR

    def is_clerk(self):
        return self.role == ROLE_CLERK

    def is_patient(self):
        return self.role == ROLE_PATIENT

    def __repr__(self):
        return f'<User {self.id_number} {self.role}>'

class PatientFile(db.Model):
    __tablename__ = 'patient_files'
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=True)
    id_number = db.Column(db.String(64), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    contact = db.Column(db.String(64), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    address = db.Column(db.String(255), nullable=True)
    emergency_contact = db.Column(db.String(128), nullable=True)
    history = db.Column(db.Text, nullable=True)
    notes_summary = db.Column(db.Text, nullable=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    patient = db.relationship('User', back_populates='patient_file', foreign_keys=[patient_id])
    created_by = db.relationship('User', foreign_keys=[created_by_id])
    notes = db.relationship('Note', back_populates='patient_file', lazy='dynamic')

    def __repr__(self):
        return f'<PatientFile {self.id_number}>'

class Note(db.Model):
    __tablename__ = 'notes'
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    patient_file_id = db.Column(db.Integer, db.ForeignKey('patient_files.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    doctor = db.relationship('User', back_populates='notes')
    patient_file = db.relationship('PatientFile', back_populates='notes')

    def __repr__(self):
        return f'<Note doctor={self.doctor_id} patient_file={self.patient_file_id}>'

class Appointment(db.Model):
    __tablename__ = 'appointments'
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    reason = db.Column(db.String(255), nullable=False)
    date_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(32), default='pending')
    clerk_response = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    patient = db.relationship('User', foreign_keys=[patient_id], back_populates='appointments')
    doctor = db.relationship('User', foreign_keys=[doctor_id], back_populates='doctor_appointments')
    
    def __repr__(self):
        return f'<Appointment {self.id} status={self.status}>'

class ActionLog(db.Model):
    __tablename__ = 'action_logs'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    action = db.Column(db.String(255), nullable=False)
    target = db.Column(db.String(255), nullable=True)
    details = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    user = db.relationship('User', back_populates='actions')

    def __repr__(self):
        return f'<ActionLog {self.action} by {self.user_id}>'
