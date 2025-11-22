from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import re
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///glamrent.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


# Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"


class Dress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    original_price = db.Column(db.Float)
    category = db.Column(db.String(50), nullable=False)
    size = db.Column(db.String(20))
    color = db.Column(db.String(50))
    brand = db.Column(db.String(100))
    image_url = db.Column(db.String(500))
    is_available = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Rental(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    dress_id = db.Column(db.Integer, db.ForeignKey('dress.id'), nullable=False)
    rental_start = db.Column(db.DateTime, nullable=False)
    rental_end = db.Column(db.DateTime, nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, confirmed, completed, cancelled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    user = db.relationship('User', backref='rentals')
    dress = db.relationship('Dress', backref='rentals')


# Password validation function
def validate_password(password):
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter"
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter"
    if not re.search(r"\d", password):
        return False, "Password must contain at least one number"
    return True, "Password is valid"


# Routes
@app.route('/')
def home():
    featured_dresses = Dress.query.filter_by(is_available=True).limit(6).all()
    return render_template('index.html', featured_dresses=featured_dresses)


@app.route('/dresses')
def dresses():
    search = request.args.get('search', '')
    category = request.args.get('category', '')

    query = Dress.query.filter_by(is_available=True)

    if search:
        query = query.filter(Dress.name.ilike(f'%{search}%'))
    if category:
        query = query.filter_by(category=category)

    dresses = query.all()
    return render_template('dresses.html', dresses=dresses, search=search, category=category)


@app.route('/dress/<int:dress_id>')
def dress_detail(dress_id):
    dress = Dress.query.get_or_404(dress_id)
    return render_template('dress_detail.html', dress=dress)


@app.route('/how-it-works')
def how_it_works():
    return render_template('how_it_works.html')


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        # Handle contact form submission
        name = request.form.get('name')
        email = request.form.get('email')
        subject = request.form.get('subject')
        message = request.form.get('message')

        # Here you would typically save to database or send email
        # For now, we'll just show a success message
        flash('Thank you for your message! We will get back to you soon.', 'success')
        return redirect(url_for('contact'))

    return render_template('contact.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['email'] = user.email
            session['user_name'] = user.get_full_name()
            flash('Logged in successfully!', 'success')
            return redirect(url_for('home'))
        else:
            flash('Invalid email or password', 'error')

    return render_template('login.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        # Get form data
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        username = request.form['username'].strip()
        email = request.form['email'].strip().lower()
        phone = request.form.get('phone', '').strip()
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        # Validation
        errors = []

        # Check if passwords match
        if password != confirm_password:
            errors.append("Passwords do not match")

        # Validate password strength
        is_valid_password, password_message = validate_password(password)
        if not is_valid_password:
            errors.append(password_message)

        # Check if email already exists
        if User.query.filter_by(email=email).first():
            errors.append("Email already exists")

        # Check if username already exists
        if User.query.filter_by(username=username).first():
            errors.append("Username already exists")

        # Validate email format
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            errors.append("Please enter a valid email address")

        # If there are errors, show them and return
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('signup.html',
                                   first_name=first_name,
                                   last_name=last_name,
                                   username=username,
                                   email=email,
                                   phone=phone)

        # Create new user
        user = User(
            first_name=first_name,
            last_name=last_name,
            username=username,
            email=email,
            phone=phone,
            password_hash=generate_password_hash(password)
        )

        try:
            db.session.add(user)
            db.session.commit()

            # Auto-login after signup
            session['user_id'] = user.id
            session['username'] = user.username
            session['email'] = user.email
            session['user_name'] = user.get_full_name()

            flash('Account created successfully! Welcome to GlamRent!', 'success')
            return redirect(url_for('home'))

        except Exception as e:
            db.session.rollback()
            flash('An error occurred while creating your account. Please try again.', 'error')
            return render_template('signup.html')

    return render_template('signup.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully!', 'success')
    return redirect(url_for('home'))


@app.route('/rent-dress/<int:dress_id>', methods=['POST'])
def rent_dress(dress_id):
    if 'user_id' not in session:
        flash('Please login to rent a dress', 'error')
        return redirect(url_for('login'))

    dress = Dress.query.get_or_404(dress_id)

    try:
        rental_start = datetime.strptime(request.form['rental_start'], '%Y-%m-%d')
        rental_end = datetime.strptime(request.form['rental_end'], '%Y-%m-%d')
    except ValueError:
        flash('Please select valid dates', 'error')
        return redirect(url_for('dress_detail', dress_id=dress_id))

    # Calculate rental days and price
    days = (rental_end - rental_start).days + 1  # Include both start and end days
    if days < 1:
        flash('Rental period must be at least 1 day', 'error')
        return redirect(url_for('dress_detail', dress_id=dress_id))

    total_price = dress.price * days

    rental = Rental(
        user_id=session['user_id'],
        dress_id=dress_id,
        rental_start=rental_start,
        rental_end=rental_end,
        total_price=total_price,
        status='confirmed'  # Auto-confirm for demo
    )

    try:
        db.session.add(rental)
        db.session.commit()
        flash(f'Dress rented successfully! Total: ${total_price:.2f}', 'success')
        return redirect(url_for('my_rentals'))
    except Exception as e:
        db.session.rollback()
        flash('An error occurred while processing your rental. Please try again.', 'error')
        return redirect(url_for('dress_detail', dress_id=dress_id))


@app.route('/my-rentals')
def my_rentals():
    if 'user_id' not in session:
        flash('Please login to view your rentals', 'error')
        return redirect(url_for('login'))

    rentals = Rental.query.filter_by(user_id=session['user_id']).order_by(Rental.created_at.desc()).all()

    return render_template('my_rentals.html', rentals=rentals)


@app.route('/profile')
def profile():
    if 'user_id' not in session:
        flash('Please login to view your profile', 'error')
        return redirect(url_for('login'))

    user = User.query.get(session['user_id'])
    return render_template('profile.html', user=user)


# Database initialization
def init_db():
    with app.app_context():
        # Drop all existing tables and recreate to ensure schema matches models
        db.drop_all()
        db.create_all()

        print("Database tables created!")

        # Add sample dresses
        sample_dresses = [
            Dress(
                name="Elegant Black Evening Gown",
                description="Stunning black evening gown with sequin details, perfect for formal events and galas. Features a flowing silhouette and delicate embroidery.",
                price=45.00,
                original_price=299.00,
                category="evening",
                size="M",
                color="Black",
                brand="Designer Collection",
                image_url="https://images.unsplash.com/photo-1595777457583-95e059d581b8?ixlib=rb-4.0.3&auto=format&fit=crop&w=500&q=80",
                is_available=True
            ),
            Dress(
                name="Floral Cocktail Dress",
                description="Beautiful floral print cocktail dress with flowing silhouette, ideal for parties and celebrations. Perfect for summer weddings and garden parties.",
                price=35.00,
                original_price=189.00,
                category="cocktail",
                size="S",
                color="Multicolor",
                brand="Summer Bliss",
                image_url="https://images.unsplash.com/photo-1515372039744-b8f02a3ae446?ixlib=rb-4.0.3&auto=format&fit=crop&w=500&q=80",
                is_available=True
            ),
            Dress(
                name="Sparkling Party Dress",
                description="Eye-catching sparkling dress that shines under lights, perfect for night parties and events. Features sequin details and elegant cut.",
                price=40.00,
                original_price=229.00,
                category="party",
                size="L",
                color="Silver",
                brand="Glam Night",
                image_url="https://images.unsplash.com/photo-1469334031218-e382a71b716b?ixlib=rb-4.0.3&auto=format&fit=crop&w=500&q=80",
                is_available=True
            ),
            Dress(
                name="Classic Red Evening Dress",
                description="Timeless red evening dress with elegant draping and sophisticated silhouette. Perfect for formal dinners and special occasions.",
                price=50.00,
                original_price=349.00,
                category="evening",
                size="M",
                color="Red",
                brand="Elegance Redefined",
                image_url="https://images.unsplash.com/photo-1585487000127-20b24f3c18b6?ixlib=rb-4.0.3&auto=format&fit=crop&w=500&q=80",
                is_available=True
            ),
            Dress(
                name="Summer Garden Party Dress",
                description="Light and airy dress perfect for garden parties and daytime celebrations. Features delicate lace details and flowing fabric.",
                price=30.00,
                original_price=159.00,
                category="cocktail",
                size="XS",
                color="Pink",
                brand="Garden Collection",
                image_url="https://images.unsplash.com/photo-1515886657613-9f3515b0c78f?ixlib=rb-4.0.3&auto=format&fit=crop&w=500&q=80",
                is_available=True
            ),
            Dress(
                name="Sequined Mini Party Dress",
                description="Fun and flirty sequined mini dress for dancing the night away. Perfect for clubs, parties, and special celebrations.",
                price=38.00,
                original_price=199.00,
                category="party",
                size="S",
                color="Gold",
                brand="Party Sparkle",
                image_url="https://images.unsplash.com/photo-1539008835657-9e8e9680c956?ixlib=rb-4.0.3&auto=format&fit=crop&w=500&q=80",
                is_available=True
            )
        ]

        for dress in sample_dresses:
            db.session.add(dress)

        # Create a test user
        test_user = User(
            first_name="Demo",
            last_name="User",
            username="demo",
            email="demo@glamrent.com",
            phone="+1234567890",
            password_hash=generate_password_hash("Password123")
        )
        db.session.add(test_user)

        db.session.commit()
        print("Sample data added to database!")


if __name__ == '__main__':
    init_db()
    app.run(debug=True)