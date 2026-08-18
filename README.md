# Food Detection & Calorie Tracking App

A modern web application for detecting food items from images, tracking nutritional data, and managing personal diet history.

## 🚀 Features
- **Intelligent Food Detection**: Uses a Custom CNN (Convolutional Neural Network) model to identify various food items from uploaded images.
- **Calorie Tracking**: Real-time nutritional information retrieval via the Spoonacular API.
- **User Authentication**: Secure registration and login system with encrypted passwords (Bcrypt).
- **Personal History**: Track your calorie intake history and view past predictions on a personalized dashboard.
- **Recipe Suggestions**: Get recipes and ingredients for detected food items.

## 🛠️ Tech Stack
- **Backend**: Flask (Python)
- **Database**: MySQL (SQLAlchemy ORM)
- **Machine Learning**: TensorFlow / Keras (CNN Model)
- **Frontend**: HTML5, CSS3, JavaScript (AJAX for seamless updates)
- **APIs**: Spoonacular API for nutritional data

## 🧠 Model Explanation (Viva Preparation 🔥)
**What is the model?**
The application uses a **Convolutional Neural Network (CNN)**.

**How does it work?**
- **Feature Extraction**: The model consists of multiple convolution layers that automatically learn to extract features like edges, textures, shapes, and complex patterns from food images.
- **Pooling**: Max-pooling layers reduce the spatial dimensions, making the model more robust to translations in the image.
- **Classification**: Dense (fully connected) layers at the end use these extracted features to predict the specific food class (e.g., Pizza, Samosa, Apple Pie).
- **Explanation for Viva**: *"We used a CNN model trained on food images. It extracts features like edges, textures, and shapes using convolution layers and predicts the food class based on those learned patterns."*

## ⚙️ How to Run

### 1. Prerequisites
- Python 3.8+
- MySQL Server installed and running

### 2. Setup Environment
Clone the project and navigate to the directory:
```bash
pip install -r requirements.txt
```

### 3. Database Setup
Before running the app, create the database in MySQL:
```sql
CREATE DATABASE foodvision_db;
```

## Environment Setup

Create a `.env` file and add:

DATABASE_URL=your_database_url
SECRET_KEY=your_secret_key
SPOONACULAR_API_KEY=your_api_key


### 5. Run the Application
```bash
python app.py
```
The app will be available at `http://127.0.0.1:5000`.
*Note: The app will automatically create the necessary tables on its first run.*


## 📁 Project Structure
- `app.py`: Main Flask application and routes.
- `model/`: Contains the trained `.h5` model file.
- `static/`: CSS, JavaScript, and uploaded image assets.
- `templates/`: HTML templates for the UI.
- `utils.py`: Utility functions for API calls and data processing.
- `.env`: Environment variables (Database credentials, etc.)
- `requirements.txt`: List of Python dependencies.
