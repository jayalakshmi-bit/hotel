import boto3
from botocore.exceptions import ClientError
from datetime import datetime
import uuid
from flask import Flask, render_template, request, redirect, url_for, session
import os
from werkzeug.utils import secure_filename
from datetime import datetime
from dotenv import load_dotenv
import bcrypt



load_dotenv()

SNS_TOPIC_ARN = os.getenv("arn:aws:sns:us-east-1:539247489202:Booking_confirmation")

AWS_REGION = "us-east-1"
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')

users_table = dynamodb.Table('Users')
bookings_table = dynamodb.Table('Bookings')

bookings = []

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

hotels = [
    {"name": "Grand Pune Suites Deluxe", "location": "Pune", "price": 5000, "rating": 4.8, "image": "images/pune.jpg"},
    {"name": "Pune Palace Royale", "location": "Pune", "price": 4200, "rating": 4.6, "image": "images/goa.jpg"},
    {"name": "Comfort Inn Premium Pune", "location": "Pune", "price": 3100, "rating": 4.0, "image": "images/img3.jpg"},

    {"name": "Ocean View Luxury Resort", "location": "Mumbai", "price": 5800, "rating": 4.9, "image": "images/img4.jpg"},
    {"name": "City Lights Grand Hotel", "location": "Mumbai", "price": 4500, "rating": 4.5, "image": "images/img5.jpg"},

    {"name": "City Comfort Inn Elite", "location": "Bangalore", "price": 3500, "rating": 4.8, "image": "images/img6.jpg"},
    {"name": "Silicon Valley Executive Stay", "location": "Bangalore", "price": 3000, "rating": 4.1, "image": "images/img7.jpg"},

    {"name": "Beach Front Resort Premium", "location": "Goa", "price": 6500, "rating": 4.9, "image": "images/img8.jpg"},
    {"name": "Goa Cozy Seaside Cottage", "location": "Goa", "price": 4500, "rating": 4.0, "image": "images/img9.jpg"},

    {"name": "Kochi Riverside Grand Hotel", "location": "Kochi", "price": 4200, "rating": 4.7, "image": "images/img10.jpg"},
    {"name": "Kochi Budget Comfort Inn", "location": "Kochi", "price": 3000, "rating": 3.8, "image": "images/img11.jpg"},

]
@app.route('/')
def index():
    location = request.args.get('location')
    price = request.args.get('price')
    rating = request.args.get('rating')

    filtered_hotels = hotels.copy()

    if location:
        filtered_hotels = [h for h in filtered_hotels if h['location'] == location]

    if price == 'low':
        filtered_hotels.sort(key=lambda x: x['price'])
    elif price == 'high':
        filtered_hotels.sort(key=lambda x: x['price'], reverse=True)

    if rating == 'high':
        filtered_hotels = [h for h in filtered_hotels if h['rating'] >= 4.0]
    elif rating == 'low':
        filtered_hotels = [h for h in filtered_hotels if h['rating'] < 4.0]

    return render_template("index.html", hotels=filtered_hotels)





@app.route('/create-admin-once')
def create_admin_once():
  

    password = "office"
    hashed_pw = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

    table.put_item(
        Item={
            "email": "staff@gmail.com",
            "password": hashed_pw.decode("utf-8"),
            "role": "admin"
        }
    )

    return "Admin user created successfully"


# DynamoDB table name (MUST match AWS exactly)
TABLE_NAME = 'Users'

# DynamoDB connection
dynamodb = boto3.resource(
    'dynamodb',
    region_name='us-east-1'
)
table = dynamodb.Table(TABLE_NAME)

# Configuration for File Uploads
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# In-memory database (dictionary)
users = {}
admin_users = {}
projects = []  # List of dictionaries: {'id': 1, 'title': '...', 'desc': '...', 'image': '...', 'doc': '...'}
enrollments = {} # Dictionary: {'username': [project_id_1, project_id_2]}




    

@app.route('/about')
def about():
    return render_template('about.html')
 
