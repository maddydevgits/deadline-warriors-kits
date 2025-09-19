# Fashion Bot 👗✨

A Python Flask application that serves as your AI-powered wardrobe assistant. Get personalized clothing recommendations based on weather conditions, mood, and occasion.

## Features

- **Weather-Based Recommendations**: Get outfit suggestions based on current weather conditions
- **Mood & Occasion Matching**: Find the perfect outfit for any mood or special occasion
- **Digital Wardrobe Management**: Upload and organize your clothing collection with photos
- **Smart Filtering**: Filter your wardrobe by category, weather suitability, occasion, and mood
- **Beautiful UI**: Modern, responsive design with Tailwind CSS

## Setup Instructions

### Prerequisites

- Python 3.7 or higher
- pip (Python package installer)

### Installation

1. **Clone or download the project**
   ```bash
   cd deadline-warriors
   ```

2. **Create a virtual environment (recommended)**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**
   ```bash
   python app.py
   ```

5. **Open your browser**
   Navigate to `http://localhost:5000` to see the Fashion Bot in action!

## Usage

### Adding Clothing Items

1. Click "Add Clothing" in the navigation
2. Fill in the item details:
   - Name (e.g., "Blue Denim Jacket")
   - Category (Top, Bottom, Shoes, Accessory, Outerwear)
   - Color
   - Weather Suitability (Hot, Warm, Cool, Cold)
   - Occasion Type (Casual, Formal, Party, etc.)
   - Mood Style (Elegant, Casual, Sporty, etc.)
   - Upload an image (optional)

### Getting Recommendations

1. Go to the "Recommendations" page
2. Select your preferences:
   - Weather preference
   - Occasion
   - Mood style
3. Click "Get Recommendations" to see matching items from your wardrobe

### Managing Your Wardrobe

- View all your clothing items in the "Wardrobe" section
- Use filters to find specific items
- Delete items you no longer need

## Project Structure

```
deadline-warriors/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── templates/            # HTML templates
│   ├── base.html         # Base template with navigation
│   ├── index.html        # Home page
│   ├── add_clothing.html # Add clothing form
│   ├── wardrobe.html     # Wardrobe management
│   └── recommendations.html # Recommendations page
├── static/               # Static files
│   └── uploads/          # Uploaded clothing images
└── fashion_bot.db        # SQLite database (created automatically)
```

## Database Schema

The application uses SQLite with the following tables:

- **Clothing**: Stores clothing items with details like name, category, color, weather suitability, occasion type, mood style, and image path
- **WeatherData**: Stores weather information from OpenWeather API

## Weather API Setup

The application now includes OpenWeather API integration! Here's how to set it up:

### 1. Get Your Free API Key

1. Visit [OpenWeatherMap](https://openweathermap.org/api)
2. Sign up for a free account
3. Get your API key from the dashboard

### 2. Configure Environment Variables

Create a `.env` file in the project root:

```bash
# OpenWeather API Configuration
OPENWEATHER_API_KEY=your_actual_api_key_here
DEFAULT_CITY=London
```

Replace `your_actual_api_key_here` with your actual API key from OpenWeatherMap.

### 3. Features

- **Real-time Weather**: Get current temperature, humidity, wind speed, and conditions
- **City Selection**: Change the city directly from the recommendations page
- **Weather-based Tips**: Automatic suggestions based on current temperature
- **Fallback Data**: If API is unavailable, the app shows sample data

### 4. Usage

- The weather data is automatically fetched when you visit the recommendations page
- You can change the city by typing in the city input field and clicking "Update"
- Weather data is stored in the database for historical tracking

### Styling Customization

The application uses Tailwind CSS via CDN. You can customize colors and styling by modifying the Tailwind configuration in the `<script>` tag in `base.html`.

## Technologies Used

- **Backend**: Python Flask
- **Database**: SQLite with SQLAlchemy ORM
- **Frontend**: HTML, Tailwind CSS (CDN)
- **File Upload**: Werkzeug for secure file handling
- **Image Processing**: Pillow (PIL)

## Future Enhancements

- Real weather API integration
- Outfit combination suggestions
- Seasonal wardrobe analysis
- Clothing care reminders
- Social sharing features
- Mobile app version

## Contributing

Feel free to submit issues, feature requests, or pull requests to improve the Fashion Bot!

## License

This project is open source and available under the MIT License.
