from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_socketio import SocketIO, emit
from werkzeug.utils import secure_filename
import os
import requests
from datetime import datetime, timedelta
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = 'deadline-warriors'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///fashion_bot.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'

# Create upload directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# ESP32 Connection Tracking
esp32_connections = {}  # Store ESP32 connection info
esp32_last_seen = {}    # Track last seen timestamps

# Models
class Clothing(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)  # top, bottom, shoes, accessory, outerwear
    color = db.Column(db.String(30), nullable=False)
    weather_suitability = db.Column(db.String(20), nullable=False)  # hot, warm, cool, cold
    occasion_type = db.Column(db.String(30), nullable=False)  # casual, formal, party, workout, beach
    mood_style = db.Column(db.String(30), nullable=False)  # elegant, casual, sporty, trendy, classic
    image_path = db.Column(db.String(200), nullable=True)
    rfid_tag = db.Column(db.String(50), nullable=True, unique=True)  # RFID tag identifier
    usage_count = db.Column(db.Integer, default=0)  # Number of times worn
    last_worn = db.Column(db.DateTime, nullable=True)  # Last time this item was worn
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class ClothingUsage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    clothing_id = db.Column(db.Integer, db.ForeignKey('clothing.id'), nullable=False)
    worn_date = db.Column(db.DateTime, default=datetime.utcnow)
    occasion = db.Column(db.String(50), nullable=True)  # What occasion it was worn for
    weather_condition = db.Column(db.String(50), nullable=True)  # Weather when worn
    notes = db.Column(db.Text, nullable=True)  # User notes about the outfit

class WeatherData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    location = db.Column(db.String(100), nullable=False)
    temperature = db.Column(db.Float, nullable=False)
    condition = db.Column(db.String(50), nullable=False)
    humidity = db.Column(db.Float, nullable=True)
    wind_speed = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/wardrobe')
def wardrobe():
    clothes = Clothing.query.all()
    return render_template('wardrobe.html', clothes=clothes)

@app.route('/add_clothing', methods=['GET', 'POST'])
def add_clothing():
    if request.method == 'POST':
        name = request.form['name']
        category = request.form['category']
        color = request.form['color']
        weather_suitability = request.form['weather_suitability']
        occasion_type = request.form['occasion_type']
        mood_style = request.form['mood_style']
        rfid_tag = request.form.get('rfid_tag', '').strip()
        
        # Check if RFID tag already exists
        if rfid_tag:
            existing_clothing = Clothing.query.filter_by(rfid_tag=rfid_tag).first()
            if existing_clothing:
                flash(f'RFID tag "{rfid_tag}" is already in use by "{existing_clothing.name}"', 'error')
                return render_template('add_clothing.html')
        
        # Handle file upload
        image_path = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename:
                filename = secure_filename(file.filename)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
                filename = timestamp + filename
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                image_path = f'uploads/{filename}'
        
        new_clothing = Clothing(
            name=name,
            category=category,
            color=color,
            weather_suitability=weather_suitability,
            occasion_type=occasion_type,
            mood_style=mood_style,
            image_path=image_path,
            rfid_tag=rfid_tag if rfid_tag else None
        )
        
        db.session.add(new_clothing)
        db.session.commit()
        flash('Clothing item added successfully!', 'success')
        return redirect(url_for('wardrobe'))
    
    return render_template('add_clothing.html')

@app.route('/recommendations')
def recommendations():
    city = request.args.get('city')
    weather_data = get_weather_data(city)
    return render_template('recommendations.html', weather_data=weather_data)

@app.route('/get_recommendations', methods=['POST'])
def get_recommendations():
    data = request.get_json()
    weather_preference = data.get('weather_preference')
    occasion = data.get('occasion')
    mood = data.get('mood')
    
    # Query clothes based on preferences
    query = Clothing.query
    
    if weather_preference:
        query = query.filter(Clothing.weather_suitability == weather_preference)
    if occasion:
        query = query.filter(Clothing.occasion_type == occasion)
    if mood:
        query = query.filter(Clothing.mood_style == mood)
    
    all_clothes = query.all()
    
    # Smart recommendation: prioritize less-used clothes
    recommended_clothes = smart_recommendation(all_clothes)
    
    # Convert to JSON-serializable format
    clothes_data = []
    for clothing in recommended_clothes:
        days_since_last_worn = None
        if clothing.last_worn:
            days_since_last_worn = (datetime.utcnow() - clothing.last_worn).days
        
        clothes_data.append({
            'id': clothing.id,
            'name': clothing.name,
            'category': clothing.category,
            'color': clothing.color,
            'weather_suitability': clothing.weather_suitability,
            'occasion_type': clothing.occasion_type,
            'mood_style': clothing.mood_style,
            'image_path': clothing.image_path,
            'rfid_tag': clothing.rfid_tag,
            'usage_count': clothing.usage_count,
            'days_since_last_worn': days_since_last_worn,
            'last_worn': clothing.last_worn.strftime('%Y-%m-%d') if clothing.last_worn else None
        })
    
    return jsonify(clothes_data)