@app.route('/debug-users')
def debug_users():
    return users

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']  # ❌ no hashing

        users_table.put_item(
            Item={
                'email': email,
                'password': password,  # stored as plain text
                'created_at': datetime.now().isoformat()
            }
        )

        session['email'] = email
        return redirect(url_for('index'))

    return render_template('signup.html')

sns = boto3.client("sns", region_name="us-east-1")

TOPIC_ARN = "arn:aws:sns:us-east-1:539247489202:Booking_confirmed"

def subscribe_user_email(email):
    response = sns.subscribe(
        TopicArn=TOPIC_ARN,
        Protocol="email",
        Endpoint=email,
        ReturnSubscriptionArn=True
    )
    return response

def send_sns_message(subject, message):
    try:
        sns = boto3.client('sns', region_name='us-east-1')

        response = sns.publish(
            TopicArn="arn:aws:sns:us-east-1:539247489202:Booking_confirmation",
            Subject=subject,
            Message=message
        )

        print("SNS MESSAGE SENT:", response)

    except Exception as e:
        print("SNS ERROR:", e)

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    response = bookings_table.scan()
    bookings = response.get('Items', [])
    total_bookings = len(bookings)

    return render_template(
        'admin_dashboard.html',
        bookings=bookings,
        total_bookings=total_bookings
    )


@app.route('/staff/dashboard')
def staff_dashboard():
    if 'staff' not in session:
        return redirect(url_for('staff_login'))

    today = datetime.now().strftime("%Y-%m-%d")

    response = bookings_table.scan()
    bookings = response.get('Items', [])

    todays_bookings = [
        b for b in bookings if b.get('created_at') == today
    ]

    summary = {
        "Booked": 0,
        "Checked-In": 0,
        "Checked-Out": 0
    }

    for b in todays_bookings:
        summary[b.get('status', 'Booked')] += 1

    return render_template(
        'staff_dashboard.html',
        bookings=todays_bookings,
        summary=summary
    )

@app.route('/staff/logout')
def staff_logout():
    session.pop('staff', None)
    return redirect(url_for('index'))

@app.route('/book/<string:hotel_name>', methods=['GET', 'POST'])
def book_hotel(hotel_name):

    # 🔐 Login check
    if 'email' not in session:
        return redirect(url_for('login'))

    # Find hotel
    hotel = next((h for h in hotels if h['name'] == hotel_name), None)

    if not hotel:
        return "Hotel not found", 404

    # ✅ GET → Show Confirm Booking page
    if request.method == 'GET':
        return render_template(
            'book.html',
            name=hotel['name'],
            location=hotel['location'],
            price=hotel['price']
        )

    # ✅ POST → Save booking
    booking = {
        "booking_id": len(bookings) + 1,
        "user_email": session.get('email'),
        "hotel_name": hotel['name'],
        "location": hotel['location'],
        "price": hotel['price'],
        "status": "Confirmed",
        "booked_on": datetime.now().strftime("%Y-%m-%d %H:%M")
    }

    bookings.append(booking)

    return redirect(url_for('payment_success', hotel_name=hotel['name']))

@app.route('/confirm-booking', methods=['POST'])
def confirm_booking():

    # 🔐 Login check (IMPORTANT)
    if 'email' not in session:
        return redirect(url_for('login'))

    hotel_name = request.form.get('hotel_name')
    price = request.form.get('price')
    guest_name = request.form.get('guest_name')
    phone = request.form.get('phone')

    booking = {
        "booking_id": len(bookings) + 1,
        "user_email": session.get('email'),
        "hotel_name": hotel_name,
        "price": price,
        "guest_name": guest_name,
        "phone": phone,
        "status": "Confirmed",
        "booked_on": datetime.now().strftime("%Y-%m-%d %H:%M")
    }

    bookings.append(booking)

    # ✅ Redirect to confirmation page
    return redirect(url_for('payment_success', hotel_name=hotel_name))


@app.route('/payment-success/<hotel_name>')
def payment_success(hotel_name):
    return render_template('payment_success.html', hotel_name=hotel_name)

@app.route('/payment/<hotel_name>', methods=['GET', 'POST'])
def payment(hotel_name):
    if 'username' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        return redirect(url_for('confirm_booking'))

    return render_template('payment.html', hotel_name=hotel_name)

