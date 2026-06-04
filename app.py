import os
from flask import Flask, render_template, request, session, redirect, url_for
from pymongo import MongoClient, errors
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'super-secret-key')

# Connection setup
MONGO_URI = os.environ.get('MONGO_URI')
if not MONGO_URI:
    raise RuntimeError('Environment variable MONGO_URI is required.')

try:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    client.server_info()
except errors.ServerSelectionTimeoutError as err:
    print('MongoDB connection failed:', err)
    raise SystemExit('MongoDB is not available.')

db = client["NEXTGENDB"]
# FIX: Changed "USERS" to "users" to match your actual database collection
users_collection = db["users"]

def role_required(role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if session.get('role') != role:
                return "Access Denied!", 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = users_collection.find_one({"email": email, "password": password})
        
        if user:
            session['role'] = user.get('role')
            if session['role'] == 'admin':
                return redirect(url_for('admin_dashboard_page'))
            else:
                # Redirects regular users to the client dashboard
                return redirect(url_for('client_dashboard_page'))
        return "Invalid Credentials!"
    
    return render_template('auth.html')

@app.route('/admin-dashboard')
@role_required('admin')
def admin_dashboard_page():
    return render_template('admin.html')

@app.route('/client-dashboard')
# FIX: Changed "client" to "user" to match the data in your database
@role_required('user')
def client_dashboard_page():
    return render_template('client_dashboard.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home')) 

if __name__ == '__main__':
    app.run(debug=True, port=5000)