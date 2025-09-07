import os
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, request, flash, abort, send_from_directory
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, TextAreaField, SubmitField, FileField
from wtforms.validators import DataRequired, Email, Length, Optional
from sqlalchemy import create_engine, Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, 'recruitpro.db')
UPLOAD_DIR = os.path.join(BASE_DIR, 'uploads')
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret')
app.config['UPLOAD_FOLDER'] = UPLOAD_DIR

login_manager = LoginManager(app)
login_manager.login_view = 'login'

engine = create_engine(f"sqlite:///{DB_PATH}", echo=False, future=True)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

# ---------------- Models ----------------
class User(Base, UserMixin):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False)
    name = Column(String(120), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="hiring")  # 'hiring' or 'viewer'
    jobs = relationship("Job", back_populates="owner")
    activities = relationship("ActivityLog", back_populates="actor")

    def set_password(self, pw): self.password_hash = generate_password_hash(pw)
    def check_password(self, pw): return check_password_hash(self.password_hash, pw)

class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)
    location = Column(String(120), nullable=False)
    description = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    owner_id = Column(Integer, ForeignKey("users.id"))
    owner = relationship("User", back_populates="jobs")
    candidates = relationship("Application", back_populates="job", cascade="all, delete")

class Candidate(Base):
    __tablename__ = "candidates"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    email = Column(String(255), nullable=False)
    phone = Column(String(50), nullable=True)
    source = Column(String(120), nullable=True)
    applications = relationship("Application", back_populates="candidate", cascade="all, delete")

class Application(Base):
    __tablename__ = "applications"
    id = Column(Integer, primary_key=True)
    job_id = Column(Integer, ForeignKey("jobs.id"))
    candidate_id = Column(Integer, ForeignKey("candidates.id"))
    stage = Column(String(30), default="Applied")  # Applied -> Screening -> Interview -> Offer
    notes = Column(Text, nullable=True)
    resume_file = Column(String(255), nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    job = relationship("Job", back_populates="candidates")
    candidate = relationship("Candidate", back_populates="applications")
    activities = relationship("ActivityLog", back_populates="application", cascade="all, delete")

class ActivityLog(Base):
    __tablename__ = "activity_log"
    id = Column(Integer, primary_key=True)
    application_id = Column(Integer, ForeignKey("applications.id"))
    actor_id = Column(Integer, ForeignKey("users.id"))
    action = Column(String(255), nullable=False)
    at = Column(DateTime, default=datetime.utcnow)
    application = relationship("Application", back_populates="activities")
    actor = relationship("User", back_populates="activities")

Base.metadata.create_all(engine)

# ---------------- Forms ----------------
class RegisterForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=120)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6)])
    submit = SubmitField("Create account")

class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Login")

class JobForm(FlaskForm):
    title = StringField("Job Title", validators=[DataRequired(), Length(max=200)])
    location = StringField("Location", validators=[DataRequired(), Length(max=120)])
    description = TextAreaField("Description", validators=[DataRequired()])
    submit = SubmitField("Save job")

class CandidateForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=200)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    phone = StringField("Phone", validators=[Optional(), Length(max=50)])
    source = StringField("Source", validators=[Optional(), Length(max=120)])
    resume = FileField("Resume (PDF)", validators=[Optional()])
    submit = SubmitField("Create candidate")

class NoteForm(FlaskForm):
    notes = TextAreaField("Notes", validators=[Optional(), Length(max=5000)])
    submit = SubmitField("Save notes")

# ---------------- Auth ----------------
@login_manager.user_loader
def load_user(user_id):
    db = SessionLocal()
    return db.get(User, int(user_id))

# ---------------- Routes ----------------
@app.route("/")
@login_required
def dashboard():
    db = SessionLocal()
    jobs = db.query(Job).order_by(Job.created_at.desc()).all()
    return render_template("dashboard.html", jobs=jobs)

@app.route("/register", methods=["GET","POST"])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        db = SessionLocal()
        if db.query(User).filter_by(email=form.email.data).first():
            flash("Email already registered.", "warning")
        else:
            u = User(email=form.email.data, name=form.name.data, role="hiring")
            u.set_password(form.password.data)
            db.add(u); db.commit()
            flash("Account created. Please log in.", "success")
            return redirect(url_for('login'))
    return render_template("register.html", form=form)

