from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from functools import wraps
import os
from datetime import datetime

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
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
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
        
        db.commit()
        db.close()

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
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        role = request.form.get('role')
        
        if not username or not email or not password or not role:
            flash('All fields including Role are required!', 'danger')
            return redirect(url_for('signup'))
        
        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return redirect(url_for('signup'))
            
        if role not in ['owner', 'driver']:
            flash('Invalid role selected! Admin registration is restricted.', 'danger')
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
        db.execute('INSERT INTO users (username, email, password, role) VALUES (?, ?, ?, ?)',
                   (username, email, hashed_password, role))
        db.commit()
        db.close()
        
        flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        
        if not role:
             flash('Please select your role!', 'danger')
             return redirect(url_for('login'))
        
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        db.close()
        
        if user and check_password_hash(user['password'], password):
            # Verify role matches
            if user['role'] != role:
                 print(f"✗ Login failed: Role mismatch. User is {user['role']}, tried to login as {role}")
                 flash(f'Invalid role! This account is registered as {user["role"]}.', 'danger')
                 return redirect(url_for('login'))

            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            print(f"✓ User {username} logged in successfully as {user['role']}!")
            flash('Login successful!', 'success')
            
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('dashboard'))
        else:
            print(f"✗ Login failed for {username}")
            flash('Invalid username or password!', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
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
    
    return render_template('dashboard.html', 
                         total_drivers=total_drivers,
                         total_vehicles=total_vehicles,
                         available_drivers=available_drivers,
                         available_vehicles=available_vehicles)

@app.route('/drivers')
@login_required
def drivers():
    db = get_db()
    drivers_list = db.execute('SELECT * FROM drivers WHERE user_id = ? ORDER BY created_at DESC', 
                             (session['user_id'],)).fetchall()
    db.close()
    return render_template('drivers.html', drivers=drivers_list)

@app.route('/export/driver_stats/<int:driver_id>')
@login_required
def export_driver_stats(driver_id):
    db = get_db()
    
    # Get driver details
    driver = db.execute('SELECT * FROM drivers WHERE id = ?', (driver_id,)).fetchone()
    
    if not driver:
        flash('Driver not found', 'danger')
        return redirect(url_for('drivers'))
        
    # Security check
    if session.get('role') != 'admin' and driver['user_id'] != session['user_id']:
        flash('Access denied', 'danger')
        return redirect(url_for('drivers'))
        
    # Get trips
    trips = db.execute('''
        SELECT created_at, source, destination, amount 
        FROM trips WHERE driver_id = ? ORDER BY created_at DESC
    ''', (driver_id,)).fetchall()
    
    db.close()
    
    # Generate CSV
    si = io.StringIO()
    cw = csv.writer(si)
    
    cw.writerow(['Driver Name', driver['name']])
    cw.writerow(['License Number', driver['license_number']])
    cw.writerow([]) # Empty line
    cw.writerow(['Date', 'Source', 'Destination', 'Trip Amount (Salary)'])
    
    total_salary = 0
    for trip in trips:
        cw.writerow([trip['created_at'][:10], trip['source'], trip['destination'], trip['amount']])
        total_salary += (trip['amount'] if trip['amount'] else 0)
        
    cw.writerow([])
    cw.writerow(['', '', 'Total Salary', total_salary])
        
    output = io.BytesIO()
    output.write(si.getvalue().encode('utf-8'))
    output.seek(0)
    
    filename = f"{driver['name'].replace(' ', '_')}_salary_sheet.csv"
    return send_file(output, mimetype='text/csv', as_attachment=True, download_name=filename)

@app.route('/drivers/add', methods=['GET', 'POST'])
@login_required
def add_driver():
    if request.method == 'POST':
        name = request.form.get('name')
        license_number = request.form.get('license_number')
        phone = request.form.get('phone')
        email = request.form.get('email')
        status = request.form.get('status')
        
        if not name or not license_number or not phone:
            flash('Name, license number, and phone are required!', 'danger')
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
        name = request.form.get('name')
        license_number = request.form.get('license_number')
        phone = request.form.get('phone')
        email = request.form.get('email')
        status = request.form.get('status')
        
        db.execute('UPDATE drivers SET name = ?, license_number = ?, phone = ?, email = ?, status = ? WHERE id = ?',
                   (name, license_number, phone, email, status, driver_id))
        db.commit()
        db.close()
        
        flash('Driver updated successfully!', 'success')
        return redirect(url_for('drivers'))
    
    db.close()
    return render_template('edit_driver.html', driver=driver)

@app.route('/drivers/delete/<int:driver_id>')
@login_required
def delete_driver(driver_id):
    db = get_db()
    db.execute('DELETE FROM drivers WHERE id = ? AND user_id = ?', (driver_id, session['user_id']))
    db.commit()
    db.close()
    
    flash('Driver deleted successfully!', 'success')
    return redirect(url_for('drivers'))

@app.route('/vehicles')
@login_required
def vehicles():
    db = get_db()
    vehicles_list = db.execute('''
        SELECT v.*, d.name as driver_name 
        FROM vehicles v 
        LEFT JOIN drivers d ON v.driver_id = d.id 
        WHERE v.user_id = ? 
        ORDER BY v.created_at DESC
    ''', (session['user_id'],)).fetchall()
    db.close()
    return render_template('vehicles.html', vehicles=vehicles_list)

@app.route('/vehicles/add', methods=['GET', 'POST'])
@login_required
def add_vehicle():
    db = get_db()
    
    if request.method == 'POST':
        vehicle_number = request.form.get('vehicle_number')
        vehicle_type = request.form.get('vehicle_type')
        capacity = request.form.get('capacity')
        status = request.form.get('status')
        driver_id = request.form.get('driver_id')
        
        if not vehicle_number or not vehicle_type:
            flash('Vehicle number and type are required!', 'danger')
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
        vehicle_number = request.form.get('vehicle_number')
        vehicle_type = request.form.get('vehicle_type')
        capacity = request.form.get('capacity')
        status = request.form.get('status')
        driver_id = request.form.get('driver_id')
        
        driver_id = driver_id if driver_id else None
        
        db.execute('UPDATE vehicles SET vehicle_number = ?, vehicle_type = ?, capacity = ?, status = ?, driver_id = ? WHERE id = ?',
                   (vehicle_number, vehicle_type, capacity, status, driver_id, vehicle_id))
        db.commit()
        db.close()
        
        flash('Vehicle updated successfully!', 'success')
        return redirect(url_for('vehicles'))
    
    drivers_list = db.execute('SELECT * FROM drivers WHERE user_id = ?', 
                             (session['user_id'],)).fetchall()
    db.close()
    return render_template('edit_vehicle.html', vehicle=vehicle, drivers=drivers_list)

@app.route('/vehicles/delete/<int:vehicle_id>')
@login_required
def delete_vehicle(vehicle_id):
    db = get_db()
    db.execute('DELETE FROM vehicles WHERE id = ? AND user_id = ?', (vehicle_id, session['user_id']))
    db.commit()
    db.close()
    
    flash('Vehicle deleted successfully!', 'success')
    return redirect(url_for('vehicles'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
