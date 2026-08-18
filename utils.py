import requests
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get your API key from environment variables
# Replace 'YOUR_SPOONACULAR_API_KEY' in your .env file
SPOONACULAR_API_KEY = os.getenv('SPOONACULAR_API_KEY')

def generate_health_suggestions(nutrition, food_name):
    """Generates simple health suggestions based on nutrition data."""
    suggestions = []
    
    calories = nutrition.get('calories', 0)
    protein = nutrition.get('protein', 0)
    sugar = nutrition.get('sugar', 0)
    fat = nutrition.get('fat', 0)
    fiber = nutrition.get('fiber', 0)

    if protein > 15:
        suggestions.append(f"High in protein ({protein}g), which is excellent for muscle building and satiety.")
    if sugar > 15:
        suggestions.append(f"High sugar content ({sugar}g). Consider smaller portions to maintain stable blood sugar levels.")
    elif sugar < 5 and calories > 0:
        suggestions.append("Low in sugar, making it a safer choice for weight management.")
        
    if fiber > 4:
        suggestions.append(f"Good source of fiber ({fiber}g), which aids digestion and heart health.")
    elif fiber < 2 and calories > 100:
        suggestions.append("Low in fiber. Try pairing this with vegetables or whole grains.")

    if fat > 15:
        suggestions.append(f"Contains {fat}g of fat. Portion control is recommended for heart health.")
        
    if not suggestions:
        suggestions.append(f"Enjoy {food_name} as part of a balanced and varied diet.")
        
    return suggestions

def fetch_spoonacular_data(food_name):
    """
    Fetches nutrition and recipe data from Spoonacular API.
    Returns a dictionary matching the app's database format.
    """
    if not SPOONACULAR_API_KEY or SPOONACULAR_API_KEY == 'YOUR_SPOONACULAR_API_KEY':
        print("Warning: Spoonacular API key is not set.")
        return None

    try:
        # Step 1: Search for the recipe to get an ID
        search_url = f"https://api.spoonacular.com/recipes/complexSearch"
        params = {
            'query': food_name,
            'number': 1,
            'apiKey': SPOONACULAR_API_KEY
        }
        response = requests.get(search_url, params=params, timeout=5)
        response.raise_for_status()
        data = response.json()

        if not data.get('results'):
            print(f"No results found for food: {food_name}")
            return None

        recipe_id = data['results'][0]['id']
        image_url = data['results'][0]['image']

        # Step 2: Get detailed information including nutrition
        info_url = f"https://api.spoonacular.com/recipes/{recipe_id}/information"
        params = {
            'includeNutrition': 'true',
            'apiKey': SPOONACULAR_API_KEY
        }
        response = requests.get(info_url, params=params, timeout=5)
        response.raise_for_status()
        recipe_info = response.json()

        # Step 3: Extract nutrition data
        nutrition = {
            "calories": 0,
            "protein": 0,
            "fat": 0,
            "carbs": 0,
            "fiber": 0,
            "sugar": 0,
            "sodium": 0
        }
        
        if 'nutrition' in recipe_info and 'nutrients' in recipe_info['nutrition']:
            nutrients = recipe_info['nutrition']['nutrients']
            for n in nutrients:
                if n['name'] == 'Calories': nutrition['calories'] = int(n['amount'])
                if n['name'] == 'Protein': nutrition['protein'] = int(n['amount'])
                if n['name'] == 'Fat': nutrition['fat'] = int(n['amount'])
                if n['name'] == 'Carbohydrates': nutrition['carbs'] = int(n['amount'])
                if n['name'] == 'Fiber': nutrition['fiber'] = int(n['amount'])
                if n['name'] == 'Sugar': nutrition['sugar'] = int(n['amount'])
                if n['name'] == 'Sodium': nutrition['sodium'] = int(n['amount'])

        # Step 4: Extract ingredients and instructions
        ingredients = [item['original'] for item in recipe_info.get('extendedIngredients', [])]
        
        # Get instructions as a list
        instructions = []
        if recipe_info.get('analyzedInstructions'):
            for step in recipe_info['analyzedInstructions'][0].get('steps', []):
                instructions.append(step['step'])
        elif recipe_info.get('instructions'):
            instructions = [recipe_info['instructions']]

        # Step 5: Format the final object
        health_score = recipe_info.get('healthScore', 50) / 10 # Scale to 1-10
        
        return {
            'name': food_name.title(),
            'nutrition': nutrition,
            'health_score': health_score,
            'ingredients': ingredients if ingredients else ["Standard ingredients for " + food_name],
            'instructions': instructions if instructions else ["Prepare according to standard " + food_name + " methods."],
            'image': image_url,
            'suggestions': generate_health_suggestions(nutrition, food_name)
        }

    except Exception as e:
        print(f"Error fetching data from Spoonacular: {e}")
        # Return a safe dictionary with better defaults
        default_nutrition = {"calories": 150, "protein": 5, "fat": 5, "carbs": 20, "fiber": 2, "sugar": 5, "sodium": 200}
        return {
            'name': food_name.title(),
            'nutrition': default_nutrition,
            'health_score': 5.0,
            'ingredients': [f"Standard ingredients for {food_name}"],
            'instructions': [f"Search for a standard {food_name} recipe online for detailed steps."],
            'image': None,
            'error': True,
            'suggestions': generate_health_suggestions(default_nutrition, food_name)
        }