@app.route("/login", methods=["GET","POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        db = SessionLocal()
        u = db.query(User).filter_by(email=form.email.data).first()
        if u and u.check_password(form.password.data):
            login_user(u)
            flash("Logged in.", "success")
            return redirect(url_for('dashboard'))
        flash("Invalid credentials.", "danger")
    return render_template("login.html", form=form)

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out.", "info")
    return redirect(url_for('login'))

# Jobs
@app.route("/jobs/new", methods=["GET","POST"])
@login_required
def new_job():
    form = JobForm()
    if form.validate_on_submit():
        db = SessionLocal()
        j = Job(title=form.title.data, location=form.location.data, description=form.description.data, owner_id=current_user.id)
        db.add(j); db.commit()
        flash("Job posted.", "success")
        return redirect(url_for('dashboard'))
    return render_template("job_form.html", form=form)

@app.route("/jobs/<int:job_id>")
@login_required
def view_job(job_id):
    db = SessionLocal()
    job = db.get(Job, job_id)
    if not job: abort(404)
    # fetch apps grouped by stage
    apps = db.query(Application).filter_by(job_id=job.id).all()
    stages = ["Applied","Screening","Interview","Offer"]
    grouped = {s:[] for s in stages}
    for a in apps: grouped.get(a.stage, grouped["Applied"]).append(a)
    return render_template("job_view.html", job=job, grouped=grouped, stages=stages)

# Candidates & Applications
@app.route("/jobs/<int:job_id>/candidate/new", methods=["GET","POST"])
@login_required
def add_candidate(job_id):
    form = CandidateForm()
    db = SessionLocal()
    job = db.get(Job, job_id)
    if not job: abort(404)
    if form.validate_on_submit():
        c = Candidate(name=form.name.data, email=form.email.data, phone=form.phone.data, source=form.source.data)
        db.add(c); db.commit()
        filename = None
        f = request.files.get('resume')
        if f and f.filename:
            filename = secure_filename(f.filename)
            f.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        a = Application(job_id=job.id, candidate_id=c.id, stage="Applied", resume_file=filename)
        db.add(a); db.commit()
        db.add(ActivityLog(application_id=a.id, actor_id=current_user.id, action="Created application")); db.commit()
        flash("Candidate added.", "success")
        return redirect(url_for('view_job', job_id=job.id))
    return render_template("candidate_new.html", form=form, job=job)

@app.route("/applications/<int:app_id>/move", methods=["POST"])
@login_required
def move_stage(app_id):
    new_stage = request.form.get("stage", "").strip()
    db = SessionLocal()
    a = db.get(Application, app_id)
    if not a: abort(404)
    a.stage = new_stage or a.stage
    a.updated_at = datetime.utcnow()
    db.add(ActivityLog(application_id=a.id, actor_id=current_user.id, action=f"Moved to {a.stage}"))
    db.commit()
    # return updated card HTML (htmx swap)
    return render_template("_application_card.html", a=a)

@app.route("/applications/<int:app_id>")
@login_required
def view_application(app_id):
    db = SessionLocal()
    a = db.get(Application, app_id)
    if not a: abort(404)
    form = NoteForm(obj=a)
    return render_template("application_view.html", a=a, form=form)

@app.route("/applications/<int:app_id>/notes", methods=["POST"])
@login_required
def save_notes(app_id):
    db = SessionLocal()
    a = db.get(Application, app_id)
    if not a: abort(404)
    form = NoteForm()
    if form.validate_on_submit():
        a.notes = form.notes.data
        db.add(ActivityLog(application_id=a.id, actor_id=current_user.id, action="Updated notes"))
        db.commit()
        flash("Notes saved.", "success")
    return redirect(url_for('view_application', app_id=app_id))

@app.route("/uploads/<path:fname>")
def uploads(fname):
    return send_from_directory(app.config["UPLOAD_FOLDER"], fname)

# seed route for demo
@app.route("/seed")
def seed():
    db = SessionLocal()
    if not db.query(User).filter_by(email="hiring@recruitpro.local").first():
        u = User(email="hiring@recruitpro.local", name="Hiring Manager", role="hiring"); u.set_password("password123")
        db.add(u); db.commit()
        j = Job(title="Graduate Web Developer", location="London", description="Build and support web features using Python/Flask and modern front-end.", owner_id=u.id)
        db.add(j); db.commit()
        c1 = Candidate(name="Sam Taylor", email="sam.taylor@example.com", phone="07123 456789", source="Referral"); db.add(c1); db.commit()
        a1 = Application(job_id=j.id, candidate_id=c1.id, stage="Applied", notes="Strong GitHub.")
        db.add(a1); db.commit()
    flash("Seeded demo data.", "info")
    return redirect(url_for('login'))

if __name__ == "__main__":
    app.run(debug=True)
