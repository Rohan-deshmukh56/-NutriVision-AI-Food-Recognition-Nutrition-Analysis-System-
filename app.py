import numpy as np
from PIL import Image, ImageDraw, ImageFont
from flask import Flask, render_template, request, make_response, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_bcrypt import Bcrypt
import os
from datetime import datetime, date
from utils import fetch_spoonacular_data
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


try:
    import tensorflow as tf
    TF_AVAILABLE = True
except ModuleNotFoundError:
    tf = None
    TF_AVAILABLE = False

BASE_DIR = os.path.dirname(__file__)
app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, 'templates'),
    static_folder=os.path.join(BASE_DIR, 'static'),
    static_url_path='/static'
)

# Authentication & Database Setup
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'default_secret_key')
db_uri = os.getenv('DATABASE_URL')
if not db_uri:
    raise ValueError("DATABASE_URL not set. Please check your .env file.")
app.config['SQLALCHEMY_DATABASE_URI'] = db_uri
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

print(f"Connecting to database: {app.config['SQLALCHEMY_DATABASE_URI'].split('@')[-1]}")

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)
    calorie_goal = db.Column(db.Integer, default=2000)
    history = db.relationship('History', backref='user', lazy=True)

class History(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    food_name = db.Column(db.String(150), nullable=False)
    calories = db.Column(db.Integer, nullable=False)
    confidence = db.Column(db.Float, nullable=True)
    image_path = db.Column(db.String(256), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.now)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Professional Database Initialization
with app.app_context():
    db.create_all()
    print("Database tables initialized successfully.")

# Default template context values to keep home page rendering stable
def get_default_context():
    return {
        'prediction': None,
        'confidence': None,
        'health_score': None,
        'image_path': None,
        'search_query': None,
        'search_image_path': None,
        'search_error': None,
        'food_data': None,
        'nutrition': None,
        'ingredients': None,
        'instructions': None,
    }

# ✅ Load trained model with robust path handling
model = None
if TF_AVAILABLE:
    try:
        model_path = os.path.join(os.path.dirname(__file__), 'model', 'food_model.h5')
        model = tf.keras.models.load_model(model_path)
    except Exception as e:
        print(f"Error loading model: {e}")
        model = None

# ✅ Class names
class_names = ['apple_pie', 'fried_rice', 'hamburger', 'ice_cream', 'pizza', 'samosa']

# ✅ Sample images
food_image_map = {
    'apple_pie': '/static/136256.jpg',
    'fried_rice': '/static/food_samples/fried_rice.png',
    'hamburger': '/static/13915.jpg',
    'ice_cream': '/static/121650.jpg',
    'pizza': '/static/images.jpeg',
    'samosa': '/static/2302.jpg',
    'vada_pav': '/static/vada_pav.png',
    'vadapav': '/static/vada_pav.png',
    'apple': 'https://images.unsplash.com/photo-1560806887-1e4cd0b6cbd6?w=500&h=300&fit=crop',
    'banana': 'https://images.unsplash.com/photo-1571771894821-ad996211fdf4?w=500&h=300&fit=crop',
    'salad': 'https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=500&h=300&fit=crop',
    'paneer_tikka': 'https://images.unsplash.com/photo-1567188040759-fb8a883dc6d8?w=500&h=300&fit=crop',
    'dal_tadka': 'https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=500&h=300&fit=crop'
}

# Comprehensive food database
food_database = {
    'apple_pie': {
        'name': 'Apple Pie',
        'nutrition': {'calories': 237, 'protein': 2.2, 'carbs': 34.2, 'fat': 10.7, 'fiber': 1.6, 'sugar': 20.5, 'sodium': 238},
        'health_score': 5.5,
        'ingredients': ['3 cups apples', '1 cup sugar', '2 tbsp butter', 'Pastry dough'],
        'instructions': ['Prepare apples with sugar and spices', 'Place in pastry shell', 'Bake at 375F for 45 mins'],
        'suggestions': ['High in sugar, enjoy in moderation.', 'Pairs well with a small scoop of Greek yogurt for protein.']
    },
    'fried_rice': {
        'name': 'Fried Rice',
        'nutrition': {'calories': 206, 'protein': 8.3, 'carbs': 18.5, 'fat': 10.4, 'fiber': 0.8, 'sugar': 1.5, 'sodium': 380},
        'health_score': 6.0,
        'ingredients': ['Rice', 'Eggs', 'Vegetables', 'Soy sauce', 'Ginger', 'Garlic'],
        'instructions': ['Stir fry veggies and eggs', 'Add cooked rice and soy sauce', 'Mix well on high heat'],
        'suggestions': ['Add more vegetables to increase fiber content.', 'Use brown rice for a lower glycemic index.']
    },
    'hamburger': {
        'name': 'Hamburger',
        'nutrition': {'calories': 354, 'protein': 25.4, 'carbs': 26.6, 'fat': 15.2, 'fiber': 1.5, 'sugar': 4.2, 'sodium': 580},
        'health_score': 5.0,
        'ingredients': ['Beef patty', 'Bun', 'Lettuce', 'Tomato', 'Onion', 'Pickles'],
        'instructions': ['Grill beef patty to desired doneness', 'Toast the buns', 'Assemble with fresh vegetables'],
        'suggestions': ['High protein content helps with muscle recovery.', 'Opt for a whole grain bun to increase fiber.']
    },
    'ice_cream': {
        'name': 'Ice Cream',
        'nutrition': {'calories': 207, 'protein': 3.5, 'carbs': 24.1, 'fat': 11.0, 'fiber': 0.0, 'sugar': 21.2, 'sodium': 71},
        'health_score': 3.5,
        'ingredients': ['Cream', 'Milk', 'Sugar', 'Vanilla extract', 'Salt'],
        'instructions': ['Mix cream, milk, and sugar', 'Add flavorings', 'Freeze while churning'],
        'suggestions': ['High in saturated fat and sugar.', 'Try fruit-based sorbets for a lighter alternative.']
    },
    'pizza': {
        'name': 'Pizza',
        'nutrition': {'calories': 285, 'protein': 12.3, 'carbs': 35.8, 'fat': 10.3, 'fiber': 2.1, 'sugar': 3.6, 'sodium': 640},
        'health_score': 5.5,
        'ingredients': ['Dough', 'Tomato sauce', 'Mozzarella cheese', 'Basil', 'Olive oil'],
        'instructions': ['Stretch dough into a circle', 'Spread sauce and cheese', 'Bake at 475F for 12 mins'],
        'suggestions': ['High in sodium, balance with plenty of water.', 'Add vegetable toppings for extra nutrients.']
    },
    'samosa': {
        'name': 'Samosa',
        'nutrition': {'calories': 262, 'protein': 5.6, 'carbs': 25.3, 'fat': 15.2, 'fiber': 3.2, 'sugar': 1.8, 'sodium': 412},
        'health_score': 5.0,
        'ingredients': ['Potatoes', 'Peas', 'Flour', 'Spices', 'Oil for frying'],
        'instructions': ['Make a spicy potato filling', 'Fold dough into triangles', 'Deep fry until golden brown'],
        'suggestions': ['Deep-fried, so limit portion size.', 'Pairs well with mint chutney for better digestion.']
    },
    'vada_pav': {
        'name': 'Vada Pav',
        'nutrition': {'calories': 300, 'protein': 7.0, 'carbs': 35.0, 'fat': 14.0, 'fiber': 4.0, 'sugar': 2.0, 'sodium': 450},
        'health_score': 4.5,
        'ingredients': ['Pav (Bread rolls)', 'Batata Vada', 'Green Chutney', 'Garlic Chutney', 'Fried Green Chilies'],
        'instructions': ['Slit pav', 'Apply chutneys', 'Place vada inside', 'Serve with fried chili'],
        'suggestions': ['High carb snack, great for quick energy.', 'Balance with a bowl of salad for a complete meal.']
    },
    'vadapav': {
        'name': 'Vada Pav',
        'nutrition': {'calories': 300, 'protein': 7.0, 'carbs': 35.0, 'fat': 14.0, 'fiber': 4.0, 'sugar': 2.0, 'sodium': 450},
        'health_score': 4.5,
        'ingredients': ['Pav (Bread rolls)', 'Batata Vada', 'Green Chutney', 'Garlic Chutney', 'Fried Green Chilies'],
        'instructions': ['Slit pav', 'Apply chutneys', 'Place vada inside', 'Serve with fried chili'],
        'suggestions': ['High carb snack, great for quick energy.', 'Balance with a bowl of salad for a complete meal.']
    },
    'chicken': {
        'name': 'Grilled Chicken',
        'nutrition': {'calories': 165, 'protein': 31.0, 'carbs': 0.0, 'fat': 3.6, 'fiber': 0.0, 'sugar': 0.0, 'sodium': 74},
        'health_score': 9.0,
        'ingredients': ['Chicken Breast', 'Olive Oil', 'Salt', 'Black Pepper', 'Garlic Powder'],
        'instructions': ['Season the chicken', 'Heat pan with oil', 'Cook 6-7 mins per side', 'Rest before slicing'],
        'suggestions': ['Excellent source of lean protein.', 'Combine with leafy greens for a low-carb meal.']
    },
    'eggs': {
        'name': 'Boiled Eggs',
        'nutrition': {'calories': 78, 'protein': 6.3, 'carbs': 0.6, 'fat': 5.3, 'fiber': 0.0, 'sugar': 0.6, 'sodium': 62},
        'health_score': 8.5,
        'ingredients': ['Eggs', 'Water', 'Salt', 'Pepper'],
        'instructions': ['Boil eggs for 9-12 minutes', 'Cool in ice water', 'Peel and serve'],
        'suggestions': ['Contains high-quality protein and essential vitamins.', 'Eat with yolk for healthy fats and Vitamin D.']
    },
    'apple': {
        'name': 'Apple',
        'nutrition': {'calories': 52, 'protein': 0.3, 'carbs': 13.8, 'fat': 0.2, 'fiber': 2.4, 'sugar': 10.4, 'sodium': 1},
        'health_score': 9.5,
        'ingredients': ['1 Fresh Apple'],
        'instructions': ['Wash thoroughly', 'Slice or eat whole'],
        'suggestions': ['High in fiber and Vitamin C.', 'Eating the skin provides the most nutrients.']
    },
    'banana': {
        'name': 'Banana',
        'nutrition': {'calories': 89, 'protein': 1.1, 'carbs': 22.8, 'fat': 0.3, 'fiber': 2.6, 'sugar': 12.2, 'sodium': 1},
        'health_score': 9.0,
        'ingredients': ['1 Ripe Banana'],
        'instructions': ['Peel the banana', 'Eat whole or add to recipes'],
        'suggestions': ['Rich in potassium, great for heart health.', 'Perfect pre-workout snack for energy.']
    },
    'salad': {
        'name': 'Mixed Salad',
        'nutrition': {'calories': 45, 'protein': 2.0, 'carbs': 8.0, 'fat': 0.5, 'fiber': 3.5, 'sugar': 3.0, 'sodium': 50},
        'health_score': 10.0,
        'ingredients': ['Lettuce', 'Cucumber', 'Tomatoes', 'Carrots', 'Olive Oil', 'Lemon Juice'],
        'instructions': ['Chop all vegetables', 'Mix in a bowl', 'Add dressing and toss'],
        'suggestions': ['Extremely low calorie and nutrient-dense.', 'Add beans or nuts for extra protein.']
    },
    'paneer_tikka': {
        'name': 'Paneer Tikka',
        'nutrition': {'calories': 280, 'protein': 15.0, 'carbs': 8.0, 'fat': 22.0, 'fiber': 2.0, 'sugar': 3.0, 'sodium': 520},
        'health_score': 7.0,
        'ingredients': ['Paneer', 'Yogurt', 'Ginger-garlic paste', 'Tikka spices', 'Bell peppers', 'Onion'],
        'instructions': ['Marinate paneer and veggies in yogurt and spices', 'Skewer and grill until charred', 'Serve hot with chutney'],
        'suggestions': ['Good vegetarian protein source.', 'Grilling is healthier than deep frying.']
    },
    'dal_tadka': {
        'name': 'Dal Tadka',
        'nutrition': {'calories': 180, 'protein': 12.0, 'carbs': 28.0, 'fat': 6.0, 'fiber': 8.0, 'sugar': 2.0, 'sodium': 480},
        'health_score': 8.5,
        'ingredients': ['Yellow lentils', 'Turmeric', 'Cumin', 'Garlic', 'Green chilies', 'Ghee'],
        'instructions': ['Pressure cook lentils', 'Prepare tempering (tadka) with ghee and spices', 'Mix and simmer'],
        'suggestions': ['High in plant-based protein and fiber.', 'Pair with brown rice for a complete protein profile.']
    }
}

def normalize_food_name(name):
    return name.strip().lower().replace(' ', '_')

@app.route('/')
def home():
    context = get_default_context()
    prediction_data = session.pop('prediction_data', None)
    if prediction_data:
        context.update(prediction_data)
        key = context.get('prediction')
        if key:
            food_data = food_database.get(key, {})
            context.update({
                'food_data': food_data,
                'nutrition': food_data.get('nutrition') or prediction_data.get('nutrition'),
                'ingredients': food_data.get('ingredients') or prediction_data.get('ingredients'),
                'instructions': food_data.get('instructions') or prediction_data.get('instructions'),
                'suggestions': food_data.get('suggestions') or prediction_data.get('suggestions'),
            })
            
    search_data = session.pop('search_data', None)
    if search_data:
        context.update(search_data)
        key = context.get('prediction')
        if key:
            food_data = food_database.get(key, {})
            context.update({
                'food_data': food_data,
                'nutrition': food_data.get('nutrition') or search_data.get('nutrition'),
                'ingredients': food_data.get('ingredients') or search_data.get('ingredients'),
                'instructions': food_data.get('instructions') or search_data.get('instructions'),
                'suggestions': food_data.get('suggestions') or search_data.get('suggestions'),
            })

    return render_template('home_new.html', **context)

@app.route('/add_to_intake', methods=['POST'])
@login_required
def add_to_intake():
    try:
        food_name = request.form.get('food_name')
        calories_raw = request.form.get('calories', '0')
        image_path = request.form.get('image_path')
        confidence_raw = request.form.get('confidence', '95.0')
        
        try:
            calories = int(float(calories_raw))
        except (ValueError, TypeError):
            calories = 0
        try:
            confidence = float(confidence_raw)
        except (ValueError, TypeError):
            confidence = 95.0

        history_entry = History(
            food_name=food_name,
            calories=calories,
            confidence=confidence,
            image_path=image_path,
            user_id=current_user.id
        )
        db.session.add(history_entry)
        db.session.commit()
        flash(f'Success! {food_name} added to your daily intake.', 'success')
    except Exception as e:
        print(f"Error adding to intake: {e}")
        flash('Oops! Could not add this meal.', 'danger')
    return redirect(url_for('home') + '#detection')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        if user and bcrypt.check_password_hash(user.password, password):
            login_user(user, remember=True)
            return redirect(url_for('home'))
        else:
            return render_template('login_new.html', error='Login Unsuccessful.')
    return render_template('login_new.html')

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('home'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        terms = request.form.get('terms')

        if not name or not email or not password:
            return render_template('register_new.html', error='All fields are required.')

        if not terms:
            return render_template('register_new.html', error='You must agree to the Terms & Conditions.')

        if password != confirm_password:
            return render_template('register_new.html', error='Passwords do not match.')

        user_exists = User.query.filter_by(email=email).first()
        if user_exists:
            return render_template('register_new.html', error='Email address already registered.')

        try:
            hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
            user = User(name=name, email=email, password=hashed_password)
            db.session.add(user)
            db.session.commit()
            print(f"User registered successfully: {email}")
            flash('Your account has been created! You are now able to log in.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            db.session.rollback()
            print(f"Registration error for {email}: {e}")
            return render_template('register_new.html', error=f'Database error: {str(e)}')
            
    return render_template('register_new.html')

@app.route('/predict', methods=['POST'])
def predict():
    if 'image' not in request.files:
        return redirect(url_for('home') + '#detection')
    file = request.files['image']
    filepath = os.path.join(BASE_DIR, 'static', file.filename)
    file.save(filepath)
    
    if TF_AVAILABLE and model:
        img = Image.open(filepath).convert('RGB').resize((224, 224))
        img_array = np.array(img) / 255.0
        img_array = np.expand_dims(img_array, axis=0)
        preds = model.predict(img_array)
        prediction = class_names[np.argmax(preds)]
        confidence = float(np.max(preds) * 100)
    else:
        prediction, confidence = 'pizza', 100.0

    food_data = fetch_spoonacular_data(prediction.replace('_', ' '))
    if not food_data or food_data.get('error'):
        food_data = food_database.get(prediction, {})
    
    session['prediction_data'] = {
        'prediction': prediction,
        'confidence': confidence,
        'health_score': food_data.get('health_score', 5.0),
        'image_path': '/static/' + file.filename,
        'calories': food_data.get('nutrition', {}).get('calories', 0),
        'food_data': food_data,
        'nutrition': food_data.get('nutrition'),
        'ingredients': food_data.get('ingredients'),
        'instructions': food_data.get('instructions'),
        'suggestions': food_data.get('suggestions')
    }
    return redirect(url_for('home') + '#detection')

@app.route('/search', methods=['POST'])
def search():
    food_name = request.form.get('food_name', '').strip()
    food_data = fetch_spoonacular_data(food_name)
    key = normalize_food_name(food_name)
    if not food_data or food_data.get('error'):
        food_data = food_database.get(key, {})
    
    if food_data:
        session['search_data'] = {
            'search_query': food_name.title(),
            'prediction': key,
            'confidence': 95.0,
            'health_score': food_data.get('health_score', 5.0),
            'calories': food_data.get('nutrition', {}).get('calories', 0),
            'search_image_path': food_data.get('image') or food_image_map.get(key),
            'food_data': food_data,
            'nutrition': food_data.get('nutrition'),
            'ingredients': food_data.get('ingredients'),
            'instructions': food_data.get('instructions'),
            'suggestions': food_data.get('suggestions')
        }
    else:
        session['search_data'] = {'search_error': f'Could not find info for "{food_name}".'}
    return redirect(url_for('home') + '#detection')

@app.route('/api/food-info/<food_name>')
def get_food_info(food_name):
    food_data = fetch_spoonacular_data(food_name)
    key = normalize_food_name(food_name)
    if not food_data or food_data.get('error'):
        food_data = food_database.get(key)
    
    if food_data:
        # Ensure image is present if available in map
        if not food_data.get('image'):
            food_data['image'] = food_image_map.get(key)
        return {
            'success': True,
            'data': food_data
        }
    return {'success': False, 'message': 'Food not found'}, 404

@app.route('/profile')
@login_required
def profile():
    today_start = datetime.combine(date.today(), datetime.min.time())
    today_end = datetime.combine(date.today(), datetime.max.time())
    history_today = History.query.filter(History.user_id == current_user.id, History.timestamp >= today_start, History.timestamp <= today_end).all()
    today_calories = sum(item.calories for item in history_today)
    foods_count = len(history_today)
    calorie_goal = current_user.calorie_goal or 2000
    history_entries = History.query.filter_by(user_id=current_user.id).order_by(History.timestamp.desc()).limit(10).all()
    return render_template('profile.html', today_calories=today_calories, foods_count=foods_count, remaining_calories=max(0, calorie_goal-today_calories), calorie_goal=calorie_goal, history_entries=history_entries, avg_health=8.5, detections_count=len(History.query.filter_by(user_id=current_user.id).all()))

@app.route('/save_preferences', methods=['POST'])
@login_required
def save_preferences():
    goal = request.form.get('calorie_goal')
    if goal:
        current_user.calorie_goal = int(goal)
        db.session.commit()
    return redirect(url_for('profile') + '#preferences')

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        return render_template('contact.html', success=True)
    return render_template('contact.html')

if __name__ == '__main__':
    app.run(debug=True, use_reloader=True)