@app.route('/mark_worn/<int:clothing_id>', methods=['POST'])
def mark_worn(clothing_id):
    """Mark a clothing item as worn today"""
    clothing = Clothing.query.get_or_404(clothing_id)
    
    # Update usage statistics
    clothing.usage_count += 1
    clothing.last_worn = datetime.utcnow()
    
    # Create usage record
    usage_record = ClothingUsage(
        clothing_id=clothing_id,
        worn_date=datetime.utcnow(),
        occasion=request.json.get('occasion') if request.is_json else None,
        weather_condition=request.json.get('weather_condition') if request.is_json else None,
        notes=request.json.get('notes') if request.is_json else None
    )
    
    db.session.add(usage_record)
    db.session.commit()
    
    return jsonify({'message': 'Clothing marked as worn successfully!'})

@app.route('/rfid_scan', methods=['POST'])
def rfid_scan():
    """Handle RFID tag scan"""
    data = request.get_json()
    rfid_tag = data.get('rfid_tag')
    
    if not rfid_tag:
        return jsonify({'error': 'RFID tag is required'}), 400
    
    clothing = Clothing.query.filter_by(rfid_tag=rfid_tag).first()
    
    if not clothing:
        return jsonify({'error': 'Clothing item not found'}), 404
    
    # Mark as worn
    clothing.usage_count += 1
    clothing.last_worn = datetime.utcnow()
    
    # Create usage record
    usage_record = ClothingUsage(
        clothing_id=clothing.id,
        worn_date=datetime.utcnow(),
        occasion=data.get('occasion'),
        weather_condition=data.get('weather_condition'),
        notes=data.get('notes')
    )
    
    db.session.add(usage_record)
    db.session.commit()
    
    # Emit real-time update to connected clients
    socketio.emit('rfid_scan_update', {
        'clothing_id': clothing.id,
        'name': clothing.name,
        'category': clothing.category,
        'usage_count': clothing.usage_count,
        'last_worn': clothing.last_worn.strftime('%Y-%m-%d %H:%M'),
        'rfid_tag': rfid_tag,
        'timestamp': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    })
    
    return jsonify({
        'message': f'Scanned: {clothing.name}',
        'clothing': {
            'id': clothing.id,
            'name': clothing.name,
            'category': clothing.category,
            'usage_count': clothing.usage_count,
            'last_worn': clothing.last_worn.strftime('%Y-%m-%d %H:%M') if clothing.last_worn else None
        }
    })

