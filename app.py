import os
from flask import Flask, render_template, redirect, url_for, request, flash, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import pandas as pd

app = Flask(__name__)

app.config['SECRET_KEY'] = os.environ.get("SECRET_KEY", "devkey")

database_url = os.environ.get("DATABASE_URL")
if database_url:
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fullname = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(300), nullable=False)
    topic1 = db.Column(db.Integer)
    topic2 = db.Column(db.Integer)
    presented_topic = db.Column(db.Integer)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        fullname = request.form.get('fullname').strip()
        password = request.form.get('password').strip()

        if not fullname or not password:
            flash("Wypełnij wszystkie pola")
            return redirect(url_for('register'))

        if User.query.filter_by(fullname=fullname).first():
            flash("Użytkownik już istnieje")
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password)

        new_user = User(fullname=fullname, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()

        flash("Rejestracja zakończona sukcesem")
        return redirect(url_for('login'))

    return render_template("register.html")

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        fullname = request.form.get('fullname')
        password = request.form.get('password')
        user = User.query.filter_by(fullname=fullname).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            if user.topic1 and user.topic2:
                return redirect(url_for('results'))
            return redirect(url_for('select_topics'))
        else:
            flash("Nieprawidłowe dane logowania")
    return render_template("login.html")

@app.route('/select', methods=['GET', 'POST'])
@login_required
def select_topics():
    users = User.query.all()
    
    taken_topics = []
    for u in users:
        if u.topic1: taken_topics.append(u.topic1)
        if u.topic2: taken_topics.append(u.topic2)

    if request.method == 'POST':
        topic1 = int(request.form.get('topic1'))
        topic2 = int(request.form.get('topic2'))
        presented = int(request.form.get('presented'))

        if topic1 == topic2:
            flash("Tematy muszą być różne")
            return redirect(url_for('select_topics'))

        if topic1 in taken_topics or topic2 in taken_topics:
            flash("Jeden z tematów jest już zajęty")
            return redirect(url_for('select_topics'))

        if presented not in [topic1, topic2]:
            flash("Musisz wybrać który z tematów prezentujesz")
            return redirect(url_for('select_topics'))

        current_user.topic1 = topic1
        current_user.topic2 = topic2
        current_user.presented_topic = presented
        db.session.commit()
        
        flash("Tematy zostały zapisane")
        return redirect(url_for('results'))

    if current_user.topic1 and current_user.topic2:
        return redirect(url_for('results'))

    return render_template("select.html", taken_topics=taken_topics)

@app.route('/results')
@login_required
def results():
    users = User.query.all()
    return render_template("results.html", users=users)

@app.route('/export')
@login_required
def export():
    users = User.query.all()

    data = []
    for u in users:
        data.append({
            "Imię i Nazwisko": u.fullname,
            "Temat 1": u.topic1,
            "Temat 2": u.topic2,
            "Prezentowany temat": u.presented_topic
        })

    df = pd.DataFrame(data)
    file_path = "tematy.xlsx"
    df.to_excel(file_path, index=False)

    return send_file(file_path, as_attachment=True)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)