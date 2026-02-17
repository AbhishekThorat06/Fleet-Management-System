from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from functools import wraps
import os
from datetime import datetime
import csv
import io
import re

# Validation Patterns
LICENSE_REGEX = r"^[A-Za-z]{2}\d{2} \d{11}$"  # MH12 12345678901
VEHICLE_REGEX = r"^[A-Za-z]{2}\d{2}[A-Za-z]{1,2}\d{4}$" # MH12AB1234 or MH12A1234
PHONE_REGEX = r"^\d{10}$"
NAME_REGEX = r"^[a-zA-Z\s]+$"
USERNAME_REGEX = r"^[a-zA-Z0-9_]{3,20}$"
EMAIL_REGEX = r"^[a-zA-Z][a-zA-Z0-9._]*@[a-zA-Z]+\.[a-zA-Z]+$"

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production'

DATABASE = 'logistics.db'

# Database helper functions
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with app.app_context():
        db = get_db()
        
        # Create users table
        db.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Check if role column exists in users (migration)
        try:
            db.execute('SELECT role FROM users LIMIT 1')
        except sqlite3.OperationalError:
            print("Migrating users table: adding role column")
            db.execute('ALTER TABLE users ADD COLUMN role TEXT DEFAULT "user"')
        
        # Create drivers table
        db.execute('''
            CREATE TABLE IF NOT EXISTS drivers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                license_number TEXT UNIQUE NOT NULL,
                phone TEXT NOT NULL,
                email TEXT,
                status TEXT DEFAULT 'Available',
                user_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Create vehicles table
        db.execute('''
            CREATE TABLE IF NOT EXISTS vehicles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehicle_number TEXT UNIQUE NOT NULL,
                vehicle_type TEXT NOT NULL,
                capacity TEXT,
                status TEXT DEFAULT 'Available',
                driver_id INTEGER,
                user_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (driver_id) REFERENCES drivers (id),
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        # Create trips table
        db.execute('''
            CREATE TABLE IF NOT EXISTS trips (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                destination TEXT NOT NULL,
                budget REAL,
                amount REAL,
                trip_cost REAL DEFAULT 0,
                driver_pay REAL DEFAULT 0,
                driver_id INTEGER,
                vehicle_id INTEGER,
                user_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (driver_id) REFERENCES drivers (id),
                FOREIGN KEY (vehicle_id) REFERENCES vehicles (id),
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Check if trip_cost column exists in trips (migration)
        try:
            db.execute('SELECT trip_cost FROM trips LIMIT 1')
        except sqlite3.OperationalError:
            print("Migrating trips table: adding trip_cost and driver_pay columns")
            db.execute('ALTER TABLE trips ADD COLUMN trip_cost REAL DEFAULT 0')
            db.execute('ALTER TABLE trips ADD COLUMN driver_pay REAL DEFAULT 0')
        
        db.commit()
        db.close()
        print("[OK] Database initialized successfully!")

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def index():
    print("Route '/' accessed")
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    print("Route '/signup' accessed")
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        print(f"Signup attempt for username: {username}")
        
        if not username or not email or not password:
            flash('All fields are required!', 'danger')
            return redirect(url_for('signup'))
        
        if not re.match(USERNAME_REGEX, username):
            flash('Invalid username! Use 3-20 alphanumeric characters or underscores.', 'danger')
            return redirect(url_for('signup'))

        if not re.match(EMAIL_REGEX, email):
            flash('Invalid email address!', 'danger')
            return redirect(url_for('signup'))

        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return redirect(url_for('signup'))
        
        db = get_db()
        
        # Check if user already exists
        existing_user = db.execute('SELECT * FROM users WHERE username = ? OR email = ?', 
                                   (username, email)).fetchone()
        
        if existing_user:
            flash('Username or email already exists!', 'danger')
            db.close()
            return redirect(url_for('signup'))
        
        # Create new user
        hashed_password = generate_password_hash(password)
        db.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)',
                   (username, email, hashed_password))
        db.commit()
        db.close()
        
        print(f"[OK] User {username} created successfully!")
        flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    print("Route '/login' accessed")
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        print(f"Login attempt for username: {username}")
        
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        db.close()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            print(f"[OK] User {username} logged in successfully as {user['role']}!")
            flash('Login successful!', 'success')
            
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('dashboard'))
        else:
            print(f"[X] Login failed for {username}")
            flash('Invalid username or password!', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    print(f"User {session.get('username', 'Unknown')} logging out")
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    print(f"Dashboard accessed by user_id: {session.get('user_id')}")
    db = get_db()
    
    # Get statistics
    total_drivers = db.execute('SELECT COUNT(*) as count FROM drivers WHERE user_id = ?', 
                               (session['user_id'],)).fetchone()['count']
    total_vehicles = db.execute('SELECT COUNT(*) as count FROM vehicles WHERE user_id = ?', 
                                (session['user_id'],)).fetchone()['count']
    available_drivers = db.execute('SELECT COUNT(*) as count FROM drivers WHERE user_id = ? AND status = "Available"', 
                                   (session['user_id'],)).fetchone()['count']
    available_vehicles = db.execute('SELECT COUNT(*) as count FROM vehicles WHERE user_id = ? AND status = "Available"', 
                                    (session['user_id'],)).fetchone()['count']
    
    db.close()
    
    print(f"Stats - Drivers: {total_drivers}, Vehicles: {total_vehicles}")
    
    return render_template('dashboard.html', 
                         total_drivers=total_drivers,   
                         total_vehicles=total_vehicles,
                         available_drivers=available_drivers,
                         available_vehicles=available_vehicles)

@app.route('/drivers')
@login_required
def drivers():
    print(f"Drivers page accessed by user_id: {session.get('user_id')}")
    db = get_db()
    drivers_list = db.execute('SELECT * FROM drivers WHERE user_id = ? ORDER BY created_at DESC', 
                             (session['user_id'],)).fetchall()
    db.close()
    print(f"Found {len(drivers_list)} drivers")
    return render_template('drivers.html', drivers=drivers_list)

@app.route('/drivers/add', methods=['GET', 'POST'])
@login_required
def add_driver():
    if request.method == 'POST':
        name = request.form.get('name').title() if request.form.get('name') else None
        license_number = request.form.get('license_number').upper() if request.form.get('license_number') else None
        phone = request.form.get('phone')
        email = request.form.get('email')
        status = request.form.get('status')
        
        print(f"Adding driver: {name}")
        
        if not name or not license_number or not phone:
            flash('Name, license number, and phone are required!', 'danger')
            return redirect(url_for('add_driver'))

        # Validate Name (Alphabets only)
        if not re.match(NAME_REGEX, name):
            flash('Invalid Name! Alphabets and spaces only.', 'danger')
            return redirect(url_for('add_driver'))

        # Validate Phone (10 digits)
        if not re.match(PHONE_REGEX, phone):
            flash('Invalid Phone Number! Must be exactly 10 digits.', 'danger')
            return redirect(url_for('add_driver'))

        # Validate Email (if provided)
        if email and not re.match(EMAIL_REGEX, email):
            flash('Invalid Email Address!', 'danger')
            return redirect(url_for('add_driver'))

        # Validate License Number
        if not re.match(LICENSE_REGEX, license_number):
            flash('Invalid License Number! Format: XX00 12345678901 (e.g. MH12 12345678901)', 'danger')
            return redirect(url_for('add_driver'))
        
        db = get_db()
        
        # Check if license number already exists
        existing = db.execute('SELECT * FROM drivers WHERE license_number = ?', 
                            (license_number,)).fetchone()
        
        if existing:
            flash('Driver with this license number already exists!', 'danger')
            db.close()
            return redirect(url_for('add_driver'))
        
        db.execute('INSERT INTO drivers (name, license_number, phone, email, status, user_id) VALUES (?, ?, ?, ?, ?, ?)',
                   (name, license_number, phone, email, status, session['user_id']))
        db.commit()
        db.close()
        
        print(f"[OK] Driver {name} added successfully!")
        flash('Driver added successfully!', 'success')
        return redirect(url_for('drivers'))
    
    return render_template('add_driver.html')

@app.route('/drivers/edit/<int:driver_id>', methods=['GET', 'POST'])
@login_required
def edit_driver(driver_id):
    db = get_db()
    driver = db.execute('SELECT * FROM drivers WHERE id = ? AND user_id = ?', 
                       (driver_id, session['user_id'])).fetchone()
    
    if not driver:
        flash('Driver not found!', 'danger')
        db.close()
        return redirect(url_for('drivers'))
    
    if request.method == 'POST':
        name = request.form.get('name').title() if request.form.get('name') else None
        license_number = request.form.get('license_number').upper() if request.form.get('license_number') else None
        phone = request.form.get('phone')
        email = request.form.get('email')
        status = request.form.get('status')
        
        print(f"Updating driver ID {driver_id}")

        # Validate Name
        if not re.match(NAME_REGEX, name):
            flash('Invalid Name! Alphabets and spaces only.', 'danger')
            return redirect(url_for('edit_driver', driver_id=driver_id))

        # Validate Phone
        if not re.match(PHONE_REGEX, phone):
            flash('Invalid Phone Number! Must be exactly 10 digits.', 'danger')
            return redirect(url_for('edit_driver', driver_id=driver_id))
            
        # Validate Email
        if email and not re.match(EMAIL_REGEX, email):
            flash('Invalid Email Address!', 'danger')
            return redirect(url_for('edit_driver', driver_id=driver_id))

        # Validate License Number
        if not re.match(LICENSE_REGEX, license_number):
            flash('Invalid License Number! Format: XX00 12345678901 (e.g. MH12 12345678901)', 'danger')
            return redirect(url_for('edit_driver', driver_id=driver_id))
        
        db.execute('UPDATE drivers SET name = ?, license_number = ?, phone = ?, email = ?, status = ? WHERE id = ?',
                   (name, license_number, phone, email, status, driver_id))
        db.commit()
        db.close()
        
        print(f"[OK] Driver {name} updated successfully!")
        flash('Driver updated successfully!', 'success')
        return redirect(url_for('drivers'))
    
    db.close()
    return render_template('edit_driver.html', driver=driver)

@app.route('/drivers/delete/<int:driver_id>')
@login_required
def delete_driver(driver_id):
    print(f"Deleting driver ID {driver_id}")
    db = get_db()
    db.execute('DELETE FROM drivers WHERE id = ? AND user_id = ?', (driver_id, session['user_id']))
    db.commit()
    db.close()
    
    print(f"[OK] Driver deleted successfully!")
    flash('Driver deleted successfully!', 'success')
    return redirect(url_for('drivers'))

@app.route('/vehicles')
@login_required
def vehicles():
    print(f"Vehicles page accessed by user_id: {session.get('user_id')}")
    db = get_db()
    vehicles_list = db.execute('''
        SELECT v.*, d.name as driver_name 
        FROM vehicles v 
        LEFT JOIN drivers d ON v.driver_id = d.id 
        WHERE v.user_id = ? 
        ORDER BY v.created_at DESC
    ''', (session['user_id'],)).fetchall()
    db.close()
    print(f"Found {len(vehicles_list)} vehicles")
    return render_template('vehicles.html', vehicles=vehicles_list)

@app.route('/vehicles/add', methods=['GET', 'POST'])
@login_required
def add_vehicle():
    db = get_db()
    
    if request.method == 'POST':
        vehicle_number = request.form.get('vehicle_number').upper() if request.form.get('vehicle_number') else None
        vehicle_type = request.form.get('vehicle_type')
        capacity = request.form.get('capacity')
        status = request.form.get('status')
        driver_id = request.form.get('driver_id')
        
        print(f"Adding vehicle: {vehicle_number}")
        
        if not vehicle_number or not vehicle_type:
            flash('Vehicle number and type are required!', 'danger')
            drivers_list = db.execute('SELECT * FROM drivers WHERE user_id = ?', 
                                     (session['user_id'],)).fetchall()
            db.close()
            return render_template('add_vehicle.html', drivers=drivers_list)

        # Validate Vehicle Number
        if not re.match(VEHICLE_REGEX, vehicle_number):
            flash('Invalid Vehicle Number! Format: XX00AA1234 (e.g. MH12AB1234)', 'danger')
            drivers_list = db.execute('SELECT * FROM drivers WHERE user_id = ?', 
                                     (session['user_id'],)).fetchall()
            db.close()
            return render_template('add_vehicle.html', drivers=drivers_list)
        
        # Check if vehicle number already exists
        existing = db.execute('SELECT * FROM vehicles WHERE vehicle_number = ?', 
                            (vehicle_number,)).fetchone()
        
        if existing:
            flash('Vehicle with this number already exists!', 'danger')
            drivers_list = db.execute('SELECT * FROM drivers WHERE user_id = ?', 
                                     (session['user_id'],)).fetchall()
            db.close()
            return render_template('add_vehicle.html', drivers=drivers_list)
        
        driver_id = driver_id if driver_id else None
        
        db.execute('INSERT INTO vehicles (vehicle_number, vehicle_type, capacity, status, driver_id, user_id) VALUES (?, ?, ?, ?, ?, ?)',
                   (vehicle_number, vehicle_type, capacity, status, driver_id, session['user_id']))
        db.commit()
        db.close()
        
        print(f"[OK] Vehicle {vehicle_number} added successfully!")
        flash('Vehicle added successfully!', 'success')
        return redirect(url_for('vehicles'))
    
    drivers_list = db.execute('SELECT * FROM drivers WHERE user_id = ? AND status = "Available"', 
                             (session['user_id'],)).fetchall()
    db.close()
    return render_template('add_vehicle.html', drivers=drivers_list)

@app.route('/vehicles/edit/<int:vehicle_id>', methods=['GET', 'POST'])
@login_required
def edit_vehicle(vehicle_id):
    db = get_db()
    vehicle = db.execute('SELECT * FROM vehicles WHERE id = ? AND user_id = ?', 
                        (vehicle_id, session['user_id'])).fetchone()
    
    if not vehicle:
        flash('Vehicle not found!', 'danger')
        db.close()
        return redirect(url_for('vehicles'))
    
    if request.method == 'POST':
        vehicle_number = request.form.get('vehicle_number').upper() if request.form.get('vehicle_number') else None
        vehicle_type = request.form.get('vehicle_type')
        capacity = request.form.get('capacity')
        status = request.form.get('status')
        driver_id = request.form.get('driver_id')
        
        print(f"Updating vehicle ID {vehicle_id}")

        # Validate Vehicle Number
        if not re.match(VEHICLE_REGEX, vehicle_number):
            flash('Invalid Vehicle Number! Format: XX00AA1234 (e.g. MH12AB1234)', 'danger')
            return redirect(url_for('edit_vehicle', vehicle_id=vehicle_id))
        
        driver_id = driver_id if driver_id else None
        
        db.execute('UPDATE vehicles SET vehicle_number = ?, vehicle_type = ?, capacity = ?, status = ?, driver_id = ? WHERE id = ?',
                   (vehicle_number, vehicle_type, capacity, status, driver_id, vehicle_id))
        db.commit()
        db.close()
        
        print(f"[OK] Vehicle {vehicle_number} updated successfully!")
        flash('Vehicle updated successfully!', 'success')
        return redirect(url_for('vehicles'))
    
    drivers_list = db.execute('SELECT * FROM drivers WHERE user_id = ?', 
                             (session['user_id'],)).fetchall()
    db.close()
    return render_template('edit_vehicle.html', vehicle=vehicle, drivers=drivers_list)

@app.route('/vehicles/delete/<int:vehicle_id>')
@login_required
def delete_vehicle(vehicle_id):
    print(f"Deleting vehicle ID {vehicle_id}")
    db = get_db()
    db.execute('DELETE FROM vehicles WHERE id = ? AND user_id = ?', (vehicle_id, session['user_id']))
    db.commit()
    db.close()
    
    print(f"[OK] Vehicle deleted successfully!")
    flash('Vehicle deleted successfully!', 'success')
    return redirect(url_for('vehicles'))

# --- New Routes for Trips & Stats ---

@app.route('/admin')
@login_required
def admin_dashboard():
    if session.get('role') != 'admin':
        flash('Access denied!', 'danger')
        return redirect(url_for('dashboard'))
        
    db = get_db()
    
    # Admin sees everything
    total_drivers = db.execute('SELECT COUNT(*) as count FROM drivers').fetchone()['count']
    total_vehicles = db.execute('SELECT COUNT(*) as count FROM vehicles').fetchone()['count']
    total_trips = db.execute('SELECT COUNT(*) as count FROM trips').fetchone()['count']
    total_users = db.execute('SELECT COUNT(*) as count FROM users').fetchone()['count']
    
    db.close()
    
    return render_template('admin_dashboard.html', 
                         total_drivers=total_drivers,   
                         total_vehicles=total_vehicles,
                         total_trips=total_trips,
                         total_users=total_users)

@app.route('/trips')
@login_required
def trips():
    db = get_db()
    
    if session.get('role') == 'admin':
        # Admin sees all trips with driver and user info
        trips_list = db.execute('''
            SELECT t.*, d.name as driver_name, v.vehicle_number, u.username as user_name
            FROM trips t
            LEFT JOIN drivers d ON t.driver_id = d.id
            LEFT JOIN vehicles v ON t.vehicle_id = v.id
            LEFT JOIN users u ON t.user_id = u.id
            ORDER BY t.created_at DESC
        ''').fetchall()
    else:
        # User sees only their trips
        trips_list = db.execute('''
            SELECT t.*, d.name as driver_name, v.vehicle_number 
            FROM trips t
            LEFT JOIN drivers d ON t.driver_id = d.id
            LEFT JOIN vehicles v ON t.vehicle_id = v.id
            WHERE t.user_id = ?
            ORDER BY t.created_at DESC
        ''', (session['user_id'],)).fetchall()
        
    db.close()
    return render_template('trips.html', trips=trips_list)

@app.route('/trips/add', methods=['GET', 'POST'])
@login_required
def add_trip():
    db = get_db()
    
    if request.method == 'POST':
        source = request.form.get('source').title() if request.form.get('source') else None
        destination = request.form.get('destination').title() if request.form.get('destination') else None
        trip_cost = request.form.get('trip_cost')
        driver_pay = request.form.get('driver_pay')
        driver_id = request.form.get('driver_id')
        vehicle_id = request.form.get('vehicle_id')
        
        if not all([source, destination, trip_cost, driver_pay, driver_id, vehicle_id]):
            flash('All fields are required!', 'danger')
        else:
            db.execute('''
                INSERT INTO trips (source, destination, trip_cost, driver_pay, driver_id, vehicle_id, user_id) 
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (source, destination, trip_cost, driver_pay, driver_id, vehicle_id, session['user_id']))
            db.commit()
            flash('Trip added successfully!', 'success')
            db.close()
            return redirect(url_for('trips'))
            
    # Get available drivers and vehicles
    drivers = db.execute('SELECT * FROM drivers WHERE user_id = ?', (session['user_id'],)).fetchall()
    vehicles = db.execute('SELECT * FROM vehicles WHERE user_id = ?', (session['user_id'],)).fetchall()
    db.close()
    
    return render_template('add_trip.html', drivers=drivers, vehicles=vehicles)

@app.route('/driver/stats/<int:driver_id>')
@login_required
def driver_stats(driver_id):
    db = get_db()
    
    # Get driver details
    driver = db.execute('SELECT * FROM drivers WHERE id = ?', (driver_id,)).fetchone()
    
    if not driver:
        flash('Driver not found', 'danger')
        return redirect(url_for('drivers'))
    
    # Security check: User can only see their own drivers unless admin
    if session.get('role') != 'admin' and driver['user_id'] != session['user_id']:
        flash('Access denied', 'danger')
        return redirect(url_for('drivers'))

    # Get trips history
    trips = db.execute('''
        SELECT * FROM trips WHERE driver_id = ? ORDER BY created_at DESC
    ''', (driver_id,)).fetchall()
    
    # Calculate stats
    total_trips = len(trips)
    total_earnings = sum([t['driver_pay'] if t['driver_pay'] else 0 for t in trips])
    
    # Monthly Income Stats
    monthly_income = {}
    for t in trips:
        if t['created_at']:
            # Extract YYYY-MM
            month_key = t['created_at'][:7] 
            pay = t['driver_pay'] if t['driver_pay'] else 0
            if month_key in monthly_income:
                monthly_income[month_key] += pay
            else:
                monthly_income[month_key] = pay
    
    # Convert to list for template
    monthly_stats = [{'month': k, 'income': v} for k, v in monthly_income.items()]
    monthly_stats.sort(key=lambda x: x['month'], reverse=True)
    
    db.close()
    return render_template('driver_stats.html', 
                         driver=driver, 
                         trips=trips, 
                         total_earnings=total_earnings,
                         monthly_stats=monthly_stats,
                         total_trips=total_trips)

@app.route('/export/trips')
@login_required
def export_trips():
    db = get_db()
    
    if session.get('role') == 'admin':
        trips = db.execute('''
            SELECT t.id, t.source, t.destination, t.budget, t.amount, t.trip_cost, t.driver_pay, d.name as driver, 
                   v.vehicle_number as vehicle, u.username as user, t.created_at
            FROM trips t
            LEFT JOIN drivers d ON t.driver_id = d.id
            LEFT JOIN vehicles v ON t.vehicle_id = v.id
            LEFT JOIN users u ON t.user_id = u.id
        ''').fetchall()
    else:
        trips = db.execute('''
            SELECT t.id, t.source, t.destination, t.budget, t.amount, t.trip_cost, t.driver_pay, d.name as driver, 
                   v.vehicle_number as vehicle, t.created_at
            FROM trips t
            LEFT JOIN drivers d ON t.driver_id = d.id
            LEFT JOIN vehicles v ON t.vehicle_id = v.id
            WHERE t.user_id = ?
        ''', (session['user_id'],)).fetchall()
        
    db.close()
    
    # Generate CSV
    si = io.StringIO()
    cw = csv.writer(si)
    
    # Header
    if session.get('role') == 'admin':
        cw.writerow(['Trip ID', 'Source', 'Destination', 'Budget', 'Amount', 'Trip Cost', 'Driver Pay', 'Driver', 'Vehicle', 'User', 'Date'])
    else:
        cw.writerow(['Trip ID', 'Source', 'Destination', 'Budget', 'Amount', 'Trip Cost', 'Driver Pay', 'Driver', 'Vehicle', 'Date'])
        
    # Data
    for trip in trips:
        cw.writerow(list(trip))
        
    output = io.BytesIO()
    output.write(si.getvalue().encode('utf-8'))
    output.seek(0)
    
    return send_file(output, mimetype='text/csv', as_attachment=True, download_name='trips_export.csv')

# Error handlers
@app.errorhandler(404)
def page_not_found(e):
    print(f"404 Error: {request.url}")
    return render_template('404.html'), 404 if os.path.exists('templates/404.html') else ("Page not found", 404)

@app.errorhandler(500)
def internal_error(e):
    print(f"500 Error: {e}")
    return "Internal server error. Check console for details.", 500

if __name__ == '__main__':
    print("\n" + "="*60)
    print("STARTING LOGISTICS MANAGEMENT PLATFORM")
    print("="*60)
    
    # Check if templates folder exists
    if not os.path.exists('templates'):
        print("[X] ERROR: 'templates' folder not found!")
        print("  Please ensure templates folder is in the same directory as app.py")
    else:
        print("[OK] Templates folder found")
    
    # Check if static folder exists
    if not os.path.exists('static'):
        print("[X] WARNING: 'static' folder not found!")
        print("  CSS styles may not load")
    else:
        print("[OK] Static folder found")
    
    # Initialize database
    init_db()
    
    print("\n[OK] Server starting on http://127.0.0.1:5000/")
    print("   Press CTRL+C to stop the server")
    print("="*60 + "\n")
    
    app.run(debug=True, port=5000)
