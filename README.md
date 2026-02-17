# Logistics Management Platform

A full-stack logistics management platform built with Python Flask and SQLite3 for driver scheduling and fleet tracking with secure authentication.

## Features

✅ **User Authentication**
- Secure signup and login system
- Password hashing using Werkzeug
- Session-based authentication
- User-specific data isolation

✅ **Driver Management**
- Add, edit, and delete drivers
- Track driver status (Available, On Duty, Off Duty)
- Store driver information (name, license, phone, email)
- View all drivers in a clean table format

✅ **Vehicle Management**
- Add, edit, and delete vehicles
- Track vehicle status (Available, In Use, Maintenance)
- Assign drivers to vehicles
- Support for multiple vehicle types (Truck, Van, Car, Motorcycle, Container)

✅ **Dashboard**
- Real-time statistics overview
- Total drivers and vehicles count
- Available resources tracking
- Quick action buttons for common tasks

✅ **Modern UI/UX**
- Clean and professional interface
- Responsive design (mobile-friendly)
- Interactive hover effects
- Color-coded status badges
- Easy navigation

## Tech Stack

- **Backend**: Python 3.x, Flask
- **Database**: SQLite3
- **Frontend**: HTML5, CSS3, Jinja2 Templates
- **Security**: Werkzeug password hashing

## Project Structure

```
logistics-management/
├── app.py                      # Main Flask application
├── requirements.txt            # Python dependencies
├── logistics.db               # SQLite database (auto-created)
├── templates/                 # HTML templates
│   ├── base.html             # Base template
│   ├── login.html            # Login page
│   ├── signup.html           # Signup page
│   ├── dashboard.html        # Dashboard
│   ├── drivers.html          # Drivers list
│   ├── add_driver.html       # Add driver form
│   ├── edit_driver.html      # Edit driver form
│   ├── vehicles.html         # Vehicles list
│   ├── add_vehicle.html      # Add vehicle form
│   └── edit_vehicle.html     # Edit vehicle form
└── static/
    └── css/
        └── style.css         # Stylesheet
```

## Installation & Setup

### Prerequisites
- Python 3.7 or higher
- pip (Python package manager)

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

Or install manually:
```bash
pip install Flask==3.0.0 Werkzeug==3.0.1
```

### Step 2: Run the Application

```bash
python app.py
```

The application will start on `http://127.0.0.1:5000/`

### Step 3: Access the Application

1. Open your web browser
2. Navigate to `http://127.0.0.1:5000/`
3. You'll be redirected to the login page
4. Click "Sign Up" to create a new account
5. After signup, login with your credentials

## Usage Guide

### Creating an Account
1. Click "Sign Up" on the login page
2. Enter username, email, and password
3. Confirm your password
4. Click "Sign Up"

### Adding a Driver
1. Login to your account
2. Navigate to "Drivers" in the navigation menu
3. Click "Add New Driver"
4. Fill in the driver details:
   - Full Name (required)
   - License Number (required)
   - Phone Number (required)
   - Email Address (optional)
   - Status (required)
5. Click "Add Driver"

### Adding a Vehicle
1. Navigate to "Vehicles" in the navigation menu
2. Click "Add New Vehicle"
3. Fill in the vehicle details:
   - Vehicle Number (required)
   - Vehicle Type (required)
   - Capacity (optional)
   - Status (required)
   - Assign Driver (optional)
4. Click "Add Vehicle"

### Managing Resources
- **Edit**: Click the "Edit" button next to any driver or vehicle
- **Delete**: Click the "Delete" button (confirmation required)
- **View Dashboard**: See statistics and quick actions

## Database Schema

### Users Table
- `id`: Primary key
- `username`: Unique username
- `email`: Unique email
- `password`: Hashed password
- `created_at`: Timestamp

### Drivers Table
- `id`: Primary key
- `name`: Driver's full name
- `license_number`: Unique license number
- `phone`: Contact number
- `email`: Email address
- `status`: Current status
- `user_id`: Foreign key to users
- `created_at`: Timestamp

### Vehicles Table
- `id`: Primary key
- `vehicle_number`: Unique vehicle number
- `vehicle_type`: Type of vehicle
- `capacity`: Vehicle capacity
- `status`: Current status
- `driver_id`: Foreign key to drivers
- `user_id`: Foreign key to users
- `created_at`: Timestamp

## Security Features

- **Password Hashing**: All passwords are hashed using Werkzeug's security utilities
- **Session Management**: Secure session-based authentication
- **Login Required Decorator**: Protected routes require authentication
- **User Data Isolation**: Users can only access their own data
- **Input Validation**: Form validation on both client and server side

## Can You Run This in Antigravity?

**No, you cannot run this Flask application in Antigravity.**

### Why Not?
Antigravity is a Python easter egg (a simple web browser launcher), not a web server or hosting platform. It's accessed via `import antigravity` and just opens a comic in your browser.

### Where to Run This Application:

1. **Local Development** (Recommended for testing):
   ```bash
   python app.py
   ```
   Access at `http://127.0.0.1:5000/`

2. **Production Deployment Options**:
   - **Heroku**: Free tier available, easy deployment
   - **PythonAnywhere**: Beginner-friendly, free tier
   - **AWS EC2**: Scalable cloud hosting
   - **DigitalOcean**: Simple cloud servers
   - **Google Cloud Platform**: Enterprise-grade hosting
   - **Render**: Modern platform with free tier
   - **Railway**: Simple deployment with free tier

3. **Local Network Sharing**:
   Modify `app.py` to run on your local network:
   ```python
   app.run(debug=True, host='0.0.0.0', port=5000)
   ```
   Access from other devices using your IP address.

## Configuration

### Change Secret Key (Important for Production)
In `app.py`, change this line:
```python
app.secret_key = 'your-secret-key-change-this-in-production'
```
To a secure random string:
```python
import secrets
app.secret_key = secrets.token_hex(16)
```

### Change Port
In `app.py`, modify the last line:
```python
app.run(debug=True, port=5000)  # Change 5000 to your desired port
```

### Enable Debug Mode
Debug mode is enabled by default in development. Disable for production:
```python
app.run(debug=False, port=5000)
```

## Troubleshooting

### Port Already in Use
If port 5000 is occupied:
```bash
python app.py
# Change port in app.py to 5001 or any available port
```

### Database Issues
If the database gets corrupted:
```bash
rm logistics.db
python app.py  # Database will be recreated automatically
```

### Module Not Found Error
Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
```

## Future Enhancements

Potential features to add:
- Real-time GPS tracking
- Route optimization
- Delivery scheduling
- Customer management
- Invoice generation
- Reports and analytics
- Email notifications
- API endpoints
- Mobile app integration
- Multi-language support

## License

This project is open-source and available for educational purposes.

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review the code comments
3. Verify all dependencies are installed
4. Ensure Python version is 3.7+

---

**Note**: This is a demonstration project. For production use, implement additional security measures, input sanitization, CSRF protection, and proper error handling.
