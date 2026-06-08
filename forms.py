from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, SelectField, BooleanField, DateTimeLocalField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, ValidationError
from models import ROLE_CHOICES, SPECIALTY_CHOICES, ROLE_DOCTOR

class LoginForm(FlaskForm):
    login_id = StringField('ID Number or Email', validators=[DataRequired(), Length(max=120)])
    password = PasswordField('Password', validators=[DataRequired()])
    remember = BooleanField('Remember me')
    submit = SubmitField('Sign In')

class RegisterForm(FlaskForm):
    id_number = StringField('ID Number', validators=[DataRequired(), Length(max=64)])
    name = StringField('Full Name', validators=[DataRequired(), Length(max=120)])
    email = StringField('Email', validators=[Optional(), Email(), Length(max=120)])
    phone = StringField('Phone', validators=[Optional(), Length(max=32)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    password2 = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Create Patient Account')

class UserForm(FlaskForm):
    id_number = StringField('ID Number', validators=[DataRequired(), Length(max=64)])
    name = StringField('Full Name', validators=[DataRequired(), Length(max=120)])
    email = StringField('Email', validators=[Optional(), Email(), Length(max=120)])
    phone = StringField('Phone', validators=[Optional(), Length(max=32)])
    role = SelectField('Role', choices=ROLE_CHOICES, validators=[DataRequired()], coerce=str)
    specialty = SelectField('Doctor Specialty', choices=SPECIALTY_CHOICES, validators=[Optional()], coerce=str)
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    password2 = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Add User')

    def validate_specialty(self, field):
        if self.role.data == ROLE_DOCTOR and not field.data:
            raise ValidationError('Doctors must select a specialty.')


class PatientFileForm(FlaskForm):
    id_number = StringField('Patient ID Number', validators=[DataRequired(), Length(max=64)])
    name = StringField('Patient Name', validators=[DataRequired(), Length(max=120)])
    contact = StringField('Contact', validators=[Optional(), Length(max=64)])
    email = StringField('Email', validators=[Optional(), Email(), Length(max=120)])
    address = StringField('Address', validators=[Optional(), Length(max=255)])
    emergency_contact = StringField('Emergency Contact', validators=[Optional(), Length(max=128)])
    history = TextAreaField('Medical History', validators=[Optional(), Length(max=2000)])
    submit = SubmitField('Create Patient File')

class NoteForm(FlaskForm):
    content = TextAreaField('Doctor Notes', validators=[DataRequired(), Length(max=2000)])
    submit = SubmitField('Add Note')

class AppointmentForm(FlaskForm):
    doctor_id = SelectField('Doctor', coerce=int, validators=[DataRequired()])
    date_time = DateTimeLocalField('Preferred Date / Time', format='%Y-%m-%dT%H:%M', validators=[DataRequired()])
    reason = TextAreaField('Reason for Visit', validators=[DataRequired(), Length(max=500)])
    submit = SubmitField('Request Appointment')

class AppointmentActionForm(FlaskForm):
    status = SelectField('Status', choices=[('approved', 'Approve'), ('declined', 'Decline'), ('cancelled', 'Cancel')], validators=[DataRequired()])
    clerk_response = TextAreaField('Response / Notes', validators=[Optional(), Length(max=1000)])
    submit = SubmitField('Update Appointment')

class SearchForm(FlaskForm):
    query = StringField('Search by Patient ID or Name', validators=[DataRequired(), Length(max=120)])
    submit = SubmitField('Search')

class DeletePasswordForm(FlaskForm):
    delete_password = PasswordField('Delete Authorization Code', validators=[DataRequired()])
    submit = SubmitField('Authorize Delete')