def admin_signup():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        admin_users[email] = password
        return redirect(url_for('admin_login'))

    return render_template('admin_signup.html')


@app.route('/book', methods=['POST'])
def book():
    user_email = request.form['user_email']
    username = request.form['username']
    booking_details = "Room: Deluxe, Date: 30-Jan-2026"  # Example
    
    # Send confirmation email
    email_status = send_booking_email(user_email, username, booking_details)
    
    if email_status:
        flash("Booking successful! Confirmation email sent.", "success")
    else:
        flash("Booking successful, but email could not be sent.", "warning")
    
    return redirect(url_for('home'))

@app.route('/Staff')
def staff_uppercase_redirect():
    return redirect(url_for('staff_login'))


@app.route('/home')
def home():
    if 'email' in session:
        username = session['email']
        user_enrollments_ids = enrollments.get(username, [])

        # Filter projects to get full details of enrolled ones
        my_projects = [p for p in projects if p['id'] in user_enrollments_ids]

        return render_template(
            'home.html',
            username=username,
            my_projects=my_projects,
            hotels=hotels      # ✅ THIS LINE FIXES IT
        )

    return redirect(url_for('login'))

@app.route('/projects')
def projects_list():
    if 'username' not in session:
        return redirect(url_for('login'))

    username = session['username']
    user_enrollments_ids = enrollments.get(username, [])

    return render_template('projects_list.html', projects=projects, user_enrollments=user_enrollments_ids)

@app.route('/enroll/<int:project_id>')
def enroll(project_id):
    if 'username' not in session:
        return redirect(url_for('login'))

    username = session['username']

    if username not in enrollments:
        enrollments[username] = []

    if project_id not in enrollments[username]:
        enrollments[username].append(project_id)

    return redirect(url_for('home'))

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('index'))

# Admin Routes
@app.route('/admin/signup', methods=['GET', 'POST'])
def admin_signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if username in admin_users:
            return "Admin already exists!"

        admin_users[username] = password
        return redirect(url_for('admin_login'))
    return render_template('admin_signup.html')

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        if not email or not password:
            return "Email or password missing"

        response = table.get_item(
            Key={'email': email}
        )

        if 'Item' not in response:
            return "Invalid admin email or password"

        user = response['Item']

        if user.get('role') != 'admin':
            return "Access denied. Admin only."

        if not bcrypt.checkpw(
            password.encode('utf-8'),
            user['password'].encode('utf-8')
        ):
            return "Invalid admin email or password"

        session['admin'] = email
        return redirect(url_for('admin_dashboard'))

    return render_template('admin_login.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        response = users_table.get_item(Key={'email': email})

        if 'Item' not in response:
            return "User not found", 401

        if response['Item']['password'] == password:
            session['email'] = email

            # ✅ If user clicked Book Now earlier
            if 'pending_booking' in session:
                hotel_name = session.pop('pending_booking')
                return redirect(url_for('payment_success', hotel_name=hotel_name))

            return redirect(url_for('home'))

        return "Invalid password", 401

    return render_template('login.html')

    



@app.route('/admin/create-project', methods=['GET', 'POST'])
def admin_create_project():
    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    if request.method == 'POST':
        title = request.form['title']
        problem_statement = request.form['problem_statement']
        solution_overview = request.form['solution_overview']

        # Handle File Uploads
        image = request.files['image']
        document = request.files['document']

        image_filename = None
        doc_filename = None

        if image:
            image_filename = secure_filename(image.filename)
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))

        if document:
            doc_filename = secure_filename(document.filename)
            document.save(os.path.join(app.config['UPLOAD_FOLDER'], doc_filename))

        # Create Project ID (simple auto-increment)
        project_id = len(projects) + 1

        new_project = {
            'id': project_id,
            'title': title,
            'problem_statement': problem_statement,
            'solution_overview': solution_overview,
            'image': image_filename,
            'document': doc_filename
        }

        projects.append(new_project)
        return redirect(url_for('admin_dashboard'))

    return render_template('admin_create_project.html', username=session['admin'])



@app.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)