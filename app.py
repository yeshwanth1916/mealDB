from flask import Flask, render_template, request, url_for, jsonify
import requests
import random
import string

app = Flask(__name__)

# TheMealDB API Base URL
API_BASE_URL = "https://www.themealdb.com/api/json/v1/1"
DUMMY_API_BASE_URL = "https://dummyjson.com/recipes"

def get_ingredient_count(meal):
    """
    Helper function to count the number of non-empty ingredients in a meal.
    TheMealDB provides up to 20 ingredients (strIngredient1 to strIngredient20).
    """
    count = 0
    for i in range(1, 21):
        ingredient = meal.get(f"strIngredient{i}")
        # Check if ingredient exists and is not just whitespace
        if ingredient and ingredient.strip():
            count += 1
    return count

def normalize_dummy_meal(dummy_meal):
    """Convert DummyJSON recipe format to TheMealDB format."""
    meal = {}
    meal['idMeal'] = f"dummy_{dummy_meal['id']}"
    meal['strMeal'] = dummy_meal.get('name', 'Unknown')
    meal['strCategory'] = dummy_meal.get('tags', ['General'])[0] if dummy_meal.get('tags') else 'General'
    meal['strArea'] = dummy_meal.get('cuisine', 'Unknown')
    meal['strInstructions'] = "\n".join(dummy_meal.get('instructions', []))
    meal['strMealThumb'] = dummy_meal.get('image', '')
    meal['strYoutube'] = "" 
    meal['strTags'] = ",".join(dummy_meal.get('tags', []))
    
    # Map ingredients (DummyJSON provides strings, we map them to strIngredientX)
    ingredients = dummy_meal.get('ingredients', [])
    for i, ing in enumerate(ingredients):
        if i >= 20: break
        meal[f'strIngredient{i+1}'] = ing
        meal[f'strMeasure{i+1}'] = ""
    return meal

@app.route("/", methods=["GET", "POST"])
def index():
    meal = None
    ingredient_count = 0
    error = None
    search_term = ""
    all_meals = []

    
    try:
        gallery_response = requests.get(f"{API_BASE_URL}/filter.php?a=Indian")
        if gallery_response.status_code == 200:
            data = gallery_response.json()
            if data.get('meals'):
                # 
                indian_meals = data['meals'][:10]
                for meal_item in indian_meals:
                    # Fetch full details for each meal
                    detail_response = requests.get(f"{API_BASE_URL}/lookup.php?i={meal_item['idMeal']}")
                    if detail_response.status_code == 200:
                        detail_data = detail_response.json()
                        if detail_data.get('meals'):
                            full_meal = detail_data['meals'][0]
                            full_meal['ingredient_count'] = get_ingredient_count(full_meal)
                            all_meals.append(full_meal)
    except Exception as e:
        print(f"Gallery fetch error: {e}")

    # 2. Handle the Search (Least Ingredient Finder) for both POST and GET with meal_name
    search_triggered = False
    if request.method == "POST":
        if request.is_json:
            search_term = request.get_json().get("meal_name", "").strip()
        else:
            search_term = request.form.get("meal_name", "").strip()
        search_triggered = True
    elif request.method == "GET" and request.args.get('meal_name'):
        search_term = request.args.get('meal_name').strip()
        search_triggered = True
    
    if search_triggered and search_term:
            found_meals = []
            
            # 1. Search TheMealDB
            try:
                response = requests.get(f"{API_BASE_URL}/search.php?s={search_term}")
                if response.status_code == 200:
                    data = response.json()
                    if data.get("meals"):
                        found_meals.extend(data['meals'])
            except Exception:
                pass

            # 2. Search DummyJSON (Secondary Source)
            try:
                response = requests.get(f"{DUMMY_API_BASE_URL}/search?q={search_term}")
                if response.status_code == 200:
                    data = response.json()
                    if data.get('recipes'):
                        for r in data['recipes']:
                            found_meals.append(normalize_dummy_meal(r))
            except Exception:
                pass

            if found_meals:
                # Calculate ingredient count for all meals
                for m in found_meals:
                    m['ingredient_count'] = get_ingredient_count(m)
                
                # Sort meals by ingredient count (ascending)
                found_meals.sort(key=lambda x: x['ingredient_count'])
                
                meal = found_meals[0]
                ingredient_count = meal['ingredient_count']
                all_meals = found_meals
            else:
                error = f"No recipes found for '{search_term}'."
    else:
        error = "Please enter a meal name to search."

        # Return JSON if request is JSON, or if the request comes from Postman (User-Agent check)
        if search_triggered and (request.is_json or 'PostmanRuntime' in request.headers.get('User-Agent', '')):
            if error:
                return jsonify({"status": "error", "message": error}), 400
            return jsonify({
                "status": "success",
                "meal": meal,
                "ingredient_count": ingredient_count,
                "all_meals": all_meals
            })

    return render_template(
        "index.html",
        meal=meal,
        ingredient_count=ingredient_count,
        error=error,
        search_term=search_term,
        all_meals=all_meals
    )

@app.route("/meal/<meal_id>")
def meal_detail(meal_id):
    meal = None
    ingredient_count = 0
    error = None

    try:
        if meal_id.startswith("dummy_"):
            # Fetch from DummyJSON
            real_id = meal_id.split("_")[1]
            response = requests.get(f"{DUMMY_API_BASE_URL}/{real_id}")
            if response.status_code == 200:
                meal = normalize_dummy_meal(response.json())
                ingredient_count = get_ingredient_count(meal)
            else:
                error = "Meal details not found."
        else:
            # Fetch from TheMealDB
            response = requests.get(f"{API_BASE_URL}/lookup.php?i={meal_id}")
            if response.status_code == 200:
                data = response.json()
                meals = data.get("meals")
                if meals:
                    meal = meals[0]
                    ingredient_count = get_ingredient_count(meal)
                else:
                    error = "Meal details not found."
            else:
                error = "Failed to communicate with TheMealDB."
    except Exception as e:
        error = f"An error occurred: {e}"

    return render_template(
        "meal_detail.html",
        meal=meal,
        ingredient_count=ingredient_count,
        error=error
    )

if __name__ == "__main__":
    app.run(debug=True)