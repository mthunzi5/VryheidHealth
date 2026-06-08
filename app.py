import os
from functools import wraps
from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_login import LoginManager, login_user, logout_user, current_user, login_required
from flask_bcrypt import Bcrypt
from config import Config
from models import db, User, ROLE_TECH, ROLE_PRESIDENT, ROLE_DOCTOR, ROLE_CLERK, ROLE_PATIENT, PatientFile, Note, Appointment, ActionLog
from forms import LoginForm, RegisterForm, UserForm, PatientFileForm, NoteForm, AppointmentForm, AppointmentActionForm, SearchForm, DeletePasswordForm

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
bcrypt = Bcrypt(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def log_action(user, action, target=None, details=None):
    if user is None:
        return
    new_log = ActionLog(user_id=user.id, action=action, target=target, details=details)
    db.session.add(new_log)
    db.session.commit()

def roles_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return login_manager.unauthorized()
            if current_user.role not in roles:
                flash('You do not have permission to view that page.', 'warning')
                return redirect(url_for('dashboard'))
            return view(*args, **kwargs)
        return wrapped
    return decorator

def init_db():
    with app.app_context():
        db.create_all()
        if not User.query.filter_by(role=ROLE_TECH).first():
            admin = User(id_number='TECH-001', email='tech@hospital.demo', name='Hospital Tech Director', phone='000-000-0000', role=ROLE_TECH)
            admin.set_password('TechDirector@2026')
            db.session.add(admin)
            db.session.commit()
            log_action(admin, 'initial_setup', target='system', details='Created initial tech director account')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    form = LoginForm()
    if form.validate_on_submit():
        login_id = form.login_id.data.strip()
        user = User.query.filter((User.email == login_id) | (User.id_number == login_id)).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            log_action(user, 'login', target=user.id_number)
            flash('Welcome back, ' + user.name, 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid credentials. Please try again.', 'danger')
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    log_action(current_user, 'logout', target=current_user.id_number)
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    form = RegisterForm()
    if form.validate_on_submit():
        id_num = form.id_number.data.strip()
        email_data = form.email.data.strip() if form.email.data else None
        
        if User.query.filter((User.email == email_data) | (User.id_number == id_num)).first():
            flash('A user with that email or ID already exists.', 'warning')
        else:
            patient = User(id_number=id_num, email=email_data,
                           name=form.name.data.strip(), phone=form.phone.data.strip(), role=ROLE_PATIENT)
            patient.set_password(form.password.data)
            db.session.add(patient)
            
            # Check if a clerk has already created a patient file for this ID
            existing_file = PatientFile.query.filter_by(id_number=id_num).first()
            if existing_file:
                existing_file.patient_id = patient.id
                
            db.session.commit()
            log_action(patient, 'register', target=patient.id_number)
            flash('Your patient account is ready. Please log in.', 'success')
            return redirect(url_for('login'))
    elif request.method == 'POST':
        flash('Please correct the errors in the form.', 'danger')
    return render_template('register.html', form=form)

@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.is_patient():
        appointments = current_user.appointments.order_by(Appointment.created_at.desc()).all()
        return render_template('dashboard.html', section='patient', appointments=appointments)
    if current_user.is_doctor():
        appointments = current_user.doctor_appointments.order_by(Appointment.created_at.desc()).all()
        return render_template('dashboard.html', section='doctor', appointments=appointments)
    if current_user.is_clerk():
        pending = Appointment.query.filter_by(status='pending').order_by(Appointment.created_at.desc()).all()
        return render_template('dashboard.html', section='clerk', appointments=pending)
    if current_user.role == ROLE_PRESIDENT:
        total_users = User.query.count()
        total_patients = User.query.filter_by(role=ROLE_PATIENT).count()
        total_appointments = Appointment.query.count()
        total_notes = Note.query.count()
        return render_template('dashboard.html', section='president', total_users=total_users,
                               total_patients=total_patients, total_appointments=total_appointments, total_notes=total_notes)
    return render_template('dashboard.html', section='tech')

@app.route('/users')
@login_required
@roles_required(ROLE_TECH, ROLE_PRESIDENT)
def users():
    users = User.query.order_by(User.role, User.name).all()
    return render_template('users.html', users=users)

@app.route('/users/add', methods=['GET', 'POST'])
@login_required
@roles_required(ROLE_TECH)
def add_user():
    form = UserForm()
    if form.validate_on_submit():
        if User.query.filter((User.email == form.email.data) | (User.id_number == form.id_number.data)).first():
            flash('A user with that email or ID already exists.', 'warning')
        else:
            new_user = User(id_number=form.id_number.data.strip(), email=form.email.data.strip() if form.email.data else None,
                            name=form.name.data.strip(), phone=form.phone.data.strip(), role=form.role.data,
                            specialty=form.specialty.data.strip() if form.specialty.data else None)
            new_user.set_password(form.password.data)
            db.session.add(new_user)
            db.session.commit()
            log_action(current_user, 'create_user', target=new_user.id_number, details=f'Role={new_user.role}')
            flash('New user has been added successfully.', 'success')
            return redirect(url_for('users'))
    elif request.method == 'POST':
        # If form validation fails, flash a general error message
        flash('Please correct the errors in the form.', 'danger')
    return render_template('add_user.html', form=form)

@app.route('/profile/<int:user_id>')
@login_required
def profile(user_id):
    user = User.query.get_or_404(user_id)
    if current_user.is_patient() and current_user.id != user.id:
        flash('You can only view your own profile.', 'warning')
        return redirect(url_for('dashboard'))
    if user.is_patient() and current_user.role not in {ROLE_PRESIDENT, ROLE_CLERK, ROLE_DOCTOR, ROLE_TECH, ROLE_PATIENT}:
        flash('You do not have permission to view this profile.', 'warning')
        return redirect(url_for('dashboard'))
    if user.is_clerk() and current_user.role not in {ROLE_TECH, ROLE_PRESIDENT}:
        flash('Restricted profile view.', 'warning')
        return redirect(url_for('dashboard'))
    return render_template('profile.html', user=user)

@app.route('/patients')
@login_required
def patients():
    form = SearchForm()
    patients = []
    if current_user.is_patient():
        if current_user.patient_file:
            return redirect(url_for('patient_detail', file_id=current_user.patient_file.id))
        flash('Your patient file is not created yet. Contact the admin clerk.', 'info')
        return render_template('patients.html', form=form, patients=patients)
    if form.validate_on_submit():
        query = form.query.data.strip()
        patients = PatientFile.query.filter((PatientFile.id_number.ilike(f'%{query}%')) | (PatientFile.name.ilike(f'%{query}%'))).all()
    else:
        patients = PatientFile.query.order_by(PatientFile.created_at.desc()).limit(50).all()
    return render_template('patients.html', form=form, patients=patients)

@app.route('/patients/create', methods=['GET', 'POST'])
@login_required
@roles_required(ROLE_CLERK, ROLE_TECH)
def create_patient_file():
    form = PatientFileForm()
    if form.validate_on_submit():
        id_num = form.id_number.data.strip()
        if PatientFile.query.filter_by(id_number=id_num).first():
            flash('A patient file with this ID number already exists.', 'warning')
            return render_template('create_patient.html', form=form)
            
        patient_user = User.query.filter_by(id_number=id_num, role=ROLE_PATIENT).first()
        
        new_file = PatientFile(patient_id=patient_user.id if patient_user else None, 
                               id_number=id_num, name=form.name.data.strip(),
                               contact=form.contact.data.strip(), email=form.email.data.strip() if form.email.data else None,
                               address=form.address.data.strip(), emergency_contact=form.emergency_contact.data.strip(),
                               history=form.history.data.strip(), created_by_id=current_user.id)
        db.session.add(new_file)
        db.session.commit()
        log_action(current_user, 'create_patient_file', target=new_file.id_number)
        flash('Patient file created successfully.', 'success')
        return redirect(url_for('patient_detail', file_id=new_file.id))
    elif request.method == 'POST':
        flash('Please correct the errors in the form.', 'danger')
    return render_template('create_patient.html', form=form)

@app.route('/patients/<int:file_id>', methods=['GET', 'POST'])
@login_required
def patient_detail(file_id):
    file = PatientFile.query.get_or_404(file_id)
    form = NoteForm()
    if current_user.is_patient() and current_user.id != file.patient_id:
        flash('You can only view your own patient file.', 'warning')
        return redirect(url_for('dashboard'))
    if form.validate_on_submit():
        if not current_user.is_doctor():
            flash('Only doctors may add clinical notes.', 'danger')
        else:
            note = Note(doctor_id=current_user.id, patient_file_id=file.id, content=form.content.data.strip())
            db.session.add(note)
            db.session.commit()
            log_action(current_user, 'add_note', target=file.id_number)
            flash('Note added to patient record.', 'success')
            return redirect(url_for('patient_detail', file_id=file.id))
    notes = file.notes.order_by(Note.created_at.desc()).all()
    return render_template('patient_detail.html', file=file, form=form, notes=notes)

@app.route('/appointments', methods=['GET', 'POST'])
@login_required
def appointments():
    if current_user.is_patient():
        form = AppointmentForm()
        form.doctor_id.choices = [(doc.id, f'{doc.name} ({doc.specialty or "General"})') for doc in User.query.filter_by(role=ROLE_DOCTOR).all()]
        if form.validate_on_submit():
            appointment = Appointment(patient_id=current_user.id, doctor_id=form.doctor_id.data,
                                      date_time=form.date_time.data, reason=form.reason.data.strip())
            db.session.add(appointment)
            db.session.commit()
            log_action(current_user, 'request_appointment', target=f'doctor:{form.doctor_id.data}')
            flash('Appointment request submitted. The clerk will review availability.', 'success')
            return redirect(url_for('appointments'))
        appointments = current_user.appointments.order_by(Appointment.created_at.desc()).all()
        return render_template('appointments.html', section='patient', form=form, appointments=appointments)
    if current_user.is_clerk():
        requests = Appointment.query.filter(Appointment.status.in_(['pending', 'approved'])).order_by(Appointment.created_at.desc()).all()
        return render_template('appointments.html', section='clerk', appointments=requests)
    if current_user.is_doctor():
        appointments = current_user.doctor_appointments.order_by(Appointment.created_at.desc()).all()
        return render_template('appointments.html', section='doctor', appointments=appointments)
    if current_user.role == ROLE_PRESIDENT:
        appointments = Appointment.query.order_by(Appointment.created_at.desc()).all()
        return render_template('appointments.html', section='president', appointments=appointments)
    return render_template('appointments.html', section='tech', appointments=[])

@app.route('/appointments/<int:appointment_id>', methods=['GET', 'POST'])
@login_required
def appointment_detail(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    form = AppointmentActionForm()
    if current_user.is_patient() and appointment.patient_id != current_user.id:
        flash('You may only view your own appointments.', 'warning')
        return redirect(url_for('appointments'))
    if current_user.is_clerk() and form.validate_on_submit():
        appointment.status = form.status.data
        appointment.clerk_response = form.clerk_response.data.strip()
        db.session.commit()
        log_action(current_user, 'update_appointment', target=str(appointment.id), details=f'status={appointment.status}')
        flash('Appointment status updated.', 'success')
        return redirect(url_for('appointments'))
    return render_template('appointment_detail.html', appointment=appointment, form=form)

@app.route('/logs')
@login_required
@roles_required(ROLE_PRESIDENT)
def logs():
    entries = ActionLog.query.order_by(ActionLog.created_at.desc()).limit(200).all()
    return render_template('logs.html', entries=entries)

@app.route('/delete-sensitive/<int:file_id>', methods=['GET', 'POST'])
@login_required
def delete_sensitive(file_id):
    if current_user.role not in {ROLE_PRESIDENT, ROLE_TECH}:
        flash('Only senior staff may authorize deletion.', 'warning')
        return redirect(url_for('dashboard'))
    file = PatientFile.query.get_or_404(file_id)
    form = DeletePasswordForm()
    if form.validate_on_submit():
        if form.delete_password.data != app.config['ADMIN_DELETE_CODE']:
            flash('Incorrect authorization code.', 'danger')
        else:
            db.session.delete(file)
            db.session.commit()
            log_action(current_user, 'delete_patient_file', target=file.id_number)
            flash('Patient file has been removed from the system.', 'success')
            return redirect(url_for('patients'))
    return render_template('delete_sensitive.html', file=file, form=form)

# Ensure database and initial admin are created even when imported by a WSGI server
init_db()

if __name__ == '__main__':
    app.run(debug=True)