@app.route('/esp32/rfid', methods=['POST'])
def esp32_rfid():
    """ESP32 RFID endpoint - simplified for hardware integration"""
    try:
        # Handle both JSON and form data
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form.to_dict()
        
        rfid_tag = data.get('rfid_tag') or data.get('tag')
        esp32_id = data.get('esp32_id', 'unknown')
        
        # Track ESP32 connection
        esp32_connections[esp32_id] = {
            'ip': request.remote_addr,
            'user_agent': request.headers.get('User-Agent', 'ESP32'),
            'last_seen': datetime.utcnow()
        }
        esp32_last_seen[esp32_id] = datetime.utcnow()
        
        if not rfid_tag:
            return jsonify({'error': 'RFID tag is required'}), 400
        
        clothing = Clothing.query.filter_by(rfid_tag=rfid_tag).first()
        
        if not clothing:
            return jsonify({
                'success': False,
                'error': 'Clothing item not found',
                'rfid_tag': rfid_tag
            }), 404
        
        # Mark as worn
        clothing.usage_count += 1
        clothing.last_worn = datetime.utcnow()
        
        # Create usage record
        usage_record = ClothingUsage(
            clothing_id=clothing.id,
            worn_date=datetime.utcnow(),
            occasion='ESP32 RFID scan',
            weather_condition='Unknown',
            notes=f'Scanned via ESP32 RFID reader (ID: {esp32_id})'
        )
        
        db.session.add(usage_record)
        db.session.commit()
        
        # Emit real-time update to all connected clients
        socketio.emit('esp32_rfid_scan', {
            'clothing_id': clothing.id,
            'name': clothing.name,
            'category': clothing.category,
            'color': clothing.color,
            'usage_count': clothing.usage_count,
            'last_worn': clothing.last_worn.strftime('%Y-%m-%d %H:%M'),
            'rfid_tag': rfid_tag,
            'timestamp': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'),
            'image_path': clothing.image_path,
            'esp32_id': esp32_id
        })
        
        return jsonify({
            'success': True,
            'message': f'Scanned: {clothing.name}',
            'clothing': {
                'id': clothing.id,
                'name': clothing.name,
                'category': clothing.category,
                'color': clothing.color,
                'usage_count': clothing.usage_count,
                'last_worn': clothing.last_worn.strftime('%Y-%m-%d %H:%M'),
                'rfid_tag': rfid_tag
            }
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/esp32/heartbeat', methods=['POST'])
def esp32_heartbeat():
    """ESP32 heartbeat endpoint to maintain connection status"""
    try:
        data = request.get_json() or request.form.to_dict()
        esp32_id = data.get('esp32_id', 'unknown')
        
        # Update connection tracking
        esp32_connections[esp32_id] = {
            'ip': request.remote_addr,
            'user_agent': request.headers.get('User-Agent', 'ESP32'),
            'last_seen': datetime.utcnow()
        }
        esp32_last_seen[esp32_id] = datetime.utcnow()
        
        return jsonify({
            'success': True,
            'message': 'Heartbeat received',
            'esp32_id': esp32_id,
            'timestamp': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/esp32/status', methods=['GET'])
def esp32_status():
    """ESP32 status endpoint"""
    current_time = datetime.utcnow()
    
    # Check for active ESP32 connections (within last 5 minutes)
    active_connections = []
    for esp32_id, last_seen in esp32_last_seen.items():
        if (current_time - last_seen).total_seconds() < 300:  # 5 minutes
            active_connections.append({
                'id': esp32_id,
                'last_seen': last_seen.strftime('%Y-%m-%d %H:%M:%S'),
                'connection_info': esp32_connections.get(esp32_id, {})
            })
    
    # Determine overall status
    if active_connections:
        status = 'online'
        status_color = 'green'
        status_text = f'{len(active_connections)} ESP32 device(s) connected'
    else:
        status = 'offline'
        status_color = 'red'
        status_text = 'No ESP32 devices connected'
    
    return jsonify({
        'status': status,
        'status_text': status_text,
        'status_color': status_color,
        'timestamp': current_time.strftime('%Y-%m-%d %H:%M:%S'),
        'total_clothes': Clothing.query.count(),
        'clothes_with_rfid': Clothing.query.filter(Clothing.rfid_tag.isnot(None)).count(),
        'active_connections': active_connections,
        'total_connections': len(esp32_connections)
    })

def smart_recommendation(clothes_list):
    """
    Smart recommendation algorithm that prioritizes:
    1. Clothes that haven't been worn recently
    2. Clothes with lower usage counts
    3. Clothes that haven't been worn at all
    """
    if not clothes_list:
        return []
    
    # Calculate recommendation score for each item
    scored_clothes = []
    current_date = datetime.utcnow()
    
    for clothing in clothes_list:
        score = 0
        
        # Higher score for items never worn
        if clothing.usage_count == 0:
            score += 100
        
        # Higher score for items worn less frequently
        score += max(0, 50 - clothing.usage_count)
        
        # Higher score for items not worn recently
        if clothing.last_worn:
            days_since_worn = (current_date - clothing.last_worn).days
            score += min(30, days_since_worn)  # Cap at 30 days
        else:
            score += 30  # Never worn gets bonus
        
        scored_clothes.append((clothing, score))
    
    # Sort by score (highest first) and return top items
    scored_clothes.sort(key=lambda x: x[1], reverse=True)
    
    # Return top 8 items or all items if less than 8
    return [clothing for clothing, score in scored_clothes[:8]]

def get_weather_data(city=None):
    """
    Get current weather data from OpenWeather API
    """
    api_key = os.getenv('OPENWEATHER_API_KEY', 'your_api_key_here')
    default_city = os.getenv('DEFAULT_CITY', 'London')
    
    # Use provided city or default
    city = city or default_city
    
    # If no API key is set, return sample data
    if api_key == 'your_api_key_here':
        return {
            'temperature': 22,
            'condition': 'sunny',
            'location': city,
            'humidity': 65,
            'wind_speed': 5.2,
            'description': 'Clear sky'
        }
    
    try:
        # OpenWeather API endpoint
        url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
        
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        # Extract weather information
        weather_data = {
            'temperature': round(data['main']['temp']),
            'condition': data['weather'][0]['main'].lower(),
            'location': data['name'],
            'humidity': data['main']['humidity'],
            'wind_speed': data['wind']['speed'],
            'description': data['weather'][0]['description'].title()
        }
        
        # Store weather data in database
        weather_record = WeatherData(
            location=weather_data['location'],
            temperature=weather_data['temperature'],
            condition=weather_data['condition'],
            humidity=weather_data['humidity'],
            wind_speed=weather_data['wind_speed']
        )
        
        db.session.add(weather_record)
        db.session.commit()
        
        return weather_data
        
    except requests.exceptions.RequestException as e:
        print(f"Weather API error: {e}")
        # Return sample data if API fails
        return {
            'temperature': 22,
            'condition': 'sunny',
            'location': city,
            'humidity': 65,
            'wind_speed': 5.2,
            'description': 'Clear sky (API unavailable)'
        }
    except Exception as e:
        print(f"Unexpected error: {e}")
        # Return sample data if any other error occurs
        return {
            'temperature': 22,
            'condition': 'sunny',
            'location': city,
            'humidity': 65,
            'wind_speed': 5.2,
            'description': 'Clear sky (Error occurred)'
        }

@app.route('/rfid_monitor')
def rfid_monitor():
    """Live RFID monitoring dashboard"""
    return render_template('rfid_monitor.html')

@app.route('/analytics')
def analytics():
    """Show clothing usage analytics"""
    # Get usage statistics
    total_clothes = Clothing.query.count()
    never_worn = Clothing.query.filter_by(usage_count=0).count()
    recently_worn = Clothing.query.filter(Clothing.last_worn >= datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=7)).count()
    
    # Most worn items
    most_worn = Clothing.query.order_by(Clothing.usage_count.desc()).limit(5).all()
    
    # Least worn items (never worn or worn very little)
    least_worn = Clothing.query.filter(Clothing.usage_count <= 2).order_by(Clothing.usage_count.asc()).limit(5).all()
    
    # Items not worn recently (more than 30 days)
    not_worn_recently = Clothing.query.filter(
        Clothing.last_worn < datetime.utcnow() - timedelta(days=30)
    ).all()
    
    # Category usage statistics
    category_stats = db.session.query(
        Clothing.category,
        db.func.count(Clothing.id).label('count'),
        db.func.sum(Clothing.usage_count).label('total_usage')
    ).group_by(Clothing.category).all()
    
    return render_template('analytics.html',
                         total_clothes=total_clothes,
                         never_worn=never_worn,
                         recently_worn=recently_worn,
                         most_worn=most_worn,
                         least_worn=least_worn,
                         not_worn_recently=not_worn_recently,
                         category_stats=category_stats)

@app.route('/delete_clothing/<int:clothing_id>')
def delete_clothing(clothing_id):
    clothing = Clothing.query.get_or_404(clothing_id)
    
    # Delete image file if it exists
    if clothing.image_path:
        image_full_path = os.path.join('static', clothing.image_path)
        if os.path.exists(image_full_path):
            os.remove(image_full_path)
    
    db.session.delete(clothing)
    db.session.commit()
    flash('Clothing item deleted successfully!', 'success')
    return redirect(url_for('wardrobe'))

# WebSocket Events
@socketio.on('connect')
def handle_connect():
    print('Client connected')
    emit('status', {'message': 'Connected to Fashion Bot RFID system'})

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')

@socketio.on('join_rfid_monitor')
def handle_join_rfid_monitor():
    print('Client joined RFID monitoring')
    emit('status', {'message': 'Joined RFID monitoring'})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    socketio.run(app, debug=True, host='0.0.0.0', port=5001, use_reloader=False)
